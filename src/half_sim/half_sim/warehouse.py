"""Plan projections of the 4-arm rig. Rectangular tyre cylinders viewed from above."""
from math import cos, degrees, hypot, pi, sin

from half_control.kinematics import Drive
from half_description.geometry import PROFILES


# Ties at mirrored corners can differ by a few ULPs across math libraries.
# This threshold is for labels only. Clearance and contact use the raw extrema.
LABEL_TOLERANCE = 1.e-12


def box(x, y, length, width, a=0.):
    u, v = length/2, width/2
    ca, sa = cos(a), sin(a)
    return [(x+i*ca-j*sa, y+i*sa+j*ca) for i, j in ((u,v), (-u,v), (-u,-v), (u,-v))]


def pieces(p, c, angles):
    yield 'deck', p.seat_z, box(0, 0, *p.deck[:2])
    yield 'body', p.seat_z, box(0, 0, .82, 1.084)
    top = p.seat_z
    if p.upper == 'sensors':
        for side in (-1, 1):
            yield 'support', top+.185, box(.77*side, 0., .08, 1.34)
            yield 'sensor', top+.26, box(.77*side, .55*side, .12, .12)
        top += .26
    if c['load_height_m']:
        yield 'load', top+c['load_height_m'], box(c['shift_m'], 0., c['load_length_m'], c['load_width_m'])
    for w, a in zip(p.wheels, angles):
        dx, dy = -w.offset*sin(a), w.offset*cos(a)
        yield 'arm_'+w.name, p.radius+.06, box(w.x+dx/2, w.y+dy/2, .07, p.offset, a)
        yield 'tire_'+w.name, 2*p.radius, box(w.x+dx, w.y+dy, 2*p.radius, p.width, a)


def at_posts(poly, pitch):
    """Largest |y| at each solid post, including clipped edge intersections."""
    extent = 0.
    left, right = min(x for x, _ in poly), max(x for x, _ in poly)
    for k in range(-4, 4):
        center = (k+.5)*pitch
        a, b = center-.05, center+.05
        if right < a or left > b:
            continue
        for i, (x, y) in enumerate(poly):
            if a <= x <= b:
                extent = max(extent, abs(y))
            x0, y0 = poly[i-1]
            for bound in (a, b):
                if min(x, x0) < bound < max(x, x0):
                    extent = max(extent, abs(y+(y0-y)*(bound-x)/(x0-x)))
    return extent


def warehouse(c):
    p = PROFILES[c['profile']]
    drive = Drive(p)
    # Steering phase uses the same joint limits and branch selection as Pilot.
    sign = 1 if c['turn'] == 'left' else -1
    poses = [(0., tuple(drive.angles))]
    for _ in range(100):
        out = drive.step((0., 0., sign*.5), 0., .02)
        poses.append((0., tuple(drive.angles)))
        if out.status == 'moving':
            break
    if not out.twist[2]:
        raise ValueError('pivot unavailable')
    for i in range(1, 181):
        poses.append((sign*pi*i/180, tuple(drive.angles)))
    half = c['width_m']/2
    wall = c['obstacle'] == 'wall'
    minimum = float('inf')
    max_width = 0.
    hit = limit = None
    samples, events = [], []
    for i, (yaw, angles) in enumerate(poses):
        ca, sa = cos(yaw), sin(yaw)
        reach = extent = 0.
        name, kind = '', ''
        touching = []
        for part, top, corners in pieces(p, c, angles):
            poly = [(x*ca-y*sa, x*sa+y*ca) for x, y in corners]
            outer = max(abs(y) for x, y in poly)
            reach = max(reach, outer)
            continuous = wall or top >= c['beam_m']
            current = outer if continuous else at_posts(poly, c['pitch_m'])
            if current >= half and part not in touching:
                touching.append(part)
            if current > extent + LABEL_TOLERANCE or (current > 0 and not name):
                name = part
                kind = 'wall' if wall else ('beam' if continuous else 'post')
            extent = max(extent, current)
        if i == 0:
            straight = 2*reach
        max_width = max(max_width, 2*reach)
        margin = half - extent
        # For an open bay the sides need not be occupied at this angle.
        if extent and margin < minimum - LABEL_TOLERANCE:
            limit = dict(piece=name, obstacle=kind, yaw_deg=round(degrees(yaw), 2),
                         steer_deg=round(degrees(angles[0]), 2))
        if extent:
            minimum = min(minimum, margin)
        if hit is None and margin <= 0:
            hit = dict(piece=name if name in touching else touching[0], pieces=touching,
                       obstacle=kind, yaw_deg=round(degrees(yaw), 2),
                       steer_deg=round(degrees(angles[0]), 2))
            events.append(dict(action='contact', sample=i, **hit))
        samples.append([round(degrees(yaw), 4), round(degrees(angles[0]), 4),
                        round(2*reach, 6), round(margin, 6) if extent else None, name, touching])
    # Analytical bound for parallel solid walls, including the complete yaw sweep.
    radius = max(hypot(x, y) for _, _, poly in pieces(p, c, drive.angles) for x, y in poly)
    envelope = max(max_width, 2*radius)
    if wall:
        minimum = half-envelope/2
    result = dict(straight_m=straight, swept_m=envelope,
                  pivot_margin_m=None if limit is None else minimum,
                  pivot_clear=hit is None and minimum>0,
                  exit_margin_m=half-straight/2, exit_clear=straight<c['width_m'],
                  first_contact=hit, limiting=limit,
                  loaded_height_m=max(z for _, z, _ in pieces(p, c, drive.angles)))
    # Send the initial outlines plus wheel pivots. Clients rotate this geometry
    # for display. All clearances above are computed here, in metres.
    shapes = [[name, z, [list(corner) for corner in poly]] for name, z, poly in pieces(p, c, poses[0][1])]
    return dict(result=result, assumptions=dict(post_width_m=.1, yaw_step_deg=1,
                parts=shapes, pivots=[[w.name,w.x,w.y] for w in p.wheels]),
                columns=['yaw_deg','ag_steer_deg','width_m','side_margin_m','piece','touching'],
                samples=samples, events=events)
