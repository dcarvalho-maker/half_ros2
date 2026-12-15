"""Laser-age gate used for mirrored approaches and off-line playback."""
from math import atan2, cos, isfinite, pi, sin

EXPIRY_S = .35


def reading(ranges, origin, increment, low, high, end):
    """Find the closest beam to the selected axis, allowing a wrapped -pi."""
    if (not ranges or end not in ('A', 'B') or
            not all(isfinite(x) for x in (origin, increment, low, high)) or
            increment <= 0 or increment > pi/2 or low < 0 or high <= low):
        return None
    target = pi if end == 'A' else 0.
    offset = atan2(sin(target-origin), cos(target-origin))
    for angle in (offset, offset+2*pi, offset-2*pi):
        if abs(angle) > (len(ranges)+1)*increment:
            continue
        index = round(angle/increment)
        if 0 <= index < len(ranges):
            d = ranges[index]
            if isfinite(d) and low <= d <= high:
                return float(d)
    return None


def approach_speed(distance, target):
    return min(.7, max(0., .9*(distance-target))) if isfinite(distance) else 0.


class RangeGuard:
    def __init__(self, end, target, epoch=0.):
        if end not in ('A','B') or not 2.1 <= target < 6:
            raise ValueError('Expected A/B and a target in [2.1, 6) m')
        self.end, self.target = end, target
        self.epoch = epoch
        self.last = self.distance = None
        self.result, self.last_command = '', 0.
        self.max_gap = 0.

    def accept(self, now, value, transport_s=0.):
        if self.result or value is None or not isfinite(value) or not 0 <= transport_s < EXPIRY_S:
            return
        stamp = now-transport_s
        if stamp < self.epoch:
            return
        if self.last is not None:
            if stamp <= self.last:
                return
            self.max_gap = max(self.max_gap, now-self.last)
            if now-self.last >= EXPIRY_S:
                self.result = 'stale_scan'
                return
        self.last, self.distance = stamp, value

    def sample(self, now):
        if self.last is None or self.result:
            return 0.
        self.max_gap = max(self.max_gap, now-self.last)
        if not 0 <= now-self.last < EXPIRY_S:
            self.result = 'stale_scan'
        elif self.distance < self.target-.025:
            self.result = 'too_close'
        elif self.distance <= self.target+.025:
            self.result = 'arrived'
        else:
            self.last_command = (1 if self.end == 'B' else -1)*approach_speed(self.distance, self.target)
            return self.last_command
        return 0.

    def state(self, now):
        return dict(end=self.end, target_m=self.target, distance_m=self.distance,
                    source='mission', t_s=max(0., now-self.epoch),
                    last_valid_s=None if self.last is None else self.last-self.epoch,
                    command_m_s=0. if self.result else self.last_command,
                    age_s=None if self.last is None else max(0., now-self.last),
                    result=self.result or ('approach' if self.last is not None else 'waiting'),
                    max_gap_s=self.max_gap, last_command_m_s=self.last_command)


def approach_trial(c):
    """Test latching loss of laser, a close object or a frozen simulation."""
    guard = RangeGuard(c['end'], c['target_m'])
    samples, events = [], []
    direction = 1 if c['end']=='B' else -1
    x = 0.
    fault = c['fault']
    for tick in range(1001):
        t = tick*.02
        inject = 1 <= t < 1.8
        if tick % 5 == 0 and not (inject and fault in ('laser','frozen')):
            dist = c['target_m']-.12 if inject and fault=='obstacle' else 6.-direction*x
            guard.accept(t, dist)
        if inject and fault=='frozen' and t >= 1.24:
            guard.result = 'frozen'
        speed = guard.sample(t)
        if tick % 5 == 0 or guard.result:
            samples.append([t, x, speed, guard.distance, t-guard.last, guard.result or 'approach'])
        if guard.result:
            events.append(dict(t_s=t, action=guard.result))
            break
        x += speed*.02
    # A recovered signal alone never restarts this mission.
    guard.accept(t+1., 4.)
    result = guard.state(t)
    result.update(resumed=guard.sample(t+1.) != 0., final_x_m=x)
    return dict(result=result, assumptions=dict(expiry_s=EXPIRY_S, scan_hz=10., step_s=.02),
                columns=['t_s','x_m','body_m_s','range_m','age_s','phase'],
                samples=samples, events=events)
