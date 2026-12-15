"""Body language for the unloaded virtual model.

The result is a separate, named joint pose for visualisation. No actuator
publisher, vehicle displacement, drive reference or hardware permission.
"""
from math import cos, radians, sin
from unicodedata import normalize

from half_description.geometry import LIFT_RATE, STEER_RATE

NEUTRAL = (0., 0., 0.)

# Three channels per knot. Positive dip lowers the deck, spread opens the
# wheels and glance follows the leading end. Knots are fractions of a score.
PHRASES = {
    'bow':    ((0,0,0,0), (.38,1,.65,0), (.55,.96,.78,0), (.84,-.12,.16,0), (1,0,0,0)),
    'listen': ((0,0,0,0), (.32,-.55,.14,.52), (.70,-.35,.20,-.61), (1,0,0,0)),
    'wait':   ((0,0,0,0), (.4,.90,.48,.12), (.72,.84,.38,.53), (1,0,0,0)),
    'play':   ((0,0,0,0), (.20,.58,.32,0), (.50,-.85,.99,.1), (.77,-.32,.42,-.22), (1,0,0,0)),
    'rest':   ((0,0,0,0), (.42,1,.63,0), (.64,1,.60,0), (1,0,0,0)),
    'proud':  ((0,0,0,0), (.34,-1,.87,.10), (.62,-.69,.55,0), (.84,-.17,.09,0), (1,0,0,0)),
}
DEFAULTS = {'hello':'bow', 'listening':'listen', 'confirm':'listen', 'pack.wait':'wait',
            'pack.reunited':'play', 'pack.rest':'rest', 'done':'proud'}
STYLES = tuple(PHRASES) + ('still',)
STOP_WORDS = ('stop', 'arrêt', 'arrete', 'arrête', 'halte', 'ferma', 'alto', 'stopp', '止まれ')
UP_WORDS = ('debout', 'relève-toi', 'stand up', 'stand', 'alzati', 'levántate', 'aufstehen', '立って')


def order(text):
    """Match complete, intentional phrases only, without inference."""
    if not isinstance(text, str) or len(text) > 80:
        return ''
    key = normalize('NFKC', text).strip().casefold().rstrip('!.。 ').strip()
    if key in STOP_WORDS:
        return 'down'
    return 'up' if key in UP_WORDS else ''


def clamp(x, low, high):
    return min(high, max(low, x))


def smooth(x):
    x = clamp(x, 0., 1.)
    return x*x*(3-2*x)


def fold(x):
    """Smooth acceleration and deceleration, peak derivative 4/3."""
    t = clamp(x, 0., 1.)
    if t < .25:
        return (8/3)*t*t
    if t > .75:
        return 1-(8/3)*(1-t)**2
    return (t-.125)*4/3


def phrase(style, progress, duration):
    """Size the pattern for its actual tempo, preserving joint rate limits."""
    knots = PHRASES[style]
    span = 0.
    swing = 0.
    t = clamp(progress, 0., 1.)
    value = (0.,0.,0.)
    for a,b in zip(knots,knots[1:]):
        dt = b[0]-a[0]
        if a[0] <= t <= b[0]:
            k = smooth((t-a[0])/dt)
            value = tuple(x+(y-x)*k for x,y in zip(a[1:],b[1:]))
        # Smoothstep has a maximum slope of 1.5.
        span = max(span, 1.5*abs(b[1]-a[1])/dt)
        swing = max(swing, 1.5*(abs(b[2]-a[2])+abs(b[3]-a[3]))/dt)
    height = min(.052, LIFT_RATE*duration/max(1.,span))
    opening = min(1., STEER_RATE*duration/max(1.,swing)/radians(27))
    return height*value[0],opening*value[1],opening*value[2]


def pose(p, initial, dip_m, spread, glance, lead='B'):
    """One common lift, real hinges and offsets. Keep each wheel on its axle."""
    joints = dict(initial)
    old = initial.get('deck_lift', 0.)
    lift = clamp(old-dip_m, *p.lift)
    if p.lift != (0,0):
        joints.update(deck_lift=lift, **p.passive(lift))
    for before, wheel in zip(p.wheels_at(old), p.wheels_at(lift)):
        name = wheel.name
        key = name+'_steer'
        base = initial.get(key, 0.)
        angle = base
        if wheel.steer and p.family != 'trike':
            end = 1 if name[0].upper() == lead else -1
            side = 1 if wheel.x*wheel.y > 0 else -1
            if p.family == 'swing4':
                # Four swing arms, each with a one-sided range and no deck lift.
                want = -side*radians(27)*clamp(spread+.6*end*glance, 0., 1.)
            else:
                want = radians(6.5)*clamp(side*spread+end*glance, -1., 1.)
            angle = clamp(base+want, *p.bounds(wheel))
            joints[key] = angle
        # Compensate rolling about the offset. The small extra term projects
        # suspension travel onto the wheel direction. Lateral scrub is unmodelled.
        shift = ((wheel.x-before.x)*cos((base+angle)*.5)
                 +(wheel.y-before.y)*sin((base+angle)*.5)
                 +wheel.trail-before.trail)
        roll = name+'_roll'
        joints[roll] = initial.get(roll, 0.)+(shift-wheel.offset*(angle-base))/p.radius
    return joints


def reason(lab, authority, drive, height, out):
    """Positive evidence of rest and an empty, level base before any display."""
    d,e,p = lab.dock, lab.energy, drive.p
    if authority.halted or lab.fault or out.status in ('fault','waiting','blocked','halted','infeasible'):
        return 'alert'
    if e.bank.soc <= e.c.low_soc:
        return 'low'
    if lab.cycle.active or authority.mission or d.blocked:
        return 'busy'
    if (d.module or d.mounted or any(d.contacts) or any(d.locks) or e.payload != 0
            or p.upper not in ('none','sensors')):
        return 'loaded'
    if e.grade != 0:
        return 'slope'
    if p.lift == (0,0) and p.family != 'swing4':
        return 'fixed'
    if (lab.moving or authority.last is not None or out.status != 'idle'
            or abs(clamp(height,*p.lift)-drive.lift)>1.e-6):
        return 'motion'
    return ''


class Posture:
    def __init__(self):
        self.held = self.rising = False
        self.progress = self.still = 0.
        self.suppressed = False
        self.seq = None
        self.time = 0.
        self.offset = self.start = NEUTRAL
        self.start_depth = 0.

    def transition(self):
        # Interrupt from the displayed pose, including when a second Stop
        # reverses a rise. Never jump back through the neutral pose.
        self.start = self.offset
        self.start_depth = self.progress
        self.time = 0.

    def stop(self):
        if self.held and not self.rising:
            return
        if not self.held:
            self.suppressed = False
        self.transition()
        self.still = 0.
        self.held, self.rising = True, False

    def stand(self):
        if self.held and not self.rising:
            self.transition()
            self.rising = True

    def step(self, lab, authority, drive, height, out, cue, dt):
        p = drive.p
        base = dict(zip(p.joints, out.positions), **p.passive(drive.lift))
        why = reason(lab, authority, drive, height, out)
        style = cue.get('signature',{}).get('gesture', DEFAULTS.get(cue['event'],'still'))
        if cue.get('brake') and not self.held and not why:
            why = 'brake'
        active = False
        joints = base
        phase = 'neutral'
        travel = spread = glance = 0.
        if self.held:
            style = 'stop'
            if why:
                # A new interlock immediately suppresses the overlay. Clearing
                # it must not start a pending gesture on a loaded platform.
                self.suppressed = True
                self.progress = 0.
                self.start = NEUTRAL
            self.still += dt
            if self.suppressed:
                phase = 'stopped'
                why = why or 'cancelled'
                if self.rising:
                    self.held = self.rising = self.suppressed = False
                    phase = 'neutral'
            else:
                target = NEUTRAL if self.rising else (drive.lift-p.lift[0], 1., 0.)
                duration = max(1.05, abs(target[0]-self.start[0])*4/(3*LIFT_RATE))
                if self.rising or self.still >= .18:
                    self.time += dt
                k = fold(self.time/duration)
                self.progress = self.start_depth*(1-k)+(0. if self.rising else k)
                travel,spread,glance = (a+(b-a)*k for a,b in zip(self.start,target))
                active = True
                if self.rising:
                    phase = 'rising'
                    if k == 1.:
                        self.held = self.rising = active = False
                        phase = 'neutral'
                elif k == 1.:
                    phase = 'down'
                else:
                    phase = 'lowering' if k else 'stopping'
            self.seq = None
        else:
            if self.seq != cue['seq']:
                self.seq = cue['seq']
                self.suppressed = False
                self.time = 0.
            if why:
                self.suppressed = True
            if self.suppressed and style in PHRASES:
                why = why or 'cancelled'
            if style in PHRASES and not self.suppressed:
                duration = max(.01,cue['duration_s'])
                self.time = min(duration,self.time+dt)
                travel,spread,glance = phrase(style, self.time/duration, duration)
                # Repeated cues can interrupt one another. Rate-limit the new
                # display from the previous pose, independently of Drive.
                a,b,c = self.offset
                delta = LIFT_RATE*dt
                travel = clamp(travel, a-delta, a+delta)
                mix = min(1., STEER_RATE*dt/radians(27)/max(1e-9,abs(spread-b)+abs(glance-c)))
                spread,glance = b+(spread-b)*mix,c+(glance-c)*mix
                phase = 'gesture'
                active = self.time < duration
        self.offset = (travel,spread,glance) if active else NEUTRAL
        if active:
            joints = pose(p, base, travel, spread, glance, cue['lead'])
        return dict(version=1, profile=p.key, style=style, phase=phase, reason=why,
                    active=active, held=self.held, available=not why and not self.held,
                    depth=self.progress, lift_m=joints.get('deck_lift',0.),
                    joints=joints if active else {})
