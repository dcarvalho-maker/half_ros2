"""A 12 by 10 metre rectangular test room, centre at odom origin."""
from math import cos, sin, pi

X, Y = 6., 5.
BEAMS = 360
STEP = 2*pi / BEAMS


def scan(pose):
    x, y, yaw = pose
    ranges = []
    for i in range(BEAMS):
        a = yaw - pi + i*STEP
        u, v = cos(a), sin(a)
        dx = (X-x if u >= 0 else X+x) / max(1e-12, abs(u))
        dy = (Y-y if v >= 0 else Y+y) / max(1e-12, abs(v))
        ranges.append(min(dx, dy))
    return ranges


def advance(pose, twist, dt, radius):
    x, y, yaw = pose
    u, v, w = twist
    a = yaw+w*dt/2
    arc = dt if abs(w) < 1e-9 else 2*sin(w*dt/2)/w
    x += arc*(u*cos(a) - v*sin(a))
    y += arc*(v*cos(a) + u*sin(a))
    if abs(x)+radius > X or abs(y)+radius > Y:
        return None
    return x, y, yaw+w*dt
