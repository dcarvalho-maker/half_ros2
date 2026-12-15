"""One simulation clock joins accepted wheel work, the bay and the power budget."""
from math import hypot
from half_control.kinematics import STOP
from .cycle import ColdRun
from .energy import Bank, Energy, FAMILIES, MAX_PACKS, number
from .upper import Dock, FEET
from .systems import LINKS
from .world import advance
from .companion import Companion
from .posture import Posture, order

FAULTS = ('heartbeat', 'identity', 'overload', 'reserve', 'temperature') + tuple(
    kind+'_'+foot for kind in ('contact', 'lock') for foot in FEET) + tuple('link_'+k for k in LINKS)


def valid_command(cmd):
    """Allow only the documented lab commands. Never accept device paths or code."""
    if not isinstance(cmd, dict):
        return False
    op = cmd.get('op')
    if op in ('start', 'stop', 'undock', 'recover'):
        return len(cmd) == 1
    if op == 'dock':
        return len(cmd) == 2 and isinstance(cmd.get('id'), str) and 1 <= len(cmd['id']) <= 32
    if op == 'cycle':
        return len(cmd) == 2 and cmd.get('end') in ('a', 'b')
    if op == 'fault':
        return len(cmd) == 2 and cmd.get('kind') in FAULTS
    if op == 'conditions':
        return (len(cmd) == 3 and number(cmd.get('payload_kg'), 0, 1000)
                and number(cmd.get('grade_pct'), 0, 30))
    if op in ('bank', 'swap'):
        return (type(cmd.get('wh')) is int and cmd['wh'] in FAMILIES
                and number(cmd.get('soc'), 0, 1)
                and (len(cmd) == 3 if op == 'swap' else
                     len(cmd) == 4 and type(cmd.get('count')) is int and 1 <= cmd['count'] <= MAX_PACKS))
    return False


class Lab:
    def __init__(self, profile, modules, initial, config, count=0, family=1000, monitor=None):
        self.monitor, self.now = monitor, 0.
        self.cycle = ColdRun()
        self.link = 'waiting' if monitor else ''
        self.energy = Energy(profile, config, count, family)
        self.dock = Dock(profile, modules, initial)
        self.moving = False
        self.last = dict(seq=0, op='', error='')
        self.rejected = None
        self.events = []
        self._change = None
        self.elapsed_s = 0.
        self._lead = 'B'
        self.friend = Companion()
        self.body = Posture()
        self.cue = {}

    def record(self, out, dt):
        """Record state transitions at physics rate, including staggered locks."""
        d, e = self.dock, self.energy
        self.elapsed_s += dt
        if abs(out.twist[0]) > .001:
            self._lead = 'B' if out.twist[0] > 0. else 'A'
        change = (d.phase, tuple(d.contacts), tuple(d.locks), d.bus and d.last_rx is not None,
                  d.powered, d.task, self.fault, self.cycle.phase, out.status, self._lead)
        if self._change == change:
            return
        self._change = change
        self.events.append(dict(t_s=round(self.elapsed_s, 3), end=self._lead,
                                module=d.module['id'] if d.module else None,
                                phase=d.phase, contacts=list(d.contacts), locks=list(d.locks),
                                data=bool(change[3]), powered=d.powered, draw_w=d.draw,
                                reading=dict(d.reading), upper_wh=round(e.upper_wh, 6),
                                status=out.status, fault=self.fault, cycle=self.cycle.phase))
        del self.events[:-48]

    @property
    def fault(self):
        return self.link or self.energy.reason or self.dock.fault

    @property
    def blocked(self):
        return bool(self.fault or self.dock.blocked or self.body.held)

    def say(self, text, authority, now):
        """The simulator can stop but cannot start driving from a phrase."""
        intent = order(text)
        if intent == 'down':
            self.cycle.cancel(self.dock, 'interrupted')
            self.dock.stop()
            authority.clear()
            self.body.stop()
            self.friend.until = 0.
        elif intent == 'up':
            if self.body.held:
                authority.clear()
                self.body.stand()
        elif not self.body.held and isinstance(text, str) and len(text)<=80:
            self.friend.hear(text, now=now)
        return intent

    def command(self, cmd, pose, lift, halted=False, now=None):
        if now is not None:
            self.now = now
        error = ''
        op = ''
        try:
            if not valid_command(cmd):
                raise ValueError('invalid')
            op = cmd['op']
            self.perform(op, cmd, pose, lift, halted)
        except (ValueError, OverflowError) as exc:
            error = str(exc) if isinstance(exc, ValueError) else 'invalid'
        self.last = dict(seq=self.last['seq']+1, op=op, error=error)
        return self.last

    def perform(self, op, cmd, pose, lift, halted):
        d, e = self.dock, self.energy
        if op == 'stop':
            self.cycle.cancel(d, 'interrupted')
            d.stop()
            self.friend.until = 0.
            return
        if halted:
            raise ValueError('halted')
        if self.body.held and op not in ('fault','recover'):
            raise ValueError('stand_first')
        if self.link == 'waiting':
            raise ValueError('waiting')
        if op == 'fault':
            key = cmd['kind']
            if self.fault:
                raise ValueError('recover_first')
            if key.startswith('link_'):
                if not self.monitor:
                    raise ValueError('unsupported')
                self.monitor.muted = key[5:]
            elif key == 'reserve':
                e.added_wh += e.bank.capacity*e.c.reserve_soc-e.bank.wh
                e.bank.wh = e.bank.capacity*e.c.reserve_soc
                e.reason = key
                d.fail(key)
            elif key == 'temperature':
                e.temps[0] = e.c.trial_stop_c
                e.reason = key
                d.fail(key)
            else:
                d.inject(key)
            return
        if self.cycle.active:
            raise ValueError('busy')
        if self.moving:
            raise ValueError('stop_first')
        if op == 'recover':
            if self.monitor:
                self.monitor.recover(self.now)
                self.link = ''
            if e.bank.soc <= e.c.reserve_soc + 1e-10:
                raise ValueError('reserve')
            if max(e.temps) >= e.c.trial_stop_c:
                raise ValueError('temperature')
            e.reason = ''
            self.rejected = None
            d.recover()
            return
        if op == 'swap':
            if d.blocked and d.phase != 'fault':
                raise ValueError('busy')
            e.added_wh += e.bank.swap(cmd['wh'], cmd['soc'])
            return
        if op == 'bank':
            if d.phase not in ('empty', 'unsupported', 'fault'):
                raise ValueError('undock_first')
            bank = Bank(cmd['count'], cmd['wh'], cmd['soc'])
            e.added_wh += bank.wh-e.bank.wh
            e.bank = bank
            return
        if op == 'conditions':
            if d.phase not in ('empty', 'unsupported', 'ready', 'fault'):
                raise ValueError('busy')
            e.payload, e.grade = cmd['payload_kg'], cmd['grade_pct']
            return
        if self.fault:
            raise ValueError('recover_first')
        if op == 'dock':
            d.connect(cmd['id'], pose, lift)
        elif op == 'cycle':
            self.cycle.begin(d, e, pose, lift, cmd['end'], self.now)
        elif op == 'undock':
            d.leave(pose)
        elif op == 'start':
            if d.capability == 'extend' and e.aux_wh < 1e-8:
                raise ValueError('aux_empty')
            if d.capability == 'share' and e.peer_wh >= 1000.-1e-8:
                raise ValueError('peer_full')
            d.start()

    def tick(self, now, dt, drive, authority, height, pose):
        d, e = self.dock, self.energy
        before = drive.lift
        self.now = now
        if self.monitor:
            self.link = self.monitor.update(now)
        if self.cycle.active:
            self.cycle.control(now, d, e, authority, pose, self.fault)
        if self.link:
            if self.link != 'waiting':
                d.fail(self.link)
            height = before
        elif authority.halted:
            if d.bus or d.blocked:
                d.fail('interrupted')
            height = before
        else:
            height = d.step(dt, now, before, before if self.body.held else height, e.c.port_budget_w)
        if self.blocked:
            authority.clear()
        if self.fault:
            height = before
        # Speculate once, then either accept the complete step or roll it back.
        old = drive.angles.copy(), drive.roll.copy(), before
        out = drive.step(authority.sample(now), height, dt, authority.halted)
        candidate = advance(pose, out.twist, dt, drive.p.envelope)
        mass = (d.module.get('mass_kg') or 0.) if d.mounted else 0.
        work = e.estimate(out.rates, mass, d.draw, d.task)
        reason = e.check(work, dt)
        if reason and not e.reason:
            e.reason = reason
            self.rejected = max(m['shaft_w'] for m in work['motors'])
            d.fail(reason)
        if candidate is None or self.fault:
            drive.angles, drive.roll, drive.lift = old
            authority.clear()
            self.cycle.cancel(d, self.fault or 'blocked')
            height = before
            out = drive.step(STOP, height, dt, authority.halted)
            out.status = 'waiting' if self.link == 'waiting' else 'fault' if self.fault else 'blocked'
            work = e.estimate(out.rates, mass, d.draw, d.task)
        else:
            pose = candidate
            if d.blocked:
                out.status = 'transfer' if d.phase != 'running' else 'working'
        if authority.halted:
            out.status = 'halted'
        self.moving = any(abs(v) > 1e-7 for v in out.rates)
        e.integrate(work, dt, hypot(*out.twist[:2]))
        stance = ('stand' if self.body.rising else 'crouch') if self.body.held else ''
        self.cue = self.friend.state(out.status, out.twist, now=now, stance=stance)
        self.cue['body'] = self.body.step(self, authority, drive, height, out, self.cue, dt)
        self.record(out, dt)
        return out, height, pose
