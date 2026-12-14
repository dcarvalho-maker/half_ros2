"""One opt-in simulation example. The device never chooses a direction or speed."""
from math import cos, sin
from .upper import aligned


class ColdRun:
    """Pick up at the origin, cool, travel one metre, return and put down."""
    def __init__(self):
        self.phase = 'idle'
        self.end = self.reason = ''
        self.started = self.since = self.elapsed = 0.
        self.distance = self.spent = self.upper_wh = 0.

    @property
    def active(self):
        return self.phase not in ('idle', 'done', 'cancelled')

    def enter(self, phase, now):
        self.phase, self.since = phase, now

    def begin(self, dock, energy, pose, lift, end, now):
        if energy.bank.soc <= energy.c.low_soc:
            raise ValueError('low_charge')
        dock.connect('cold', pose, lift)
        self.origin = pose
        self.sign = 1 if end == 'b' else -1
        self.started = now
        self.start_distance = energy.distance_m
        self.start_wh = energy.spent_wh
        self.start_upper = energy.upper_wh
        self.end, self.reason = end, ''
        self.measure(energy, now)
        self.enter('pickup', now)

    def measure(self, energy, now):
        self.elapsed = now-self.started
        self.distance = energy.distance_m-self.start_distance
        self.spent = energy.spent_wh-self.start_wh
        self.upper_wh = energy.upper_wh-self.start_upper

    def cancel(self, dock, reason):
        if self.active:
            self.phase, self.reason = 'cancelled', reason
            dock.stop()

    def control(self, now, dock, energy, authority, pose, fault):
        """Called only while active. Any failed expectation cancels the entire run."""
        self.measure(energy, now)
        elapsed = now-self.since
        if fault or authority.halted or elapsed > 20 or energy.bank.soc <= energy.c.low_soc:
            why = fault or ('halted' if authority.halted else 'timeout' if elapsed > 20 else 'low_charge')
            self.cancel(dock, why)
            authority.clear()
            return
        if self.phase == 'pickup':
            if dock.phase == 'ready' and dock.confirmed:
                dock.start()
                self.enter('cooling', now)
        elif self.phase == 'cooling':
            if dock.task == 'cool' and dock.reading.get('cold_c', 99.) <= 6.:
                self.enter('outbound', now)
                authority.enable(True)
        elif self.phase == 'dropoff':
            if dock.phase == 'empty':
                self.enter('done', now)
        else:
            authority.sample(now)
            if (not authority.mission or dock.task != 'cool'
                    or dock.reading.get('cold_c', 99.) > 6.):
                self.cancel(dock, 'interrupted')
                authority.clear()
                return
            x, y, yaw = self.origin
            progress = self.sign*((pose[0]-x)*cos(yaw)+(pose[1]-y)*sin(yaw))
            velocity = 0.
            if self.phase == 'outbound':
                if progress >= .997:
                    self.enter('pause', now)
                else:
                    velocity = min(.45, 3*(1.-progress))
            elif self.phase == 'pause':
                if elapsed >= 1.:
                    self.enter('inbound', now)
            elif self.phase == 'inbound':
                if progress <= .003:
                    authority.clear()
                    if not aligned(pose, dock.p.mounts):
                        self.cancel(dock, 'align')
                        return
                    dock.stop()
                    dock.leave(pose)
                    self.enter('dropoff', now)
                    return
                velocity = -min(.45, 3*progress)
            authority.receive((self.sign*velocity, 0., 0.), now, autonomous=True)

    def state(self):
        return dict(active=self.active, phase=self.phase, end=self.end, reason=self.reason,
                    duration_s=self.elapsed, distance_m=self.distance,
                    spent_wh=self.spent, upper_wh=self.upper_wh)
