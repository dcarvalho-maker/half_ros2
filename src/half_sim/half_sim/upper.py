"""One simulated bay. The four seats and four latches give separate feedback."""
from math import cos, hypot, pi, sin
from uuid import uuid4

from .energy import number
from .equipment import MOBILE_TASKS

FEET = ('ag', 'ad', 'bg', 'bd')
SEAT = .740 - .172 - .5341
LOW = -.05
TRAVEL = .06
HEARTBEAT = .65
ACTIVE = ('lifting', 'ready', 'running', 'returning')
LINK = ('identifying',) + ACTIVE
TRANSITIONS = ('lowering', 'seating', 'locking', 'identifying', 'lifting',
               'returning', 'isolating', 'unlocking', 'separating')


def aligned(pose, mounts):
    """Match all four centres, with either end leading. Trial tolerance 25 mm."""
    x, y, a = pose
    ca, sa = cos(a), sin(a)
    direction = 1 if ca >= 0 else -1
    return all(hypot(x+(ca-direction)*u-sa*v, y+sa*u+(ca-direction)*v) <= .025
               for u, v in mounts)


class Dock:
    def __init__(self, profile, modules, initial=None):
        self.p, self.modules = profile, modules
        self.supported = profile.key == 'v20'
        self.phase = 'empty' if self.supported else 'unsupported'
        self.elapsed = 0.
        self.module = None
        self.contacts = [False]*4
        self.locks = [False]*4
        self.mounted = False
        self.fault = ''
        self.sim_fault = ''
        self.reason = ''
        self.seq = self.job = 0
        self.result = ''
        self.new_session()
        if initial:
            self.connect(initial, (0., 0., 0.), 0.)
            if self.passive:
                # The original cargo launch starts with an already attached tray.
                self.mounted = True
                self.contacts, self.locks = [True]*4, [True]*4
                self.enter('ready')

    @property
    def passive(self):
        return bool(self.module and self.capability == 'carry')

    @property
    def capability(self):
        return self.module['capabilities'][0] if self.module else ''

    @property
    def bus(self):
        return self.phase in LINK and not self.passive and all(self.contacts) and all(self.locks)

    @property
    def powered(self):
        return self.bus and self.phase in ACTIVE and self.last_rx is not None

    @property
    def moving_job(self):
        return self.phase == 'running' and self.capability in MOBILE_TASKS

    @property
    def blocked(self):
        return self.phase in TRANSITIONS or self.phase == 'fault' or (
            self.phase == 'running' and not self.moving_job)

    @property
    def task(self):
        return self.capability if self.phase == 'running' and self.confirmed else ''

    @property
    def draw(self):
        return self.watts if self.powered else 0.

    @property
    def action(self):
        if self.phase == 'identifying':
            return 'identify'
        return self.capability if self.phase == 'running' else 'idle'

    def enter(self, phase):
        old = self.action
        self.phase, self.elapsed = phase, 0.
        if self.action != old:
            self.job += 1
            self.confirmed = False
            self.pending.clear()
            self.watts = self.module['standby_w'] if self.powered else 0.
        if not self.bus:
            self.watts = 0.

    def new_session(self):
        self.session = uuid4().hex
        self.pending = {}
        self.last_rx = None
        self.received = -1
        self.confirmed = False
        self.watts = 0.
        self.reading = {}

    def connect(self, key, pose, lift):
        if not self.supported:
            raise ValueError('unsupported')
        if self.phase != 'empty':
            raise ValueError('occupied')
        if not aligned(pose, self.p.mounts):
            raise ValueError('align')
        if key not in self.modules:
            raise ValueError('unknown_module')
        self.module, self.result = self.modules[key], ''
        self.bay_yaw = 0. if cos(pose[2]) >= 0 else pi
        self.new_session()
        self.mount_id = self.session
        self.enter('lowering' if lift > LOW+1e-6 else 'seating')

    def leave(self, pose):
        if self.phase != 'ready':
            raise ValueError('not_ready')
        if not aligned(pose, self.p.mounts):
            raise ValueError('align')
        self.bay_yaw = 0. if cos(pose[2]) >= 0 else pi
        self.enter('returning')

    def start(self):
        if self.phase != 'ready' or not self.powered or not self.confirmed:
            raise ValueError('not_ready')
        self.result, self.reading = '', {}
        self.enter('running')

    def stop(self):
        if self.phase == 'running':
            self.enter('ready')
            self.result = 'cancelled'
        elif self.phase in TRANSITIONS:
            self.fail('interrupted')

    def fail(self, reason):
        if self.phase in ('empty', 'unsupported', 'fault'):
            return
        self.reason = self.phase
        self.fault = reason
        self.result = 'interrupted'
        self.enter('fault')
        self.new_session()

    def recover(self):
        self.sim_fault = ''
        if self.phase != 'fault':
            return
        self.fault = ''
        self.new_session()
        if self.mounted:
            # Acknowledging a virtual fault simulates inspection and reseating.
            # Never resume a job or retry a movement automatically.
            self.contacts, self.locks = [True]*4, [True]*4
            self.enter('ready' if self.passive else 'identifying')
            self.reason = 'recheck'
        else:
            self.enter('isolating')

    def inject(self, key):
        if not self.module:
            raise ValueError('no_module')
        if key in ('heartbeat', 'identity', 'overload') and self.passive:
            raise ValueError('passive')
        self.sim_fault = key
        if key.startswith(('contact_', 'lock_')):
            index = FEET.index(key.split('_')[1])
            flags = self.contacts if key.startswith('contact_') else self.locks
            flags[index] = False
            if self.mounted:
                self.fail(key)
        elif key == 'identity' and self.bus:
            self.fail('identity')
        elif key == 'overload' and self.powered:
            self.fail('port_overload')

    def request(self, now, energy, range_m):
        if not self.bus:
            return
        self.seq += 1
        self.pending = {k: t for k, t in self.pending.items() if now-t <= HEARTBEAT}
        self.pending[self.seq] = now
        return dict(id=self.module['id'], revision=self.module['revision'],
                    protocol=self.module['data_protocol'], session=self.session,
                    seq=self.seq, job=self.job, action=self.action, range_m=range_m,
                    aux_wh=energy.aux_wh, peer_wh=energy.peer_wh, payload_kg=energy.payload,
                    mount_id=self.mount_id)

    def receive(self, reply, now):
        if not self.bus or self.sim_fault == 'heartbeat' or not isinstance(reply, dict):
            return
        if (reply.get('session') != self.session or type(reply.get('job')) is not int
                or reply.get('job') != self.job):
            return
        seq = reply.get('seq')
        if (type(seq) is not int or seq <= self.received or seq not in self.pending
                or not 0 <= now-self.pending[seq] <= HEARTBEAT):
            return
        if self.last_rx is not None and now-self.last_rx > HEARTBEAT:
            return self.fail('heartbeat')
        if (reply.get('id') != self.module['id'] or type(reply.get('revision')) is not int
                or reply.get('revision') != self.module['revision']
                or reply.get('capability') != self.capability
                or reply.get('protocol') != self.module['data_protocol']
                or reply.get('action') != self.action or self.sim_fault == 'identity'):
            return self.fail('identity')
        limit = (0 if self.action == 'identify' else self.module['standby_w']
                 if self.action == 'idle' else self.module['power_w'])
        if not number(reply.get('draw_w'), 0, limit) or self.sim_fault == 'overload':
            return self.fail('port_overload')
        data = reply.get('reading')
        if (not isinstance(data, dict) or len(data) > 12 or type(reply.get('done')) is not bool
                or not all(isinstance(k, str) and len(k) <= 32 and
                           (type(v) is bool or number(v, -1e9, 1e9)) for k, v in data.items())):
            return self.fail('invalid_feedback')
        if self.action == 'cool' and not number(data.get('cold_c'), -80, 120):
            return self.fail('invalid_feedback')
        self.received, self.last_rx, self.confirmed = seq, now, True
        self.watts = reply['draw_w']
        if data or self.phase == 'running':
            self.reading = data
        if self.phase == 'running' and reply['done']:
            self.result = 'done'
            self.enter('ready')

    def step(self, dt, now, lift, target, budget):
        """Return the sole lift reference for this tick. Transfers exclude motion."""
        self.elapsed += dt
        phase = self.phase
        if self.bus:
            if ((self.last_rx is None and self.elapsed > 2.5) or
                    (self.last_rx is not None and now-self.last_rx > HEARTBEAT)):
                self.fail('heartbeat')
                return lift
        if phase in ('empty', 'unsupported', 'ready', 'running'):
            return target if not self.blocked else lift
        if phase == 'lowering':
            if lift <= LOW+1e-6:
                self.enter('seating')
            return LOW
        if phase == 'seating':
            if abs(lift-SEAT) < 1e-6:
                self.contacts = [self.sim_fault != 'contact_'+f for f in FEET]
                if all(self.contacts):
                    self.enter('locking')
                else:
                    self.fail(self.sim_fault)
            return SEAT
        if phase == 'locking':
            self.locks = [self.elapsed >= (i+1)*.12 and self.sim_fault != 'lock_'+f
                          for i, f in enumerate(FEET)]
            if not all(self.contacts):
                self.fail(self.sim_fault or 'contact')
            elif self.elapsed >= .55:
                if not all(self.locks):
                    self.fail(self.sim_fault or 'lock')
                elif self.passive:
                    self.mounted = True
                    self.enter('lifting')
                elif self.module['power_w'] > budget:
                    self.fail('port_overload')
                else:
                    self.enter('identifying')
            return SEAT
        if phase == 'identifying':
            if not all(self.contacts+self.locks):
                self.fail(self.sim_fault or 'contact')
            elif self.confirmed:
                recheck = self.mounted
                self.mounted = True
                self.enter('ready' if recheck else 'lifting')
            return lift
        if phase == 'lifting':
            if abs(lift-TRAVEL) < 1e-6:
                self.enter('ready')
            return TRAVEL
        if phase == 'returning':
            if abs(lift-SEAT) < 1e-6:
                self.enter('isolating')
            return SEAT
        if phase == 'isolating' and self.elapsed >= .3:
            self.mounted = False
            self.enter('unlocking')
        if phase == 'unlocking' and self.elapsed >= .35:
            self.locks = [False]*4
            self.enter('separating')
        if phase == 'separating':
            if lift < SEAT-.001:
                self.contacts = [False]*4
            if abs(lift-LOW) < 1e-6:
                self.module = None
                self.result = ''
                self.sim_fault = ''
                self.new_session()
                self.enter('empty')
            return LOW
        return lift

    def state(self, pose, lift, now):
        tray = None
        if self.module and self.phase != 'lowering':
            tray = ([*pose, self.p.seat_z+lift+.172] if self.mounted
                    else [0., 0., self.bay_yaw, .740])
        return dict(phase=self.phase, id=self.module['id'] if self.module else None,
                    mounted=self.mounted, tray=tray, contacts=self.contacts.copy(),
                    locks=self.locks.copy(), data=self.bus and self.last_rx is not None,
                    powered=self.powered, draw_w=self.draw, capability=self.capability,
                    task=self.task, reading=self.reading, result=self.result,
                    feedback_age_s=now-self.last_rx if self.last_rx is not None and self.bus else None,
                    startable=self.phase == 'ready' and self.powered and self.confirmed,
                    aligned=self.supported and aligned(pose, self.p.mounts), blocked=self.blocked,
                    fault=self.fault, injected=self.sim_fault, feedback_seq=self.received)
