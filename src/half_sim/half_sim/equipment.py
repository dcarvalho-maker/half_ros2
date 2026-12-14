"""Example virtual UpperHALF devices. No actuator or CAN path."""
import json
from pathlib import Path
from time import monotonic

from half_description.model import read_module
from .energy import number

ACTIONS = ('cool', 'deliver', 'unload', 'inventory', 'survey', 'extend', 'share')
MOBILE_TASKS = ('cool', 'survey', 'extend')


def catalog(directory, extra='default'):
    items = {}
    for path in sorted(Path(directory).glob('*.json')):
        item = read_module(path)
        if item['id'] in items:
            raise ValueError('Duplicate UpperHALF ID')
        items[item['id']] = item
    if extra != 'default' and extra not in items:
        item = read_module(extra)
        if item['id'] in items and item != items[item['id']]:
            raise ValueError('Use a new module ID for a custom file')
        items[item['id']] = item
        extra = item['id']
    return items, None if extra == 'default' else extra


class Device:
    """Respond only to matching, ordered requests. No independent authority."""
    def __init__(self, modules):
        self.modules = modules
        self.session = self.last = self.job = self.mount_id = None
        self.seq = -1
        self.elapsed = 0.
        self.temperature = 18.
        self.samples = 0

    def reply(self, request, now):
        mod = self.modules.get(request['id'])
        if mod is None or request['revision'] != mod['revision'] or request['protocol'] != 'half.sim/1':
            return
        action = mod['capabilities'][0]
        if action not in ACTIONS or request['action'] not in ('identify', 'idle', action):
            return
        if not isinstance(request['session'], str) or type(request['seq']) is not int:
            return
        if self.mount_id != request.get('mount_id'):
            self.temperature = 18.
            self.mount_id = request.get('mount_id')
        if self.session != request['session']:
            self.session, self.last, self.job, self.seq = request['session'], now, None, -1
        if request['seq'] <= self.seq:
            return
        dt = min(.25, max(0., now-self.last))
        self.seq, self.last = request['seq'], now
        if request['job'] != self.job:
            self.job, self.elapsed, self.samples = request['job'], 0., 0
            dt = 0.
        reading, done = {}, False
        active = request['action'] == action
        watts = 0. if request['action'] == 'identify' else mod['standby_w']
        if active:
            self.elapsed += dt
            watts = mod['power_w']
            t = self.elapsed
            if action == 'cool':
                self.temperature = max(4., self.temperature-1.6*dt)
                if self.temperature <= 4.:
                    watts = max(mod['standby_w'], watts*.2)
            elif action == 'deliver':
                reading = {'door_open': t < 5., 'delivered': t >= 5.}
                done = t >= 5.
            elif action == 'unload':
                reading = {'tilt_deg': round(40*min(1., t/2, max(0., (5-t)/2)), 1),
                           'empty': t >= 2.5}
                done = t >= 5.
            elif action == 'inventory':
                reading = {'tools': min(12, int(t*3))}
                done = t >= 4.
            elif action == 'survey':
                if number(request.get('range_m'), 0., 16.):
                    self.samples += 1
                    reading = {'samples': self.samples, 'range_m': request['range_m']}
            elif action == 'extend':
                reading = {'available_wh': request['aux_wh']}
                done = request['aux_wh'] <= 1e-8
            elif action == 'share':
                reading = {'received_wh': request['peer_wh']}
                done = request['peer_wh'] >= 1000.-1e-8
        if action == 'cool':
            if not active:
                self.temperature = min(18., self.temperature + .13*dt)
            reading = {'cold_c': round(self.temperature, 1)}
        return dict(id=mod['id'], revision=mod['revision'], protocol=mod['data_protocol'],
                    capability=action, session=self.session, seq=self.seq, job=self.job,
                    action=request['action'], draw_w=watts, reading=reading, done=done)


def main():
    from ament_index_python.packages import get_package_share_path
    from rclpy.node import Node
    from std_msgs.msg import String
    from half_control.node import run

    class Emulator(Node):
        def __init__(self):
            super().__init__('half_equipment')
            source = self.declare_parameter('upper', 'default').value
            self.device = Device(catalog(get_package_share_path('half_description')/'modules', source)[0])
            self.pub = self.create_publisher(String, 'upper/feedback', 5)
            self.create_subscription(String, 'upper/request', self.respond, 5)

        def respond(self, msg):
            if len(msg.data) > 1024:
                return
            try:
                reply = self.device.reply(json.loads(msg.data), monotonic())
                if reply:
                    self.pub.publish(String(data=json.dumps(reply, allow_nan=False)))
            except (TypeError, KeyError, ValueError, RecursionError, OverflowError):
                return

    run(Emulator)
