"""Synthetic stress cases and mirrored protocol checks. No connected robot."""
from math import cos, isclose, pi, sin, tan, radians
import json
import pytest

from half_sim.trials import evaluate, VERSION
from half_sim.wall import ANGLES, WallGuard, fan, fit
from half_sim.wall_trial import MODULES
from half_sim.world import scan, STEP


def run(**inputs):
    return evaluate(dict(case='approach', inputs=inputs, version=VERSION))


def rays(distance, degrees=0):
    return [(a, distance/(cos(a)-sin(a)*tan(radians(degrees)))) for a in ANGLES]


@pytest.mark.parametrize('end', 'AB')
@pytest.mark.parametrize('angle', [-35, 0, 30])
def test_matched_plane_at_both_ends(end, angle):
    estimate, near, slope = fit(rays(2.3, angle))
    assert isclose(estimate, 2.3) and isclose(near, 2.3)
    assert slope == pytest.approx(tan(radians(angle)))
    r = run(end=end, angle_deg=angle, module='cold')
    assert r['result']['result'] == 'arrived'
    assert r['result']['confirmations'] == 3
    assert r['result']['in_band'] and not r['result']['false_arrival']
    assert all(not row[2] and not row[9] for row in r['samples'][-3:])
    assert [row[10] for row in r['samples'][-3:]] == [1, 2, 3]
    x = r['result']['final_x_m']
    assert (x < 0) == (end == 'A')
    assert r['result']['truth_m'] == pytest.approx(6.-abs(x))
    assert r['module']['coverage_verified'] is False


@pytest.mark.parametrize('end,d', [('A', 7.), ('B', 5.)])
def test_wrapping_and_missing(end,d):
    room = scan((1., 0., 0.))
    beams = fan(room, -pi, STEP, .02, 16., end)
    assert len(beams)==7 and fit(beams)[0]==pytest.approx(d)
    for i in (-1,0,1,179,180,181):
        room[i] = float('nan')
    assert fit(fan(room,-pi,STEP,.02,16.,end)) is None
    assert not fan(room,-pi,2*STEP,.02,16.,end)
    assert not fan(room,-pi,STEP,.02,16.,'Z')
    assert not fan(room,float('nan'),STEP,.02,16.,end)
    assert not fan([.01, float('inf'), 16.1],0,STEP,.02,16.,end)


@pytest.mark.parametrize('i', range(7))
def test_single_near_return_is_not_averaged_away(i):
    points = rays(3., 24)
    points[i] = (points[i][0], 2.)
    g = WallGuard('A', 2.2)
    g.observe(0., points)
    assert g.result=='too_close' and not g.sample(.02)


def test_new_scans_after_settling_only():
    g = WallGuard('B',2.2)
    g.observe(0., rays(2.21), sequence=1, at_rest=True)
    assert g.sample(.01)==0 and not g.confirmed
    g.observe(.05, rays(2.20), sequence=1, at_rest=True)
    g.observe(.09, rays(2.20), sequence=0, at_rest=True)
    g.observe(.10, rays(2.20), sequence=2, at_rest=False)
    assert g.last == .1 and not g.confirmed
    g.observe(.20, rays(2.20), sequence=3, at_rest=True)
    assert g.confirmed==1 and not g.result
    g.observe(.25, rays(2.20), .12, sequence=4, at_rest=True)
    assert g.confirmed==1
    g.observe(.3, rays(2.21), sequence=5, at_rest=False)
    assert not g.confirmed
    g.observe(.4, rays(2.23), sequence=6, at_rest=True)
    assert g.result=='unconfirmed' and not g.sample(.41)
    g.observe(.5, rays(5.), sequence=7)
    assert not g.sample(.51)


def test_age_and_no_recovery():
    g = WallGuard('A',2.2)
    g.observe(0., rays(4.))
    assert g.sample(.01) < 0
    g.observe(.30, rays(5.), .35)
    g.observe(.31, rays(5.), -.01)
    assert g.distance == pytest.approx(4.)
    g.observe(.35, rays(6.))
    assert g.result=='stale_scan' and g.sample(.36)==0
    assert g.state(.36)['max_gap_s'] == pytest.approx(.35)
    first = WallGuard('B', 2.2, epoch=1.)
    first.observe(1.4, rays(5.))
    assert first.result == 'stale_scan' and first.sample(1.4) == 0.
    assert first.max_gap == pytest.approx(.4)
    assert run(lag_ms=350)['result']['result']=='stale_scan'
    assert run(loss_pct=100)['result']['result']=='insufficient'


@pytest.mark.parametrize('end', 'AB')
def test_spike_regression_and_common_bias(end):
    report = run(end=end, drive='ideal', fault='spike')
    old, new = report['reference'], report['result']
    assert old['false_arrival'] and old['t_s']==pytest.approx(7.4)
    assert old['truth_m']==pytest.approx(2.242518, abs=.000001)
    assert old['distance_m']==pytest.approx(old['truth_m']-.020)
    assert new['result']=='arrived' and new['in_band']
    assert new['truth_m']==pytest.approx(2.2094, abs=.0001)
    # No free calibration from knowledge of the simulated wall.
    biased = run(end=end, bias_mm=60)['result']
    assert biased['false_arrival'] and biased['error_mm'] < -25
    # A radial bias projects along x. The middle of seven cosines is cos(2°).
    assert biased['truth_m']==pytest.approx(biased['distance_m']-.06*cos(radians(2)))


@pytest.mark.parametrize('module', MODULES)
def test_identity_replay_and_unknown_mass(module):
    args = dict(module=module, payload_kg=10, surface='matte', lag_ms=40, seed=178)
    a = run(**args)
    assert json.dumps(a, allow_nan=False, indent=2) == json.dumps(run(**a['inputs']), indent=2)
    assert len(json.dumps(a, indent=2)) < 131072
    sheet = a['module']
    assert sheet['id']==module and sheet['center_of_mass_m'] is None
    if module=='cargo':
        assert sheet['total_kg'] is None and sheet['brake_from_07_m'] is None
        assert a['result']['result']=='mass_unknown' and a['result']['final_x_m']==0
    else:
        assert sheet['total_kg']==120+sheet['module_kg']
    if module=='cold':
        assert sheet['total_kg']==185 and sheet['power_w']==180
        assert sheet['vertical_gap_m']==pytest.approx(.1889)
        assert sheet['front_m']==pytest.approx(1.30918)
        assert sheet['width_m']==pytest.approx(1.777)


def test_physics_and_seed():
    a, b = (run(module=m, fault='laser') for m in ('bare','cold'))
    assert a['result']['coast_m'] < b['result']['coast_m']
    assert run(surface='dark',seed=2)['samples']!=run(surface='dark',seed=1)['samples']
    assert run(angle_deg=30)['result']['clearance_m']<run()['result']['clearance_m']
    assert all(not r['result']['resumed'] for r in [a,b])


def test_identical_extra_height_can_cross_one_module_only():
    cold, survey = (run(module=m, extra_height_mm=150) for m in ('cold','survey'))
    assert cold['module']['vertical_gap_m'] == pytest.approx(.0389)
    assert cold['result']['result']=='arrived'
    assert survey['module']['vertical_gap_m'] == pytest.approx(-.0411)
    for r in (survey['reference'], survey['result']):
        assert r['result']=='occluded' and r['final_x_m']==0 and not r['resumed']
    with pytest.raises(ValueError):
        run(module='bare', extra_height_mm=1)


def test_shared_noise_can_fool_sector():
    r = run(drive='ideal', common_mm=10, seed=319)['result']
    assert r['false_arrival'] and r['error_mm']==pytest.approx(35.738,abs=.001)


def test_samples_expose_missed_returns():
    r = run(fault='laser')
    assert r['columns'][-1]=='ranges_m'
    assert r['samples'][-1][11]==[None]*7
    assert r['samples'][-1][7] is None
    assert all(len(row[-1])==7 for row in r['samples'])


@pytest.mark.parametrize('inputs', [
    dict(seed=True),dict(seed=1.5),dict(seed=-1),dict(loss_pct=101),dict(angle_deg=90),
    dict(surface='measured'),dict(module='../../'),dict(noise_mm=-1),dict(common_mm=float('nan')),
    dict(bias_mm=float('inf')),dict(lag_ms=-10),dict(payload_kg=-5),dict(drive='live'),
    dict(upper_path='/tmp/module.json')])
def test_unknown_or_unbounded(inputs):
    with pytest.raises(ValueError):
        run(**inputs)
