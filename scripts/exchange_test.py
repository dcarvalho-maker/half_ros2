"""Exercise an active module via public ROS topics in a fresh simulation domain."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

os.environ['ROS_DOMAIN_ID'] = str(95+os.getpid() % 5)
os.environ['ROS_AUTOMATIC_DISCOVERY_RANGE'] = 'LOCALHOST'

import rclpy
from diagnostic_msgs.msg import DiagnosticArray
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import BatteryState
from std_msgs.msg import String
from std_srvs.srv import Trigger


def exercise(node):
    seen = {}
    for topic in ('upper/state', 'half/power', 'half/io/state', 'half/lab_result'):
        node.create_subscription(String, topic,
                                 lambda m, k=topic: seen.update({k: json.loads(m.data)}), 5)
    for topic, cls in [('diagnostics', DiagnosticArray), ('battery_state', BatteryState),
                       ('odom', Odometry)]:
        node.create_subscription(cls, topic, lambda m, k=topic: seen.update({k: m}), 5)
    send = node.create_publisher(String, 'half/lab', 5)
    drive = node.create_publisher(Twist, 'cmd_vel', 1)
    wired = node.create_publisher(Twist, 'wired/cmd_vel', 1)
    reset = node.create_client(Trigger, 'reset_pose')

    def wait(test, seconds=9):
        end = time.monotonic()+seconds
        while not test():
            if time.monotonic() > end:
                raise RuntimeError(f'Line {test.__code__.co_firstlineno}: {upper()} {io()}')
            rclpy.spin_once(node, timeout_sec=.03)

    def upper():
        return seen.get('upper/state', {})

    def io():
        return seen.get('half/io/state', {})

    def power():
        return seen.get('half/power', {})

    def command(op, expected='', **options):
        old = seen.get('half/lab_result', {}).get('seq', 0)
        send.publish(String(data=json.dumps(dict(options, op=op))))
        wait(lambda: seen.get('half/lab_result', {}).get('seq', 0) > old)
        assert seen['half/lab_result']['error'] == expected, seen['half/lab_result']

    wait(lambda: io().get('started') and len(seen) >= 6 and send.get_subscription_count()
         and wired.get_subscription_count() and drive.get_subscription_count() and reset.service_is_ready(), 30)
    assert len(seen['diagnostics'].status) == 5
    assert 0 < seen['battery_state'].percentage < 1 and seen['battery_state'].current < 0
    command('bank', count=2, wh=1300, soc=.6)
    command('swap', 'mixed_packs', wh=1000, soc=1)
    command('swap', wh=1300, soc=1)
    wait(lambda: power().get('swaps') == 1)
    assert power()['capacity_wh'] == 2600
    command('dock', id='cold')
    wait(lambda: upper().get('startable'))
    assert all(upper()['contacts']+upper()['locks']) and upper()['powered']
    command('start')
    wait(lambda: upper()['task'] == 'cool' and power()['upper_w'] == 180)
    wait(lambda: upper()['reading'].get('cold_c', 18) < 17.5)
    move = Twist()
    move.linear.x = .55
    wired.publish(move)
    wait(lambda: io()['source'] == 'wired')
    drive.publish(Twist())  # lower priority
    wait(lambda: power()['traction_w'] > 0 and seen['odom'].pose.pose.position.x > .02)
    wait(lambda: io()['source'] == 'idle' and seen['odom'].twist.twist.linear.x == 0.)
    print('Four seats and latches, live return, shared Wh, priority and timeout OK', flush=True)
    command('fault', kind='heartbeat')
    wait(lambda: upper()['fault'] == 'heartbeat' and power()['upper_w'] == 0)
    assert not upper()['powered']
    command('recover')
    wait(lambda: upper()['startable'])
    assert not upper()['task']
    command('undock', 'align')
    future = reset.call_async(Trigger.Request())
    wait(future.done)
    assert future.result().success
    command('fault', kind='link_mcu')
    wait(lambda: io()['link_fault'] == 'link_mcu' and not upper()['powered'])
    wait(lambda: not io()['stale'])
    command('recover')
    wait(lambda: upper()['startable'] and not io()['link_fault'])
    command('undock')
    wait(lambda: upper()['phase'] == 'empty')
    assert not upper()['data'] and not any(upper()['locks']) and power()['upper_wh'] > 0
    print('Data timeout, controller link loss, explicit recovery and separation OK', flush=True)
    command('cycle', end='a')
    wait(lambda: upper()['cycle']['phase'] == 'outbound', 25)
    wait(lambda: seen['odom'].pose.pose.position.x < -.1)
    wait(lambda: upper()['cycle']['phase'] == 'done', 25)
    record = upper()['cycle']
    assert 1.98 < record['distance_m'] < 2.01
    assert record['spent_wh'] > record['upper_wh'] > 0
    assert abs(seen['odom'].pose.pose.position.x) < .01
    print('Cold run with end A leading', record, flush=True)


def external(node, scale):
    seen = {}
    node.create_subscription(String, 'upper/state', lambda m: seen.update(json.loads(m.data)), 5)
    send = node.create_publisher(String, 'half/lab', 5)

    def wait(check, timeout=10):
        end = time.monotonic()+timeout
        while not check():
            if time.monotonic() > end:
                raise RuntimeError(f'External device at line {check.__code__.co_firstlineno}: {seen}')
            rclpy.spin_once(node, timeout_sec=.03)

    wait(lambda: seen.get('id') == 'scale' and seen['startable'] and send.get_subscription_count(), 30)
    send.publish(String(data='{"op":"conditions","payload_kg":34,"grade_pct":0}'))
    send.publish(String(data='{"op":"start"}'))
    wait(lambda: seen['reading'].get('kg') == 34 and seen['draw_w'] == 24)
    scale.send_signal(signal.SIGINT)
    scale.wait(timeout=10)
    wait(lambda: seen['fault'] == 'heartbeat')
    assert not seen['powered'] and seen['draw_w'] == 0
    print('External weighing module reports 34 kg. Node loss cuts virtual power.', flush=True)


def run(custom):
    root = Path(__file__).resolve().parents[1]
    args = ['ros2', 'launch', 'half_sim', 'sim.launch.py']
    scale = None
    if custom:
        os.environ['ROS_DOMAIN_ID'] = '55'
        args += ['emulator:=false', 'upper:='+str(root/'examples/scale.json')]
        scale = subprocess.Popen([sys.executable, str(root/'examples/scale.py')], start_new_session=True)
    proc = subprocess.Popen(args, start_new_session=True)
    rclpy.init()
    node = rclpy.create_node('exchange_check')
    try:
        if custom:
            external(node, scale)
        else:
            exercise(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
            proc.wait(timeout=12)
        if scale and scale.poll() is None:
            scale.send_signal(signal.SIGINT)
            scale.wait(timeout=12)


if __name__ == '__main__':
    run(False)
    run(True)
