"""End-to-end check in a dedicated local ROS domain, including the example mission."""
import json
import os
import signal
import subprocess
import time

os.environ['ROS_DOMAIN_ID'] = str(60 + os.getpid() % 35)
os.environ['ROS_AUTOMATIC_DISCOVERY_RANGE'] = 'LOCALHOST'

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan, JointState
from std_msgs.msg import String, Float64
from std_srvs.srv import SetBool
from tf2_ros import Buffer, TransformListener


def check():
    rclpy.init()
    n = rclpy.create_node('half_test')
    data = {}
    tf = Buffer()
    listener = TransformListener(tf, n)
    for name, cls in [('odom', Odometry), ('joint_states', JointState),
                      ('scan', LaserScan), ('companion/state', String), ('half/io/state', String)]:
        n.create_subscription(cls, name, lambda m, k=name: data.update({k: m}), 5)
    cmd = n.create_publisher(Twist, 'cmd_vel', 1)
    lift = n.create_publisher(Float64, 'deck_target', 1)
    event = n.create_publisher(String, 'companion/event', 1)
    halt = n.create_client(SetBool, 'halt')

    def wait(predicate, seconds=5):
        end = time.monotonic()+seconds
        while not predicate():
            if time.monotonic() > end:
                raise RuntimeError(f'Timeout on line {predicate.__code__.co_firstlineno}. Seen {list(data)}')
            rclpy.spin_once(n, timeout_sec=.03)

    wait(lambda: len(data) == 5 and json.loads(data['half/io/state'].data)['started'] and
         cmd.get_subscription_count() and
         tf.can_transform('odom', 'upper_tray', rclpy.time.Time()) and
         tf.can_transform('odom', 'ag_wheel', rclpy.time.Time()), 24)
    assert len(data['joint_states'].name) == 17
    assert abs(data['scan'].ranges[180]-6.) < .01
    print('ROS graph, URDF, TF, scan and cargo ready', flush=True)
    event.publish(String(data='こんにちは'))
    wait(lambda: json.loads(data['companion/state'].data)['event'] == 'hello')
    assert data['odom'].pose.pose.position.x == 0.
    lift.publish(Float64(data=.02))
    wait(lambda: data['joint_states'].position[0] > .019)
    feedback = dict(zip(data['joint_states'].name, data['joint_states'].position))
    assert feedback['ag_suspension'] > .05
    assert feedback['ag_suspension'] == -feedback['ag_level']
    move = Twist()
    move.linear.x = -.35
    cmd.publish(move)
    wait(lambda: data['odom'].pose.pose.position.x < -.03)
    wait(lambda: data['odom'].twist.twist.linear.x == 0.)
    wait(lambda: json.loads(data['companion/state'].data)['lead'] == 'A')
    for pressed in (True, False):
        future = halt.call_async(SetBool.Request(data=pressed))
        wait(future.done)
        assert future.result().success
        if pressed:
            cmd.publish(move)
            wait(lambda: json.loads(data['companion/state'].data)['event'] == 'halted')
    wait(lambda: json.loads(data['companion/state'].data)['event'] != 'halted')
    assert data['odom'].twist.twist.linear.x == 0.
    print('Nonverbal greeting, lift, reverse, timeout, hold and release OK', flush=True)
    subprocess.run(['ros2', 'run', 'half_sim', 'approach'], timeout=26, check=True)
    wait(lambda: 3.74 < data['odom'].pose.pose.position.x < 3.83)
    wait(lambda: data['odom'].twist.twist.linear.x == 0.)
    print('Approach final X', data['odom'].pose.pose.position.x, flush=True)
    n.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    proc = subprocess.Popen(['ros2', 'launch', 'half_sim', 'sim.launch.py', 'upper:=cargo'],
                            start_new_session=True)
    try:
        check()
    finally:
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
            proc.wait(timeout=12)
