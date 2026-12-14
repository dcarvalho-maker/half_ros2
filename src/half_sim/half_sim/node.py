"""Ideal joint tracking, odometry and a virtual 2D range sensor."""
import json
from math import cos, pi, sin
from time import monotonic

from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import JointState, LaserScan
from std_msgs.msg import String
from std_srvs.srv import Trigger
from tf2_ros import TransformBroadcaster

from half_control.kinematics import STOP
from half_control.node import Controller, add_passive, run
from .companion import Companion
from .world import STEP, advance, scan


class Simulator(Controller):
    def __init__(self):
        super().__init__('half_sim')
        self.odom = self.create_publisher(Odometry, 'odom', 5)
        self.joints = self.create_publisher(JointState, 'joint_states', 5)
        self.lidar = self.create_publisher(LaserScan, 'scan', 3)
        self.tf = TransformBroadcaster(self)
        self.cue = self.create_publisher(String, 'companion/state', 5)
        self.friend = Companion()
        self.create_subscription(String, 'companion/event', lambda m: self.friend.hear(m.data), 5)
        self.create_service(Trigger, 'reset_pose', self.reset)
        self.pose = STOP
        self.last_scan = 0.
        self.roll = self.drive.roll.copy()
        self.get_logger().info(f'Simulation only | {self.profile.key} | {self.profile.joints}')

    def reset(self, req, res):
        self.pose = STOP
        self.authority.clear()
        res.success, res.message = True, 'Simulation pose reset'
        return res

    def apply(self, out, msg, dt):
        pose = advance(self.pose, out.twist, dt, self.profile.envelope)
        if pose is None:
            out.status, out.twist = 'blocked', STOP
            self.drive.roll = self.roll.copy()
            n = len(self.roll)
            msg.position = list(msg.position[:-n]) + self.roll
            msg.velocity = list(msg.velocity[:-n]) + [0.]*n
            self.authority.clear()
        else:
            self.pose = pose
            self.roll = self.drive.roll.copy()
        self.joints.publish(add_passive(self.profile, msg))
        x, y, yaw = self.pose
        odom = Odometry()
        odom.header.stamp = msg.header.stamp
        odom.header.frame_id, odom.child_frame_id = 'odom', 'base_link'
        odom.pose.pose.position.x, odom.pose.pose.position.y = x, y
        odom.pose.pose.orientation.z, odom.pose.pose.orientation.w = sin(yaw/2), cos(yaw/2)
        twist = odom.twist.twist
        twist.linear.x, twist.linear.y, twist.angular.z = out.twist
        self.odom.publish(odom)
        tf = TransformStamped()
        tf.header, tf.child_frame_id = odom.header, 'base_link'
        tf.transform.translation.x, tf.transform.translation.y = x, y
        tf.transform.rotation = odom.pose.pose.orientation
        self.tf.sendTransform(tf)
        state = self.friend.state(out.status, out.twist)
        self.cue.publish(String(data=json.dumps(state)))
        now = monotonic()
        if now-self.last_scan >= .099:
            self.last_scan = now
            laser = LaserScan()
            laser.header.stamp = msg.header.stamp
            laser.header.frame_id = 'laser'
            laser.angle_min, laser.angle_max, laser.angle_increment = -pi, pi-STEP, STEP
            laser.range_min, laser.range_max, laser.scan_time = .02, 16., .1
            laser.ranges = scan(self.pose)
            self.lidar.publish(laser)


def main():
    run(Simulator)
