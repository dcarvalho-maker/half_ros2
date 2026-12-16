"""End-to-end checks. Starts a private simulator, exercise node and mirrored missions."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import time

os.environ['ROS_DOMAIN_ID'] = str(62 + os.getpid() % 27)
os.environ['ROS_AUTOMATIC_DISCOVERY_RANGE'] = 'LOCALHOST'

import rclpy
from std_msgs.msg import String
from std_srvs.srv import Trigger
from nav_msgs.msg import Odometry
from sensor_msgs.msg import JointState


def start(*args):
    return subprocess.Popen(['ros2', *args], start_new_session=True)


def stop(proc):
    if proc.poll() is None:
        if proc.args[1] == 'launch':
            proc.send_signal(signal.SIGINT)  # launch forwards it exactly once
        else:
            os.killpg(proc.pid, signal.SIGINT)
        proc.wait(timeout=20)


def check(repeats):
    rclpy.init()
    node = rclpy.create_node('half_workshop_check')
    seen = {}
    for topic in ('half/io/state','half/trials/report','companion/result','companion/state',
                  'half/approach/state','half/timeline'):
        node.create_subscription(String, topic,
                                 lambda msg, k=topic: seen.update({k:json.loads(msg.data)}), 5)
    for topic in ('half/reference', 'joint_states', 'companion/joint_states'):
        node.create_subscription(JointState, topic,
                                 lambda msg, k=topic: seen.update({k:dict(zip(msg.name, msg.position))}), 2)
    node.create_subscription(Odometry, 'odom',
                             lambda msg: seen.update(x=msg.pose.pose.position.x,
                                                     speed=msg.twist.twist.linear.x), 2)
    reset = node.create_client(Trigger, 'reset_pose')
    test = node.create_publisher(String, 'half/trials/request', 1)
    artist = node.create_publisher(String, 'companion/signature', 1)
    event = node.create_publisher(String, 'companion/event', 1)

    def wait(predicate, seconds=8):
        deadline = time.monotonic()+seconds
        while not predicate():
            if time.monotonic()>deadline:
                body = seen.get('companion/state',{}).get('body',{})
                info = (body, seen.get('half/io/state'), seen.get('companion/joint_states'))
                raise RuntimeError(f'Timeout at line {predicate.__code__.co_firstlineno}. {list(seen)} {info}')
            rclpy.spin_once(node,timeout_sec=.03)

    try:
        wait(lambda: seen.get('half/io/state',{}).get('started') and 'half/timeline' in seen and
             'x' in seen and 'companion/state' in seen and
             node.count_publishers('half/trials/report') and node.count_publishers('companion/result') and
             reset.service_is_ready() and artist.get_subscription_count() and
             event.get_subscription_count() and test.get_subscription_count(), 40)
        for case in ('ramp','warehouse','terrain','approach','balance'):
            test.publish(String(data=json.dumps(dict(version='half.trial/1',case=case,inputs={}))))
            wait(lambda: seen.get('half/trials/report',{}).get('case')==case)
            assert seen['half/trials/report']['samples'] and seen['x']==0.
        assert seen['half/trials/report']['samples'][-1]['mass_kg']==175
        print('Five trial reports on ROS with no motion',flush=True)
        for end in ('A','B'):
            seen.pop('half/trials/report', None)
            test.publish(String(data=json.dumps(dict(version='half.trial/1',case='approach',
                inputs=dict(end=end, drive='ideal', fault='spike', module='cold')))))
            wait(lambda: 'half/trials/report' in seen)
            comparison = seen['half/trials/report']
            assert comparison['reference']['false_arrival'] and seen['x']==0.
            assert comparison['result']['confirmations']==3 and comparison['result']['in_band']
            assert comparison['module']['total_kg']==175
        print('Isolated 20 mm return, two directions and cold box verified', flush=True)
        sig = json.loads((Path(__file__).resolve().parents[1]/'examples/welcome.json').read_text())
        artist.publish(String(data=json.dumps(sig)))
        wait(lambda: seen.get('companion/result',{}).get('accepted'))
        event.publish(String(data=sig['event']))
        wait(lambda: seen['companion/state'].get('signature')==sig)
        artist.publish(String(data=json.dumps(dict(sig, event='halted'))))
        wait(lambda: not seen['companion/result']['accepted'])
        assert seen['x']==0.
        print('Custom eyes, sound score and reserved cue rejection on ROS',flush=True)
        gesture = json.loads((Path(__file__).resolve().parents[1]/'examples/with_me.json').read_text())
        artist.publish(String(data=json.dumps(gesture)))
        wait(lambda: seen['companion/result'].get('accepted'))
        event.publish(String(data='Attends-moi !'))
        wait(lambda: seen['companion/state'].get('signature')==gesture and
             seen['companion/state']['body']['active'])
        event.publish(String(data='Stop !'))
        wait(lambda: seen['companion/state']['body']['phase']=='down' and
             abs(seen.get('companion/joint_states',{}).get('deck_lift',0.) + .1) < 1e-9, 12)
        q = seen['companion/joint_states']
        assert q['ag_steer'] and q['ag_suspension'] and q['ag_level']==-q['ag_suspension']
        assert seen['companion/state']['brake'] and seen['x']==0.
        assert seen['joint_states']['deck_lift']==seen['half/reference']['deck_lift']==0.
        assert not any(seen['joint_states'].values()) and not any(seen['half/reference'].values())
        future = reset.call_async(Trigger.Request())
        wait(future.done)
        assert not future.result().success and 'stand_first' in future.result().message
        event.publish(String(data='Debout'))
        wait(lambda: not seen['companion/state']['body']['held'] and
             seen['companion/joint_states']['deck_lift']==0., 12)
        assert seen['speed']==seen['x']==0.
        print('ROS companion crouched and rose. Joint feedback and references stayed at rest.',flush=True)
        character = json.loads((Path(__file__).resolve().parents[1]/'examples/tempo.json').read_text())
        artist.publish(String(data=json.dumps(character)))
        wait(lambda: seen['companion/result'].get('event')=='character')
        assert seen['companion/result']['name'] == 'Tempo'
        event.publish(String(data='bonjour'))
        wait(lambda: seen['companion/state'].get('signature')==character['signatures'][0])
        artist.publish(String(data=json.dumps(dict(character, signatures=character['signatures'][1:]))))
        wait(lambda: not seen['companion/result']['accepted'])
        assert seen['companion/state']['character']=='Tempo'
        wait(lambda: seen['companion/state']['event']=='idle')
        print('Complete character accepted, incomplete replacement refused',flush=True)
        for i in range(repeats+1):
            for end in ('A','B'):
                future=reset.call_async(Trigger.Request())
                wait(future.done)
                assert future.result().success, (future.result().message, seen.get('half/io/state'),
                                                 seen.get('half/timeline',{}).get('events',[])[-2:])
                wait(lambda: abs(seen['x'])<1e-4)
                seen.pop('half/approach/state',None)
                failed = i==repeats
                cmd = ['ros2','run','half_sim','approach','--ros-args','-p','end:='+end,
                       '-p','wait_for_observer:=true']
                if failed:
                    cmd.extend(['-p','drop_after_s:=1.0'])
                proc = subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                        text=True, start_new_session=True)
                try:
                    wait(lambda: proc.poll() is not None, 35)
                    output=proc.communicate(timeout=3)[0]
                    if (proc.returncode==0)==failed or (failed and 'Stale laser scan' not in output):
                        raise AssertionError((output[-1200:], seen.get('half/io/state'),
                                              seen.get('half/timeline',{}).get('events',[])[-2:]))
                    expected='stale_scan' if failed else 'arrived'
                    try:
                        wait(lambda: seen.get('half/approach/state',{}).get('result')==expected
                             and seen.get('speed')==0.)
                    except RuntimeError as exc:
                        raise AssertionError((end, expected, output[-1500:],
                                              seen.get('half/approach/state'), seen.get('speed'))) from exc
                    status=seen['half/approach/state']
                    assert status['end']==end
                    if failed:
                        assert 'Stale laser scan' in output and abs(seen['x'])<2.
                    else:
                        assert status['confirmations']==3 and status['command_m_s']==0.
                        assert abs(abs(seen['x'])-3.80)<.03 and (seen['x']<0)==(end=='A')
                    print(i+1,end,expected,round(seen['x'],4),'m maxGap',
                          round(1000*status['max_gap_s']),'ms',
                          'source/transport/loop (ms)',
                          *(round(1000*status[k]) for k in
                            ('max_stamp_gap_s','max_transport_s','max_loop_gap_s')),flush=True)
                finally:
                    stop(proc)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--repeat', type=int, choices=range(1, 21), default=1)
    repeats = parser.parse_args().repeat
    simulation=start('launch','half_sim','sim.launch.py')
    trials=start('run','half_sim','trials')
    try:
        check(repeats)
    finally:
        stop(trials)
        stop(simulation)
