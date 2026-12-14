"""Example mission. Start at the origin facing B. Publish in a separate channel."""
import math
from time import monotonic

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool, String
from std_srvs.srv import SetBool


def approach_speed(distance, target):
    return min(.7, max(0., .9*(distance-target))) if math.isfinite(distance) else 0.


def main():
    rclpy.init()
    node = Node('half_approach')
    target = float(node.declare_parameter('target', 2.2).value)
    if not 2.1 <= target < 6:
        raise ValueError('Choose a target in [2.1, 6) metres')
    pub = node.create_publisher(Twist, 'mission/cmd_vel', 1)
    cue = node.create_publisher(String, 'companion/event', 1)
    client = node.create_client(SetBool, 'mission/enable')
    last = distance = None
    enabled = None

    def update(msg):
        nonlocal last, distance
        if msg.angle_increment <= 0:
            return
        i = round(-msg.angle_min/msg.angle_increment)
        if 0 <= i < len(msg.ranges) and msg.range_min <= msg.ranges[i] <= msg.range_max:
            last, distance = monotonic(), msg.ranges[i]

    def authority(msg):
        nonlocal enabled
        if enabled is not None or msg.data:
            enabled = msg.data

    node.create_subscription(LaserScan, 'scan', update, 1)
    node.create_subscription(Bool, 'mission/enabled', authority, 1)
    deadline = monotonic()+4
    try:
        while last is None or not client.service_is_ready() or not pub.get_subscription_count():
            if monotonic() > deadline:
                raise RuntimeError('No simulation ready')
            rclpy.spin_once(node, timeout_sec=.05)
        future = client.call_async(SetBool.Request(data=True))
        rclpy.spin_until_future_complete(node, future, timeout_sec=2.)
        if not future.done() or not future.result().success:
            raise RuntimeError('Mission not accepted')
        deadline = monotonic()+20
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=.05)
            if enabled is False:
                raise RuntimeError('Command authority revoked')
            if monotonic()-last > .35:
                raise RuntimeError('Stale laser scan')
            if monotonic() > deadline:
                raise RuntimeError('Approach timed out')
            if enabled is None:
                continue
            if distance <= target+.025:
                node.get_logger().info(f'Done at {distance:.3f} m from wall')
                cue.publish(String(data='done'))
                break
            msg = Twist()
            msg.linear.x = approach_speed(distance, target)
            pub.publish(msg)
    finally:
        if rclpy.ok():
            pub.publish(Twist())
            if enabled:
                future = client.call_async(SetBool.Request(data=False))
                rclpy.spin_until_future_complete(node, future, timeout_sec=.5)
        node.destroy_node()
        rclpy.try_shutdown()
