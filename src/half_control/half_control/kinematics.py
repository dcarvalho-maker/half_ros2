"""Planar, ideal rolling. All quantities are SI. Never sends hardware commands."""
from dataclasses import dataclass
from math import atan2, cos, hypot, isfinite, pi, sin

from half_description.geometry import LIFT_RATE, STEER_RATE

STOP = (0., 0., 0.)
EPS = 1e-9


def clamp(x, lo, hi):
    return min(max(x, lo), hi)


def slew(current, target, step):
    return current + clamp(target-current, -step, step)


def bound(twist):
    u, v, w = twist
    if not all(map(isfinite, twist)):
        return STOP
    factor = max(1., hypot(u, v)/(10/3.6), abs(w)/(pi/4))
    return u/factor, v/factor, w/factor


def angle_for(vx, vy, current, bounds):
    if hypot(vx, vy) < EPS:
        return current
    a = atan2(vy, vx)
    lo, hi = bounds
    valid = [clamp(x, lo, hi) for x in (a, a-pi, a+pi) if lo-EPS <= x <= hi+EPS]
    return min(valid, key=lambda x: abs(current-x), default=None)


def trike_angle(p, curvature, trail):
    # k = sin(delta) / ((span-trail) cos(delta) + trail)
    lo, hi = 0., min(pi/2, p.limit)
    for _ in range(35):
        d = (lo+hi)/2
        if sin(d) < abs(curvature)*((p.span-p.offset)*cos(d) + trail):
            lo = d
        else:
            hi = d
    return (lo+hi)/2 * (1 if curvature > 0 else -1 if curvature < 0 else 0)


@dataclass
class Output:
    twist: tuple
    positions: list
    rates: list
    status: str


class Drive:
    def __init__(self, profile):
        self.p = profile
        self.angles = [0.] * len(profile.wheels)
        self.roll = self.angles.copy()
        self.lift = 0.

    def step(self, requested, target_lift, dt, halted=False):
        if not isfinite(dt) or dt <= 0 or dt > .1:
            raise ValueError('Expected step in (0, 0.1] seconds')
        p = self.p
        u, v, w = bound(requested) if not halted else STOP
        previous = self.angles.copy()
        old_lift = self.lift
        if not halted and isfinite(target_lift):
            self.lift = slew(self.lift, clamp(target_lift, *p.lift), LIFT_RATE*dt)
        wheels = p.wheels_at(self.lift)
        status = 'halted' if halted else 'idle'
        if max(abs(u), abs(v), abs(w)) < EPS:
            u, v, w = STOP
        if abs(u)+abs(v)+abs(w) > EPS:
            status = 'moving'
            if p.family == 'trike':
                if abs(v) > EPS or abs(u) < EPS:
                    u, v, w = STOP
                    status = 'infeasible'
                else:
                    # At the fixed pair lateral velocity is zero. Steering the
                    # trailing arm itself changes yaw, even with no wheel slip.
                    trail = wheels[-1].trail
                    d = trike_angle(p, w/u, trail)
                    arm = p.span - p.offset
                    angle = slew(previous[-1], d, STEER_RATE*dt)
                    rate = (angle-previous[-1])/dt
                    yaw = (u*sin(angle)-trail*rate)/(arm*cos(angle)+trail)
                    scale = max(1., abs(yaw)/(pi/4))
                    u /= scale
                    angle = previous[-1] + rate/scale*dt
                    self.angles[-1] = angle
                    w = (u*sin(angle)-trail*(angle-previous[-1])/dt)/(arm*cos(angle)+trail)
                    v = -p.axle_x*w
                    if abs(w-bound(requested)[2]) > 1e-5:
                        status = 'curvature_limited'
            else:
                aims = [angle_for(u-w*c.y, v+w*c.x, a, p.bounds(c))
                        for c, a in zip(wheels, previous)]
                if None in aims:
                    u, v, w = STOP
                    status = 'infeasible'
                else:
                    self.angles = [slew(a, b, STEER_RATE*dt) for a, b in zip(previous, aims)]
                    if any(abs(a-b) > EPS for a, b in zip(self.angles, aims)):
                        u, v, w = STOP
                        status = 'aligning'
        rates = [(a-b)/dt for a, b in zip(self.angles, previous)]
        rolls = []
        for i, c in enumerate(wheels):
            a = self.angles[i]
            speed = (u-w*c.y)*cos(a) + (v+w*c.x)*sin(a) - c.offset*(w+rates[i])
            rolls.append(speed/p.radius)
            self.roll[i] += rolls[-1]*dt
        pos = [self.lift] if p.lift != (0, 0) else []
        vel = [(self.lift-old_lift)/dt] if pos else []
        for i, c in enumerate(wheels):
            if c.steer:
                pos.append(self.angles[i])
                vel.append(rates[i])
        return Output((u, v, w), pos + self.roll, vel + rolls, status)


class Authority:
    """Explicit mission opt-in. Any manual input, including zero, revokes it."""
    def __init__(self, timeout=.35):
        if not isfinite(timeout) or not .05 <= timeout <= 2:
            raise ValueError('Timeout must be between 0.05 and 2 s')
        self.timeout = timeout
        self.halted = False
        self.mission = False
        self.clear()

    def clear(self):
        self.motion = STOP
        self.last = None
        self.mission = False

    def halt(self, value):
        self.clear()
        self.halted = value

    def enable(self, value):
        self.clear()
        self.mission = value and not self.halted

    def receive(self, twist, now, autonomous=False):
        if self.halted or (autonomous and not self.mission):
            return
        if not autonomous:
            self.mission = False
        self.motion, self.last = bound(twist), now

    def sample(self, now):
        if self.last is not None and not 0 <= now-self.last < self.timeout:
            self.clear()
        return self.motion
