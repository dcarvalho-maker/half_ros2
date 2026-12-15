"""Shared ROS command interface, also usable on the optional mock bench."""
from math import isfinite
from time import monotonic

import rclpy
from geometry_msgs.msg import Twist
from rclpy.executors import ExternalShutdownException
from rclpy.impl.implementation_singleton import rclpy_implementation as _rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import Bool, Float64, Float64MultiArray, String
from std_srvs.srv import SetBool

from half_control.kinematics import Authority, Drive, STOP
from half_description.geometry import PROFILES, V20


class Controller(Node):
    def __init__(self, name='half_controller'):
        super().__init__(name)
        self.profile = PROFILES[self.declare_parameter('profile', 'v20').value]
        self.drive = Drive(self.profile)
        self.authority = Authority(self.declare_parameter('timeout', .35).value)
        self.height = 0.
        self.create_subscription(Twist, 'cmd_vel', lambda m: self.command(m, False), 1)
        self.create_subscription(Twist, 'mission/cmd_vel', lambda m: self.command(m, True), 1)
        self.create_subscription(Float64, 'deck_target', self.lift, 1)
        self.create_service(SetBool, 'halt', self.halt)
        self.create_service(SetBool, 'mission/enable', self.enable)
        self.reference = self.create_publisher(JointState, 'half/reference', 5)
        self.status = self.create_publisher(String, 'half/status', 5)
        self.enabled = self.create_publisher(Bool, 'mission/enabled', 5)
        self.previous = monotonic()
        self.create_timer(.02, self.tick)

    def lift(self, msg):
        if isfinite(msg.data) and not self.authority.halted:
            self.height = msg.data

    def command(self, msg, auto):
        self.authority.receive((msg.linear.x, msg.linear.y, msg.angular.z), monotonic(), auto)

    def halt(self, req, res):
        self.authority.halt(req.data)
        self.height = self.drive.lift
        res.success, res.message = True, 'halted' if req.data else 'awaiting new command'
        return res

    def enable(self, req, res):
        self.authority.enable(req.data)
        res.success = req.data == self.authority.mission
        res.message = 'mission enabled' if self.authority.mission else 'mission disabled'
        return res

    def tick(self):
        now = monotonic()
        dt, self.previous = now-self.previous, now
        if not 0 < dt <= self.authority.timeout:
            self.authority.clear()
            dt = .02
        out = self.compute(now, min(dt, .1))
        stamp = self.get_clock().now().to_msg()
        msg = JointState()
        msg.header.stamp = stamp
        msg.name, msg.position, msg.velocity = self.profile.joints, out.positions, out.rates
        self.reference.publish(msg)
        self.apply(out, msg, min(dt, .1))
        self.status.publish(String(data=out.status))
        self.enabled.publish(Bool(data=self.authority.mission))

    def compute(self, now, dt):
        return self.drive.step(self.authority.sample(now), self.height, dt, self.authority.halted)

    def apply(self, out, msg, dt):
        raise NotImplementedError


def add_passive(profile, msg):
    """Expand actual lift feedback for TF without adding motor commands."""
    if 'deck_lift' not in msg.name:
        return msg
    i = msg.name.index('deck_lift')
    lift = msg.position[i]
    pos = profile.passive(lift)
    if msg.velocity:
        vel = msg.velocity[i]
        after = profile.passive(lift+vel*1e-6)
        msg.velocity.extend((after[k]-x)*1e6 for k, x in pos.items())
    if msg.effort:
        msg.effort.extend([0.]*len(pos))
    msg.name.extend(pos.keys())
    msg.position.extend(pos.values())
    return msg


class Bench(Controller):
    def __init__(self):
        super().__init__()
        if self.profile != V20:
            raise ValueError('The mock controller YAML is specific to V20')
        self.display = self.create_publisher(JointState, 'half/display_states', 5)
        self.create_subscription(JointState, 'joint_states',
                                 lambda msg: self.display.publish(add_passive(V20, msg)), 5)
        self.position = self.create_publisher(Float64MultiArray, 'position_group/commands', 1)
        self.velocity = self.create_publisher(Float64MultiArray, 'velocity_group/commands', 1)

    def apply(self, out, msg, dt):
        self.position.publish(Float64MultiArray(data=out.positions[:5]))
        self.velocity.publish(Float64MultiArray(data=out.rates[5:]))


def run(factory):
    rclpy.init()
    node = factory()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except _rclpy.RCLError as exc:
        # SIGINT may invalidate the context while spin is creating a wait set.
        if rclpy.ok() or 'context is not valid' not in str(exc):
            raise
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


def main():
    run(Bench)
