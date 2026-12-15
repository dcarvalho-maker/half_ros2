"""Mirrored, opt-in virtual wall approach. No automatic retries after a fault."""
import json
from time import monotonic

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool, String
from std_srvs.srv import SetBool

from .proximity import RangeGuard, reading


def main():
    rclpy.init()
    node = Node('half_approach')
    target = float(node.declare_parameter('target', 2.2).value)
    end = str(node.declare_parameter('end', 'B').value).upper()
    loss_after = float(node.declare_parameter('drop_after_s', 0.).value)
    guard = RangeGuard(end, target)
    pub = node.create_publisher(Twist, 'mission/cmd_vel', 1)
    cue = node.create_publisher(String, 'companion/event', 1)
    report = node.create_publisher(String, 'half/approach/state', 5)
    client = node.create_client(SetBool, 'mission/enable')
    enabled = armed_at = None
    granted = False

    def update(msg):
        if armed_at is None:
            return
        now = monotonic()
        if loss_after > 0 and now-armed_at >= loss_after:
            return
        d = reading(msg.ranges, msg.angle_min, msg.angle_increment,
                    msg.range_min, msg.range_max, end)
        stamp = msg.header.stamp
        delay = node.get_clock().now().nanoseconds*1e-9-(stamp.sec + stamp.nanosec*1e-9)
        guard.accept(now, d, delay)

    def authority(msg):
        nonlocal enabled
        if enabled is not None or msg.data:
            enabled = msg.data

    node.create_subscription(LaserScan, 'scan', update, 1)
    node.create_subscription(Bool, 'mission/enabled', authority, 1)
    deadline = monotonic()+8
    try:
        while not (client.service_is_ready() and pub.get_subscription_count() and
                   node.count_publishers('scan')):
            if monotonic() > deadline:
                raise RuntimeError('No simulation ready')
            rclpy.spin_once(node, timeout_sec=.04)
        future = client.call_async(SetBool.Request(data=True))
        rclpy.spin_until_future_complete(node, future, timeout_sec=2.)
        if not future.done() or not future.result().success:
            raise RuntimeError('Mission not accepted')
        granted = True
        # Demand a fresh scan after discovery and service negotiation.
        armed_at = monotonic()
        guard.epoch = armed_at
        last_send = 0.
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=.02)
            now = monotonic()
            if enabled is False and not guard.result:
                guard.result = 'revoked'
            if not guard.result and now-armed_at > 2 and (enabled is None or guard.last is None):
                guard.result = 'not_ready'
            if not guard.result and now-armed_at > 20:
                guard.result = 'timeout'
            velocity = guard.sample(now)
            if guard.result or now-last_send >= .04:
                report.publish(String(data=json.dumps(guard.state(now), allow_nan=False)))
                if guard.result == 'arrived':
                    node.get_logger().info(f'Done at {guard.distance:.3f} m from wall {end}')
                    cue.publish(String(data='done'))
                    break
                if guard.result:
                    reason = 'Stale laser scan' if guard.result == 'stale_scan' else guard.result
                    raise RuntimeError(f'{reason} {guard.state(now)}')
                if enabled and guard.last is not None:
                    msg = Twist()
                    msg.linear.x = float(velocity)
                    pub.publish(msg)
                last_send = now
    finally:
        if rclpy.ok() and granted:
            pub.publish(Twist())
            if enabled is not False:
                future = client.call_async(SetBool.Request(data=False))
                rclpy.spin_until_future_complete(node, future, timeout_sec=.5)
        node.destroy_node()
        rclpy.try_shutdown()
