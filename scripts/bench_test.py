"""Verify propagation through ros2_control, with no physical hardware."""
import os
import signal
import subprocess
import time

os.environ['ROS_AUTOMATIC_DISCOVERY_RANGE'] = 'LOCALHOST'
os.environ['ROS_DOMAIN_ID'] = '57'
import rclpy
from geometry_msgs.msg import Twist
from sensor_msgs.msg import JointState

rclpy.init()
node = rclpy.create_node('mock_test')
frames = []
display = []
node.create_subscription(JointState, 'half/display_states', display.append, 5)
sub = node.create_subscription(JointState, 'joint_states', frames.append, 5)
pub = node.create_publisher(Twist, 'cmd_vel', 1)
cmd = Twist()
cmd.linear.x = .5
launch = subprocess.Popen(['ros2', 'launch', 'half_control', 'mock.launch.py'],
                          start_new_session=True)
try:
    end = time.monotonic() + 40
    while time.monotonic() < end:
        pub.publish(cmd)
        rclpy.spin_once(node, timeout_sec=.08)
        if frames and display and 'ag_suspension' in display[-1].name:
            speeds = dict(zip(frames[-1].name, frames[-1].velocity))
            if all(speeds.get(k+'_roll', 0) > 1 for k in ('ag', 'ad', 'bg', 'bd')):
                print('Four mock wheel velocities and suspension feedback confirmed')
                break
    else:
        raise RuntimeError('Missing wheel velocity feedback')
finally:
    pub.publish(Twist())
    if launch.poll() is None:
        launch.send_signal(signal.SIGINT)
        launch.wait(timeout=12)
    node.destroy_node()
    rclpy.shutdown()
