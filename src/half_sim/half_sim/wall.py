"""Small wall follower for the simulated ±3° fan. No hardware interfaces."""
from itertools import combinations
from math import cos, isfinite, pi, sin
from statistics import median

from .proximity import EXPIRY_S, RangeGuard, approach_speed

# Virtual 1° beam centres, in a frame looking along the direction of travel.
ANGLES = tuple(i*pi/180 for i in range(-3, 4))
BAND = .025
SETTLE = .010
CONFIRM = 3
MIN_POINTS = 5
NEAR_RESIDUAL = .060


def fan(ranges, origin, increment, low, high, end):
    """Extract distinct beams across the -π/π seam. Never fill a blind sector."""
    if (not ranges or end not in ('A', 'B') or
            not all(isfinite(v) for v in (origin, increment, low, high)) or
            not 1e-6 <= increment <= pi/180 + 1e-7 or low < 0 or high <= low):
        return ()
    axis = 0. if end == 'B' else pi
    points, used = [], set()
    for delta in ANGLES:
        offset = (axis + delta - origin + pi) % (2*pi) - pi
        for a in (offset, offset + 2*pi, offset - 2*pi):
            i = round(a/increment)
            if 0 <= i < len(ranges) and i not in used:
                used.add(i)
                value = ranges[i]
                if isfinite(value) and low <= value <= high:
                    points.append((delta + i*increment - a, float(value)))
                break
    return points


def fit(points):
    """Theil–Sen fit of x = intercept + slope*y. Keep nearest residual separate."""
    xy = [(d*cos(a), d*sin(a)) for a, d in points
          if isfinite(a) and isfinite(d) and d > 0]
    if len(xy) < MIN_POINTS or not (min(y for x, y in xy) < 0 < max(y for x, y in xy)):
        return None
    slopes = [(x1-x0)/(y1-y0) for (x0,y0), (x1,y1) in combinations(xy, 2)
              if abs(y1-y0) > 1e-6]
    if not slopes:
        return None
    slope = median(slopes)
    intercepts = [x-slope*y for x,y in xy]
    centre = median(intercepts)
    if not isfinite(centre) or not isfinite(slope):
        return None
    return centre, min(intercepts), slope


class WallGuard(RangeGuard):
    """Stop first. Confirm only on new scans acquired while stationary."""

    def __init__(self, end, target, epoch=0.):
        super().__init__(end, target, epoch)
        self.requested = self.sequence = None
        self.confirmed = self.beams = 0
        self.nearest = self.slope = None

    def observe(self, now, points, transport_s=0., *, at_rest=False, sequence=None):
        stamp = now - transport_s
        if (self.result or not 0 <= transport_s < EXPIRY_S or stamp < self.epoch
                or (self.last is not None and stamp <= self.last)
                or (sequence is not None and self.sequence is not None
                    and sequence <= self.sequence)):
            return
        # A late callback can run before the next timer sample. Keep that
        # interval in the report even when we reject the arriving scan.
        gap = now-(self.epoch if self.last is None else self.last)
        self.max_gap = max(self.max_gap, gap)
        if gap >= EXPIRY_S:
            self.result = 'stale_scan'
            return
        self.sequence = sequence
        self.beams = len(points)
        estimate = fit(points)
        if estimate is None:
            self.result = 'insufficient'
            return
        distance, self.nearest, self.slope = estimate
        self.accept(now, distance, transport_s)
        if self.result:
            return
        # A thin, closer object must not disappear into the median wall.
        if distance < self.target-BAND or self.nearest < distance-NEAR_RESIDUAL:
            self.result = 'too_close'
        elif abs(self.slope) > 1.:
            self.result = 'inconsistent'
        elif self.requested is None:
            if distance <= self.target+SETTLE:
                self.requested = now
        elif stamp > self.requested:
            if not at_rest:
                self.confirmed = 0
            elif abs(distance-self.target) > BAND:
                self.result = 'unconfirmed'
            else:
                self.confirmed += 1
                if self.confirmed >= CONFIRM:
                    self.result = 'arrived'

    def sample(self, now):
        if self.result:
            return 0.
        age = now-(self.epoch if self.last is None else self.last)
        self.max_gap = max(self.max_gap, age)
        if not 0 <= age < EXPIRY_S:
            self.result = 'stale_scan'
        elif self.last is not None and self.requested is None:
            sign = 1 if self.end == 'B' else -1
            self.last_command = sign*approach_speed(self.distance, self.target)
            return self.last_command
        elif self.requested is not None and now-self.requested > 2.:
            self.result = 'unconfirmed'
        self.last_command = 0.
        return 0.

    def state(self, now):
        out = super().state(now)
        if not self.result and self.requested is not None:
            out['result'] = 'confirming'
        out.update(confirmations=self.confirmed, valid_beams=self.beams,
                   near_intercept_m=self.nearest, wall_slope=self.slope,
                   stop_requested_s=None if self.requested is None else self.requested-self.epoch)
        return out
