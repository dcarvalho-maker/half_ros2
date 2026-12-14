"""Parametric chassis. The coordinate system stays fixed when travel reverses."""
from dataclasses import dataclass, replace
from math import hypot, isfinite, radians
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


def four_mounts(x, y):
    return tuple((sx*x, sy*y) for sx in (-1, 1) for sy in (1, -1))


V20 = Profile('v20', 'Mule', 'steer4', 1.8634, 1.146, .174, .37748, .283, 60,
              (-.1, .1), four_mounts(.77, .285), .5341, (2.24, 1.0838, .04), packs=14)
HALL = Profile('v20b2', 'Warehouse', 'swing4', 1.54, .57, .35, .2, .13, 90,
               (0, 0), V20.mounts, .3566, (1.84, .72, .04))
POST = Profile('v30', 'Mail', 'trike', 1.1, .77, .385, .2, .13, 95, (-.03, .04),
               ((-.55, .145), (-.55, -.145), (.165, 0)), .3566,
               (.765, .59, .04), 'mail', 4, -.55)
COMPACT = Profile('v33', 'Compact mule', 'trike', .90, .67, .335, .2, .13, 92,
                  (-.03, .03), ((-.445, .095), (-.445, -.095), (.120, 0)), .3566,
                  (.61, .49, .0127), 'bag', 2, -.445)


# Dimensions for payloads and bodies are simplified visual envelopes.
PROFILES = {p.key: p for p in (
    V20, HALL,
    replace(HALL, key='v20b4', title='Warehouse · sensing', upper='sensors'),
    replace(V20, key='v29', title='Cabin', radius=.30, width=.20, seat_z=.4566,
            lift=(-.1848767, .12), limit_deg=30, upper='cabin'),
    POST, replace(POST, key='v31', title='Big bag', upper='big_bag'),
    replace(COMPACT, key='v32', title='Compact · fixed', lift=(0, 0), packs=4,
            mounts=((-.415, 0), (.115, 0)), axle_x=-.45, limit_deg=95, upper='mail'),
    COMPACT,
    replace(V20, key='v34', title='Service cart', upper='tools', limit_deg=35,
            lift=(-.06, .12)),
    Profile('long3', 'Long wheelbase', 'trike', 2.92, 1.084, 0, .35, .15, 32, (0, 0),
            ((-1.1, .27), (-1.1, -.27), (1.1, 0)), .53, (2.14, .76, .03),
            packs=4, axle_x=-1.46),
)}
