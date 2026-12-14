from math import cos, sin, hypot, pi, isclose
from xml.etree import ElementTree as ET

import pytest
from ament_index_python.packages import get_package_share_path

from half_description.geometry import PROFILES, V20, COMPACT, HALL, STEER_RATE
from half_description.model import model, read_module
from half_control.kinematics import Authority, Drive, STOP
from half_sim.companion import Companion
from half_sim.world import advance, scan


@pytest.mark.parametrize('p', PROFILES.values(), ids=PROFILES)
def test_tree(p):
    robot = ET.fromstring(model(p))
    links = {e.attrib['name'] for e in robot.findall('link')}
    assert len(links) == len(robot.findall('joint')) + 1
    assert links - {'base_link'} == {e.attrib['link'] for e in robot.findall('joint/child')}
    assert set(p.joints) | set(p.passive(0)) == {e.attrib['name'] for e in robot.findall('joint')
                             if e.attrib['type'] != 'fixed' and e.find('mimic') is None}
    assert len([n for n in links if n.endswith('_wheel')]) == len(p.wheels)
    assert len([n for n in links if n.startswith('socket_')]) == len(p.mounts)


@pytest.mark.parametrize('p', PROFILES.values(), ids=PROFILES)
def test_both_ends_and_lift(p):
    d = Drive(p)
    for sign in (-1, 1):
        for _ in range(400):
            o = d.step((sign, 0, 0), sign, .02)
        assert o.twist == (sign, 0, 0)
        assert all(isclose(v, sign/p.radius) for v in o.rates[-len(p.wheels):])
        assert isclose(d.lift, p.lift[int(sign > 0)])
        assert len(o.rates) == len(p.joints) == len(o.positions)


@pytest.mark.parametrize('p', PROFILES.values(), ids=PROFILES)
def test_rolling_constraints(p):
    drive = Drive(p)
    for cmd in [(1., 0, .14), (-.6, 0, -.2), (0., 0., .4), (.3, .2, 0.), STOP]:
        for _ in range(85):
            old = drive.angles.copy()
            out = drive.step(cmd, .1, .02)
            u, v, w = out.twist
            for i, c in enumerate(p.wheels_at(drive.lift)):
                a = drive.angles[i]
                lo, hi = p.bounds(c)
                assert lo-1e-8 <= a <= hi+1e-8
                rate = (a-old[i])/.02
                assert abs(rate) <= STEER_RATE + 1e-7
                vx, vy = u-c.y*w, v+c.x*w
                side = vy*cos(a)-vx*sin(a)+c.trail*(rate+w)
                forward = vx*cos(a)+vy*sin(a)-c.offset*(rate+w)
                assert abs(side) < 1e-7
                assert isclose(forward, out.rates[i-len(p.wheels)]*p.radius, abs_tol=1e-7)


def test_different_steering_geometries():
    for profile in (V20, HALL):
        d = Drive(profile)
        for _ in range(100):
            out = d.step((0, 0, .3), 0, .02)
        assert out.twist == (0, 0, .3)
        assert isclose(abs(d.angles[0]), abs(__import__('math').atan(profile.span/profile.track)))
        for _ in range(100):
            out = d.step((0, .4, 0), 0, .02)
        assert out.twist == ((0, .4, 0) if profile == HALL else STOP)
    d = Drive(COMPACT)
    assert d.step((0, 0, .3), 0, .02).status == 'infeasible'
    for _ in range(100):
        out = d.step((.1, 0, .1/.335), 0, .02)
    assert abs(d.angles[-1]-pi/2) < 1e-7
    assert abs(out.rates[-3]) < 1e-6


def test_authority():
    a = Authority()
    a.receive((1, 0, 0), 0, True)
    assert a.sample(.01) == STOP
    a.enable(True)
    a.receive((1, 0, 0), 0, True)
    assert a.sample(.01)[0] == 1
    a.receive(STOP, .02)
    a.receive((1, 0, 0), .03, True)
    assert not a.mission and a.sample(.04) == STOP
    a.receive((1, 0, 0), .1)
    assert a.sample(.46) == STOP
    a.halt(True)
    a.receive((1, 0, 0), .5)
    a.halt(False)
    assert a.sample(.51) == STOP
    a.receive((float('nan'), 0, 0), .55)
    assert a.sample(.56) == STOP


def test_companion():
    c = Companion()
    c.hear('Bonjour')
    assert c.state('idle', STOP)['event'] == 'hello'
    c.hear('pack.reunited')
    assert c.state('idle', STOP)['sound'] == 'home'
    assert c.state('halted', STOP)['sound'] == ''
    c.hear('drive forward')
    assert c.state('idle', STOP)['event'] == 'clarify'
    assert c.state('moving', (-1, 0, 0))['lead'] == 'A'


def test_world():
    assert scan(STOP)[180] == 6.
    assert advance((4.5, 0, 0), (1., 0, 0), .1, 1.5) is None
    x, y, _ = advance(STOP, (1., 0, 1.), pi/2, 1.5)
    assert isclose(x, 1) and isclose(y, 1)


def test_description_and_mock():
    share = get_package_share_path('half_description')
    assert model() == (share/'urdf/half.urdf').read_text()
    cargo = read_module(share/'modules/cargo.json')
    assert 'upper_tray' in model(module=cargo)
    with pytest.raises(ValueError):
        model(COMPACT, cargo)
    xml = ET.fromstring(model(mock=True))
    assert [j.attrib['name'] for j in xml.findall('ros2_control/joint')] == V20.joints


@pytest.mark.parametrize('p', PROFILES.values(), ids=PROFILES)
def test_rigid_arms(p):
    for h in (p.lift[0], 0., p.lift[1]):
        passive = p.passive(h)
        for i, c in enumerate(p.wheels_at(h)):
            arm = p.arm(i)
            if not arm:
                continue
            angle = passive[c.name+'_suspension']
            assert passive[c.name+'_level'] == -angle
            dz = arm.delta[2]*cos(angle) - arm.reach*sin(angle)
            assert abs(h+dz-arm.delta[2]) < 1e-8
            assert isclose(hypot(arm.projection(h), dz), arm.length)
            if c.trail:
                assert isclose(c.trail, arm.origin[0]+arm.projection(h))
            else:
                assert isclose(hypot(c.x-arm.origin[0], c.y-arm.origin[1]), arm.projection(h))


def test_design_reference_distances():
    for i, c in enumerate(V20.wheels):
        assert isclose(V20.arm(i).reach, .33028910, abs_tol=1e-7)
        assert abs(c.offset) == .174
    for name in ['v30', 'v31', 'v33']:
        p = PROFILES[name]
        for c, anchor in zip(p.wheels, p.pivots):
            assert isclose(abs(c.y-anchor[1]), .240)
    assert PROFILES['v32'].arm(0) is None
    assert HALL.offset == .35
    assert COMPACT.wheels[-1].trail == .335


def test_v20_plate_mesh():
    from half_description.skin import binary_stl, STATIONS, triangles
    share = get_package_share_path('half_description')
    assert (share/'meshes/v20_skin.stl').read_bytes() == binary_stl()
    assert dict(STATIONS)[932] == 347
    assert dict(STATIONS)[0] == 541.9
    from collections import Counter
    edges = Counter((a, b) for t in triangles() for a, b in zip(t, t[1:]+t[:1]))
    assert all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items())


def test_length_changes_vertical_travel():
    from half_description.geometry import with_arm_length
    short, long = [with_arm_length(V20, L) for L in (.25, .40)]
    assert short.lift[1] < V20.lift[1] < long.lift[1]
    assert long.lift[0] < V20.lift[0] < short.lift[0]
    for p in (short, long):
        assert p.pivots == V20.pivots
        for h, ref in zip(p.lift, V20.lift):
            assert isclose(p.arm(0).angle(h), V20.arm(0).angle(ref))
    xml = ET.fromstring(model())
    assert len(xml.findall('joint/mimic')) == 4
