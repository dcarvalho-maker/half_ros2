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
    assert set(p.joints) == {e.attrib['name'] for e in robot.findall('joint')
                             if e.attrib['type'] != 'fixed'}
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
            for i, c in enumerate(p.wheels):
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
