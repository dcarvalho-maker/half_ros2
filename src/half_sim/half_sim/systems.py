"""Liveness of virtual devices. No hardware traffic or firmware emulation."""
import json
from uuid import uuid4

LINKS = ('computer', 'mcu', 'bms', 'drives')
LINK_TIMEOUT = .6
PRIORITY = {'local': 1, 'radio': 2, 'wired': 3}


def inventory():
    from ament_index_python.packages import get_package_share_path
    path = get_package_share_path('half_sim')/'config/systems.json'
    data = json.loads(path.read_text())
    devices = data['devices']
    if (data['scope'] != 'simulation-only'
            or tuple(d['id'] for d in devices if d['mode'] == 'heartbeat') != LINKS):
        raise ValueError('Inventory must describe all monitored links')
    return devices


class Monitor:
    """Check each response against the original request time, even across restarts."""
    def __init__(self):
        self.epoch = uuid4().hex
        self.seq = 0
        self.pending = {}
        self.last = {}
        self.muted = ''
        self.trip = ''
        self.started = False

    def request(self, now):
        self.seq += 1
        self.pending = {k: t for k, t in self.pending.items() if now-t <= LINK_TIMEOUT}
        self.pending[self.seq] = now
        return dict(epoch=self.epoch, seq=self.seq)

    def receive(self, data, now):
        if not isinstance(data, dict) or data.get('epoch') != self.epoch:
            return
        seq, links = data.get('seq'), data.get('alive')
        if type(seq) is not int or seq not in self.pending or not isinstance(links, list):
            return
        sent = self.pending.pop(seq)
        if 0 <= now-sent <= LINK_TIMEOUT:
            for k in LINKS:
                if k in links and k != self.muted:
                    self.last[k] = max(sent, self.last.get(k, sent))

    def stale(self, now):
        return [k for k in LINKS if k not in self.last or not 0 <= now-self.last[k] < LINK_TIMEOUT]

    def update(self, now):
        stale = self.stale(now)
        if not stale:
            self.started = True
        elif self.started and not self.trip:
            self.trip = 'link_'+stale[0]
            self.muted = ''  # End an injected outage. The trip remains latched.
        return self.trip or ('' if self.started else 'waiting')

    def recover(self, now):
        if self.muted or self.stale(now):
            raise ValueError('waiting')
        self.trip = ''

    def snapshot(self, now):
        return dict(link_fault=self.trip, muted=self.muted, started=self.started,
                    stale=self.stale(now), timeout_s=LINK_TIMEOUT,
                    age_s={k: now-self.last[k] if k in self.last else None for k in LINKS})


class Operator:
    """The last live manual stream prevents lower priority takeover until expiry."""
    def __init__(self):
        self.name = None

    def source(self, authority):
        if authority.halted:
            return 'halt'
        if authority.mission:
            return 'mission'
        return self.name if authority.last is not None and self.name else 'idle'

    def accept(self, authority, name, now):
        authority.sample(now)
        active = self.source(authority)
        if authority.halted or PRIORITY.get(active, 0) > PRIORITY[name]:
            return False
        self.name = name
        return True

    def local(self, authority):
        return self.source(authority) in ('wired', 'radio')


def diagnostics(stamp, links, power, upper, source):
    from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
    array = DiagnosticArray()
    array.header.stamp = stamp
    for key in (*LINKS, 'upper'):
        values = {'source': source, 'scope': 'simulation-only'}
        level, message = DiagnosticStatus.OK, 'simulated'
        if key == 'upper':
            message = upper['fault'] or upper['phase']
            if upper['fault']:
                level = DiagnosticStatus.ERROR
            values.update(contacts=sum(upper['contacts']), locks=sum(upper['locks']),
                          module=upper['id'], data=upper['data'], power_w=upper['draw_w'])
        else:
            values.update(age_s=links['age_s'][key])
            if key == 'bms':
                values.update(soc=power['soc'], pack_w=power['pack_w'])
                if power['low']:
                    level, message = DiagnosticStatus.WARN, 'low'
            if key == 'drives':
                values.update(traction_w=power['traction_w'], count=len(power['motors']))
            if ((key == 'bms' and power['fault'] == 'reserve') or
                    (key == 'drives' and power['fault'] and power['fault'] != 'reserve')):
                level, message = DiagnosticStatus.ERROR, power['fault']
            if links['link_fault'] == 'link_'+key:
                level, message = DiagnosticStatus.ERROR, 'acknowledgement required'
            if key in links['stale']:
                level, message = DiagnosticStatus.STALE, 'waiting for fresh feedback'
        array.status.append(DiagnosticStatus(
            name='HALF/'+key, hardware_id='virtual/'+key, level=level, message=message,
            values=[KeyValue(key=k, value=str(v)) for k, v in values.items()]))
    return array


def main():
    from rclpy.node import Node
    from std_msgs.msg import String
    from half_control.node import run

    class Electronics(Node):
        def __init__(self):
            super().__init__('half_electronics')
            self.links = [d['id'] for d in inventory() if d['mode'] == 'heartbeat']
            self.pub = self.create_publisher(String, 'half/io/feedback', 1)
            self.create_subscription(String, 'half/io/request', self.respond, 1)

        def respond(self, msg):
            if len(msg.data) > 256:
                return
            try:
                request = json.loads(msg.data)
                if isinstance(request['epoch'], str) and type(request['seq']) is int:
                    data = dict(epoch=request['epoch'], seq=request['seq'], alive=self.links)
                    self.pub.publish(String(data=json.dumps(data)))
            except (TypeError, KeyError, ValueError, RecursionError):
                return

    run(Electronics)
