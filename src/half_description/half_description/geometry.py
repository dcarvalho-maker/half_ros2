"""Parametric chassis. The coordinate system stays fixed when travel reverses."""
from dataclasses import dataclass, replace
from math import asin, atan2, cos, hypot, isfinite, radians, sin
from typing import NamedTuple

STEER_RATE = radians(110)
LIFT_RATE = 0.05


class Wheel(NamedTuple):
    name: str
    x: float
    y: float
    offset: float = 0.0    # local Y, after steering
    trail: float = 0.0     # local X, after steering
    steer: bool = True


@dataclass(frozen=True)
class Arm:
    """Hinge to compensated carrier at neutral, in the hinge parent's frame."""
    origin: tuple
    delta: tuple

    @property
    def reach(self):
        return hypot(*self.delta[:2])

    @property
    def length(self):
        return hypot(self.reach, self.delta[2])

    @property
    def axis(self):
        x, y, _ = self.delta
        return (-y/self.reach, x/self.reach, 0.)

    def angle(self, lift):
        dz = self.delta[2]
        return atan2(dz, self.reach) - asin((dz-lift)/self.length)

    def lift_at(self, angle):
        return self.delta[2]*(1-cos(angle)) + self.reach*sin(angle)

    def projection(self, lift):
        a = self.angle(lift)
        return self.reach*cos(a) + self.delta[2]*sin(a)


@dataclass(frozen=True)
class Profile:
    key: str
    title: str
    family: str
    span: float          # 4 wheels: steering axis spacing. 3: straight axle spacing
    track: float         # 4: pivot track. 3: paired wheel centre spacing
    offset: float        # lateral offset on 4, longitudinal trail on 3
    radius: float
    width: float
    limit_deg: float
    lift: tuple
    mounts: tuple
    seat_z: float
    deck: tuple          # simplified length, width, thickness of sandwich skin
    upper: str = 'none'
    packs: int = 0
    axle_x: float = 0.0  # paired wheel x for a tricycle

    pivots: tuple = ()  # suspension anchors, independent of the UpperHALF sockets

    def __post_init__(self):
        if self.family not in ('steer4', 'swing4', 'trike'):
            raise ValueError('Unknown steering family')
        if not all(isfinite(x) and x > 0 for x in
                   (self.span, self.track, self.radius, self.width, self.seat_z, *self.deck)):
            raise ValueError('Lengths must be positive')
        if not (0 <= self.offset < self.span and 0 < self.limit_deg < 120
                and self.lift[0] <= 0 <= self.lift[1]):
            raise ValueError('Check offset, steering and lift')
        if self.family == 'trike' and not -self.span < self.axle_x < 0:
            raise ValueError('Locate paired wheel axle at end A')

    @property
    def wheels(self):
        if self.family == 'trike':
            return (Wheel('ag', self.axle_x, self.track/2, steer=False),
                    Wheel('ad', self.axle_x, -self.track/2, steer=False),
                    Wheel('b', self.axle_x+self.span-self.offset, 0, trail=self.offset))
        return tuple(Wheel(e+s, dx*self.span/2, dy*self.track/2, dy*self.offset)
                     for e, dx in [('a', -1), ('b', 1)] for s, dy in [('g', 1), ('d', -1)])

    def arm(self, i):
        c = self.wheels[i]
        if self.family == 'steer4':
            x, y = self.pivots[i]
            return Arm((x, y, self.radius+.01558), (c.x-x, c.y-y, .00312))
        if self.family == 'trike' and self.lift != (0, 0):
            if c.steer:  # behind the swivel, in the rotating frame
                return Arm((.124, 0., .012), (c.trail-.124, 0., -.012))
            x, y = self.pivots[i]
            pin = y + (.124 if c.y > 0 else -.124)
            return Arm((x, pin, self.radius+.012), (c.x-x, c.y-pin, -.012))
        return None

    def wheels_at(self, lift):
        """Use the projected reach, including any change in track or trail."""
        if lift == 0:
            return self.wheels
        wheels = []
        for i, c in enumerate(self.wheels):
            arm = self.arm(i)
            if arm:
                shift = arm.projection(lift)-arm.reach
                if c.trail:
                    c = c._replace(trail=c.trail+shift)
                else:
                    c = c._replace(x=c.x+shift*arm.axis[1], y=c.y-shift*arm.axis[0])
            wheels.append(c)
        return tuple(wheels)

    def passive(self, lift):
        values = {}
        for i, c in enumerate(self.wheels):
            arm = self.arm(i)
            if arm:
                a = arm.angle(lift)
                values[c.name+'_suspension'] = a
                values[c.name+'_level'] = -a
        return values

    @property
    def limit(self):
        return radians(self.limit_deg)

    def bounds(self, wheel):
        if self.family == 'swing4':
            return (-self.limit, 0) if wheel.x*wheel.y > 0 else (0, self.limit)
        return (-self.limit, self.limit)

    @property
    def joints(self):
        lift = ['deck_lift'] if self.lift != (0, 0) else []
        return (lift + [w.name+'_steer' for w in self.wheels if w.steer]
                + [w.name+'_roll' for w in self.wheels])

    @property
    def envelope(self):
        return max(hypot(w.x, w.y) + hypot(w.trail, w.offset) +
                   hypot(self.radius, self.width/2) for w in self.wheels)


def with_arm_length(p, length):
    """What-if only. Scale the link at fixed anchor, neutral pin heights and angular limits."""
    if p.family != 'steer4' or not isfinite(length) or length <= 0:
        raise ValueError('Specify a positive pivot distance on a steer4 geometry')
    old = p.arm(0)
    # Keep both neutral pin heights unchanged and move the carrier in plan.
    if length <= abs(old.delta[2]):
        raise ValueError('Link cannot span the pin heights')
    factor = (length**2-old.delta[2]**2)**.5/old.reach
    dx, dy, dz = old.delta
    arm = Arm(old.origin, (factor*dx, factor*dy, dz))
    x, y, _ = arm.origin
    return replace(p, span=2*abs(x+factor*dx), track=2*abs(y+factor*dy),
                   lift=tuple(arm.lift_at(old.angle(h)) for h in p.lift))


def four_mounts(x, y):
    return tuple((sx*x, sy*y) for sx in (-1, 1) for sy in (1, -1))


V20 = Profile('v20', 'Mule', 'steer4', 1.8634, 1.146, .174, .37748, .283, 60,
              (-.1, .1), four_mounts(.77, .285), .5341, (2.24, 1.0838, .04), packs=14,
              pivots=four_mounts(.77, .285))
HALL = Profile('v20b2', 'Warehouse', 'swing4', 1.54, .57, .35, .2, .13, 90,
               (0, 0), V20.mounts, .3566, (1.84, .72, .04))
POST = Profile('v30', 'Mail', 'trike', 1.1, .77, .385, .2, .13, 95, (-.03, .04),
               ((-.55, .145), (-.55, -.145), (.165, 0)), .3566,
               (.765, .59, .04), 'mail', 4, -.55, ((-.55, .145), (-.55, -.145)))
COMPACT = Profile('v33', 'Compact mule', 'trike', .90, .67, .335, .2, .13, 92,
                  (-.03, .03), ((-.445, .095), (-.445, -.095), (.120, 0)), .32424,
                  (.61, .49, .0127), 'bag', 2, -.445, ((-.445, .095), (-.445, -.095)))


# Dimensions for payloads and bodies are simplified visual envelopes.
PROFILES = {p.key: p for p in (
    V20, HALL,
    replace(HALL, key='v20b4', title='Warehouse · sensing', upper='sensors'),
    replace(V20, key='v29', title='Cabin', radius=.30, width=.20, seat_z=.4566,
            lift=(-.1848767, .12), limit_deg=30, upper='cabin'),
    POST, replace(POST, key='v31', title='Big bag', upper='big_bag'),
    replace(COMPACT, key='v32', title='Compact · fixed', lift=(0, 0), packs=4,
            mounts=((-.415, 0), (.115, 0)), axle_x=-.45, limit_deg=95, upper='mail',
            pivots=(), seat_z=.3566, deck=(.61, .49, .04)),
    COMPACT, replace(COMPACT, key='v33base', title='Compact · bare', upper='none'),
    replace(V20, key='v34', title='Service cart', upper='tools', limit_deg=35,
            lift=(-.06, .12)),
    Profile('long3', 'Long wheelbase', 'trike', 2.92, 1.084, 0, .35, .15, 32, (0, 0),
            ((-1.1, .27), (-1.1, -.27), (1.1, 0)), .53, (2.14, .76, .03),
            packs=4, axle_x=-1.46),
)}
