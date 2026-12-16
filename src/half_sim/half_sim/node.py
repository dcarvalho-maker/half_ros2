"""Ideal joint tracking, virtual work, one exchange bay and a 2D range sensor."""
import json
from math import cos, pi, sin
from time import monotonic

from ament_index_python.packages import get_package_share_path
from diagnostic_msgs.msg import DiagnosticArray
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import BatteryState, JointState, LaserScan
from std_msgs.msg import String
from std_srvs.srv import Trigger
from tf2_ros import TransformBroadcaster

from half_control.kinematics import STOP
from half_control.node import Controller, add_passive, run
from .signature import from_json
from .display import TrayDisplay, transform
from .energy import Assumptions
from .equipment import catalog
from .lab import Lab
from .systems import Monitor, Operator, diagnostics
from .world import STEP, scan
from .balance import live_balance


def decode(msg):
    try:
        if len(msg.data) <= 2048:
            return json.loads(msg.data)
    except (ValueError, RecursionError):
        pass
    return None


def packet(value):
    return String(data=json.dumps(value, allow_nan=False, separators=(',', ':')))


class Simulator(Controller):
    def __init__(self):
        super().__init__('half_sim')
        self.odom = self.create_publisher(Odometry, 'odom', 5)
        self.joints = self.create_publisher(JointState, 'joint_states', 5)
        self.lidar = self.create_publisher(LaserScan, 'scan', 3)
        self.tf = TransformBroadcaster(self)
        root = get_package_share_path('half_description')/'modules'
        config = get_package_share_path('half_sim')/'config/energy.json'
        modules, initial = catalog(root, self.declare_parameter('upper', 'default').value)
        self.lab = Lab(self.profile, modules, initial, Assumptions.load(
            self.declare_parameter('energy_config', str(config)).value),
            self.declare_parameter('packs', 0).value, self.declare_parameter('pack_wh', 1000).value,
            monitor=Monitor())
        self.operator = Operator()
        self.io_request = self.create_publisher(String, 'half/io/request', 1)
        self.io_state = self.create_publisher(String, 'half/io/state', 5)
        self.diagnostic = self.create_publisher(DiagnosticArray, 'diagnostics', 5)
        self.create_subscription(String, 'half/io/feedback', lambda m:
                                 self.lab.monitor.receive(decode(m), monotonic()), 1)
        for source in ('wired', 'radio'):
            self.create_subscription(Twist, source+'/cmd_vel',
                                     lambda m, s=source: self.command(m, False, s), 1)
        self.tray_display = TrayDisplay(self)
        self.power = self.create_publisher(String, 'half/power', 5)
        self.battery = self.create_publisher(BatteryState, 'battery_state', 5)
        self.module = self.create_publisher(String, 'upper/state', 5)
        self.trace = self.create_publisher(String, 'half/timeline', 2)
        self.recorded = None
        self.request = self.create_publisher(String, 'upper/request', 5)
        self.result = self.create_publisher(String, 'half/lab_result', 5)
        self.create_subscription(String, 'half/lab', self.lab_input, 5)
        self.create_subscription(String, 'upper/feedback', self.feedback, 5)
        self.previous_signal = None
        self.sample_id = 0
        self.cue = self.create_publisher(String, 'companion/state', 5)
        self.friend = self.lab.friend
        self.display_joints = self.create_publisher(JointState, 'companion/joint_states', 5)
        self.create_subscription(String, 'companion/event', self.say, 5)
        self.create_subscription(String, 'companion/signature', self.signature, 3)
        self.signature_ack = self.create_publisher(String, 'companion/result', 3)
        self.create_service(Trigger, 'reset_pose', self.reset)
        self.pose = STOP
        self.next_scan = None
        self.get_logger().info(f'Simulation only | {self.profile.key} | {self.profile.joints}')

    def say(self, msg):
        if self.lab.say(msg.data, self.authority, monotonic()) == 'down':
            self.height = self.drive.lift

    def signature(self, msg):
        try:
            data = from_json(msg.data)
            if self.lab.blocked or self.lab.moving or self.lab.cycle.active or self.authority.halted:
                self.signature_ack.publish(packet(dict(accepted=False, error='busy')))
                return
            event = self.friend.register(data)
            self.signature_ack.publish(packet(dict(event=event, name=data['name'], accepted=True)))
        except (ValueError, TypeError, RecursionError, OverflowError):
            self.signature_ack.publish(packet(dict(accepted=False, error='invalid_signature')))

    def reset(self, req, res):
        if self.lab.blocked or self.lab.moving or self.authority.halted or self.lab.cycle.active:
            reason = (self.lab.fault or ('stand_first' if self.lab.body.held else 'halted' if self.authority.halted else
                      'cycle' if self.lab.cycle.active else 'moving' if self.lab.moving else 'transfer'))
            res.success, res.message = False, 'Pose reset refused: '+reason
            return res
        self.pose = STOP
        self.authority.clear()
        res.success, res.message = True, 'Simulation pose reset'
        return res

    def command(self, msg, auto, source='local'):
        if self.lab.cycle.active:
            if not auto:
                self.lab.cycle.cancel(self.lab.dock, 'manual')
                self.authority.clear()
            return
        if not self.lab.blocked and (auto or self.operator.accept(self.authority, source, monotonic())):
            super().command(msg, auto)

    def lift(self, msg):
        if not self.lab.blocked and not self.lab.cycle.active:
            super().lift(msg)

    def enable(self, req, res):
        if req.data and (self.lab.blocked or self.operator.local(self.authority) or self.lab.cycle.active):
            res.success, res.message = False, 'Busy, local override or fault'
            return res
        if not req.data:
            self.lab.cycle.cancel(self.lab.dock, 'interrupted')
        return super().enable(req, res)

    def lab_input(self, msg):
        cmd = decode(msg)
        if (isinstance(cmd, dict) and cmd.get('op') == 'cycle' and
                (self.operator.local(self.authority) or self.authority.mission)):
            self.lab.last = dict(seq=self.lab.last['seq']+1, op='cycle', error='busy')
            self.result.publish(packet(self.lab.last))
            return
        result = self.lab.command(cmd, self.pose, self.drive.lift, self.authority.halted, now=monotonic())
        if not result['error'] and (self.lab.blocked or result['op'] in ('recover', 'stop', 'bank')):
            self.authority.clear()
            self.height = self.drive.lift
        self.result.publish(packet(result))

    def feedback(self, msg):
        self.lab.dock.receive(decode(msg), monotonic())

    def compute(self, now, dt):
        out, self.height, self.pose = self.lab.tick(
            now, dt, self.drive, self.authority, self.height, self.pose)
        return out

    def telemetry(self, now, stamp, range_m):
        d, e = self.lab.dock, self.lab.energy
        self.sample_id += 1
        meta = dict(v=1, sample=self.sample_id, stamp_s=stamp.sec+stamp.nanosec*1e-9,
                    profile=self.profile.key, simulation=True)
        module = dict(d.state(self.pose, self.drive.lift, now), cycle=self.lab.cycle.state(), **meta)
        module['balance'] = live_balance(d, e, self.drive.lift)
        power = dict(e.state(), rejected_w=self.lab.rejected, **meta)
        source = self.operator.source(self.authority)
        links = dict(self.lab.monitor.snapshot(now), source=source, **meta)
        self.io_request.publish(packet(self.lab.monitor.request(now)))
        self.io_state.publish(packet(links))
        self.diagnostic.publish(diagnostics(stamp, links, power, module, source))
        self.module.publish(packet(module))
        if self.lab.events and (self.lab.events[-1] is not self.recorded or self.sample_id % 10 == 0):
            self.recorded = self.lab.events[-1]
            self.trace.publish(packet(dict(events=self.lab.events, **meta)))
        self.power.publish(packet(power))
        self.tray_display.update(d.module, module['tray'], stamp, self.tf)
        request = d.request(now, e, range_m)
        if request:
            self.request.publish(packet(request))
        battery = BatteryState()
        battery.header.frame_id, battery.header.stamp = 'base_link', stamp
        battery.present = True
        battery.percentage = float(e.bank.soc)
        battery.power_supply_status = (BatteryState.POWER_SUPPLY_STATUS_DISCHARGING
                                       if power['pack_w'] else BatteryState.POWER_SUPPLY_STATUS_NOT_CHARGING)
        battery.location = 'simulated constant voltage bank'
        battery.voltage, battery.current = float(power['virtual_bus_v']), power['current_a']
        battery.capacity = battery.design_capacity = e.bank.capacity / battery.voltage
        battery.charge = e.bank.wh / battery.voltage
        battery.temperature = float('nan')
        if 'bms' not in links['stale']:
            self.battery.publish(battery)
        signal = ('' if self.lab.link == 'waiting' else 'fault' if self.lab.fault else 'low' if power['low'] else
                  'done' if d.result == 'done' else 'accepted' if d.phase == 'ready' else '')
        if signal and signal != self.previous_signal:
            if not self.lab.dock.passive or signal in ('fault', 'low'):
                self.friend.hear(signal, now=now)
        self.previous_signal = signal

    def publish_scan(self, stamp):
        # Anchor the 10 Hz schedule to monotonic time. Drop missed periods,
        # never replay old poses and keep the actual acquisition timestamp.
        now = monotonic()
        if self.next_scan is not None and now < self.next_scan:
            return None
        if self.next_scan is None or now-self.next_scan >= .1:
            self.next_scan = now
        self.next_scan += .1
        laser = LaserScan()
        laser.header.stamp, laser.header.frame_id = stamp, 'laser'
        laser.angle_min, laser.angle_max, laser.angle_increment = -pi, pi-STEP, STEP
        laser.range_min, laser.range_max, laser.scan_time = .02, 16., .1
        laser.ranges = scan(self.pose)
        self.lidar.publish(laser)
        return laser

    def apply(self, out, msg, dt):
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
        laser = self.publish_scan(msg.header.stamp)
        self.tf.sendTransform(transform(msg.header.stamp, 'odom', 'base_link', x, y, 0., yaw))
        state = self.lab.cue
        self.cue.publish(packet(state))
        # Separate visualisation stream. Never feed an artist's pose back into
        # joint tracking, odometry, the command reference or ros2_control.
        display = JointState()
        display.header.stamp = msg.header.stamp
        display.name = list(msg.name)
        overlay = state['body']['joints']
        display.position = [float(overlay.get(k,x)) for k,x in zip(msg.name,msg.position)]
        self.display_joints.publish(display)
        if laser is not None:
            self.telemetry(monotonic(), msg.header.stamp, laser.ranges[180])


def main():
    run(Simulator)
