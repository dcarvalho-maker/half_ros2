"""Mirrored, opt-in virtual wall approach. No automatic retries after a fault."""
import json
from time import monotonic

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool, String
from std_srvs.srv import SetBool

from .wall import WallGuard, fan


def main():
    rclpy.init()
    node = Node('half_approach')
    target = float(node.declare_parameter('target', 2.2).value)
    end = str(node.declare_parameter('end', 'B').value).upper()
    loss_after = float(node.declare_parameter('drop_after_s', 0.).value)
    observe_required = node.declare_parameter('wait_for_observer', False).value
    guard = WallGuard(end, target)
    pub = node.create_publisher(Twist, 'mission/cmd_vel', 1)
    cue = node.create_publisher(String, 'companion/event', 1)
    report = node.create_publisher(String, 'half/approach/state', 5)
    client = node.create_client(SetBool, 'mission/enable')
    enabled = armed_at = None
    granted = False
    resting_since = odom_stamp = previous_scan = None
    timing = dict(max_stamp_gap_s=0., max_transport_s=0., max_loop_gap_s=0.)

    def snapshot(now):
        return dict(guard.state(now), **timing)

    def motion(msg):
        nonlocal resting_since, odom_stamp
        stamp = msg.header.stamp
        stamp_ns = stamp.sec*10**9 + stamp.nanosec
        if odom_stamp is not None and stamp_ns <= odom_stamp:
            return
        twist = msg.twist.twist
        if (armed_at is None or guard.requested is None or
                not all(abs(x) <= 1e-4 for x in
                        (twist.linear.x, twist.linear.y, twist.angular.z))):
            resting_since = None
        elif resting_since is None or odom_stamp is None or stamp_ns-odom_stamp > 150_000_000:
            resting_since = stamp_ns
        odom_stamp = stamp_ns

    def update(msg):
        nonlocal previous_scan
        if armed_at is None:
            return
        now = monotonic()
        if loss_after > 0 and now-armed_at >= loss_after:
            return
        points = fan(msg.ranges, msg.angle_min, msg.angle_increment,
                     msg.range_min, msg.range_max, end)
        stamp = msg.header.stamp
        stamp_ns = stamp.sec*10**9 + stamp.nanosec
        delay = (node.get_clock().now().nanoseconds-stamp_ns)*1e-9
        if previous_scan is not None and stamp_ns > previous_scan:
            interval = (stamp_ns-previous_scan)*1e-9
            timing['max_stamp_gap_s'] = max(timing['max_stamp_gap_s'], interval)
        previous_scan = max(previous_scan or stamp_ns, stamp_ns)
        timing['max_transport_s'] = max(timing['max_transport_s'], delay)
        stationary = (resting_since is not None and resting_since <= stamp_ns
                      and abs(stamp_ns-odom_stamp) <= 150_000_000)
        guard.observe(now, points, delay, at_rest=stationary, sequence=stamp_ns)

    def authority(msg):
        nonlocal enabled
        if enabled is not None or msg.data:
            enabled = msg.data

    # Only a fresh frame is useful. Do not queue retries of older scans.
    latest = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT)
    node.create_subscription(LaserScan, 'scan', update, latest)
    node.create_subscription(Odometry, 'odom', motion, 5)
    node.create_subscription(Bool, 'mission/enabled', authority, 1)
    deadline = monotonic()+8
    try:
        while not (client.service_is_ready() and pub.get_subscription_count() and
                   node.count_publishers('scan') and node.count_publishers('odom') and
                   (not observe_required or report.get_subscription_count())):
            if monotonic() > deadline:
                if observe_required and not report.get_subscription_count():
                    raise RuntimeError('Approach report observer not discovered')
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
        previous_spin = armed_at
        last_send = 0.
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=.02)
            now = monotonic()
            timing['max_loop_gap_s'] = max(timing['max_loop_gap_s'], now-previous_spin)
            previous_spin = now
            if enabled is False and not guard.result:
                guard.result = 'revoked'
            if not guard.result and now-armed_at > 2 and (enabled is None or guard.last is None):
                guard.result = 'not_ready'
            if not guard.result and now-armed_at > 20:
                guard.result = 'timeout'
            velocity = guard.sample(now)
            if guard.result or now-last_send >= .04:
                report.publish(String(data=json.dumps(snapshot(now), allow_nan=False)))
                if guard.result == 'arrived':
                    node.get_logger().info(f'Done at {guard.distance:.3f} m from wall {end}')
                    cue.publish(String(data='done'))
                    break
                if guard.result:
                    reason = 'Stale laser scan' if guard.result == 'stale_scan' else guard.result
                    raise RuntimeError(f'{reason} {snapshot(now)}')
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
        try:
            # A deliberate loss mission can finish before DDS discovery has
            # settled. Drain the report only after requesting zero and release.
            if rclpy.ok() and granted and observe_required and guard.result:
                if not report.wait_for_all_acked(Duration(seconds=1)):
                    node.get_logger().warning('Approach report acknowledgement timed out')
        finally:
            node.destroy_node()
            rclpy.try_shutdown()
