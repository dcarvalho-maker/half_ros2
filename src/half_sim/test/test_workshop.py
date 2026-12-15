import json
from pathlib import Path
from math import pi

import pytest

from half_control.kinematics import STOP
from half_sim.companion import Companion
from half_sim.console import valid
from half_sim.proximity import reading, RangeGuard
from half_sim.signature import validate, from_json, SOCIAL
from half_sim.trials import evaluate, VERSION
from half_sim.world import scan, STEP


def trial(case, **inputs):
    report = evaluate(dict(version=VERSION, case=case, inputs=inputs))
    assert report['scope']=='simulation-only'
    assert json.loads(json.dumps(report, allow_nan=False)) == report
    assert all(len(row)==len(report['columns']) for row in report['samples'])
    return report


@pytest.mark.parametrize('grade', (0,5,10))
@pytest.mark.parametrize('weight', (0,90))
@pytest.mark.parametrize('grip', (.22,.65))
@pytest.mark.parametrize('soc', (55,100))
def test_ends(grade, weight, grip, soc):
    cfg = dict(grade_pct=grade, payload_kg=weight, grip=grip, soc_pct=soc)
    a, b = (trial('ramp', end=e, **cfg) for e in 'AB')
    for left, right in zip(a['samples'], b['samples']):
        assert left[1]==right[1] and left[2]==-right[2]
    for report in (a,b):
        r = report['result']
        assert r['outcome']=='returned'
        assert r['restart_end']!=report['inputs']['end']
        assert r['time_s'] > r['delay_s'] and r['stopping_m'] > 0
        assert r['drift_m']==r['rollback_m']==0
        assert r['recovered_wh'] >= 0 and r['dissipated_wh'] > 0
        if soc == 100:
            assert r['recovered_wh']==0


def test_no_false_return_and_hold_margin():
    stalled = trial('ramp', direction='up', grade_pct=30, speed_m_s=.2, grip=.02)
    r = stalled['result']
    assert r['outcome'] == 'approach_failed' and r['requested_stop_s'] is None
    assert r['trigger_x_m'] is None and r['marker_crossed'] is None
    empty = trial('ramp', soc_pct=0)['result']
    assert empty['pack_depleted'] and not empty['drive_wh'] and not empty['recovered_wh']
    assert empty['restart_end'] is None
    weak = trial('ramp', margin_m=.7, hold_n=0)['result']
    assert weak['outcome'] == 'drift' and weak['stopping_m'] < .7
    assert weak['marker_margin_m'] < 0 and weak['marker_crossed']


@pytest.mark.parametrize('end', ['A', 'B'])
def test_empty_pack_during_return(end):
    # Close to zero initial energy. The pack runs out during the return.
    rpt = trial('ramp', grade_pct=0, soc_pct=.004, end=end)
    assert rpt['result']['pack_depleted']
    assert rpt['result']['outcome'] == 'restart_failed'
    assert rpt['result']['restart_end'] != end
    assert [e['action'] for e in rpt['events']][-3:] == [
        'restart', 'depleted', 'restart_failed']
    last = rpt['samples'][-1]
    assert last[2] != 0 and last[3] == 0


def test_hold_rollback_and_energy():
    default = trial('ramp')['result']
    full = trial('ramp', soc_pct=100)['result']
    down = trial('ramp', hold_n=10)['result']
    assert full['stopping_m'] > default['stopping_m'] > trial('ramp', direction='up')['result']['stopping_m']
    assert down['outcome']=='drift' and down['drift_m'] > .1 and down['restart_end'] is None
    assert trial('ramp', assist=False)['result']['rollback_m'] > 0
    assert trial('ramp', regen=False)['result']['recovered_wh'] == 0
    assert trial('ramp', aux_w=180)['result']['aux_wh'] > default['aux_wh']
    assert trial('ramp', grip=.03)['result']['stopping_m'] is None
    assert trial('ramp', restart=False)['result']['outcome']=='held'
    assert trial('ramp', margin_m=.1)['result']['marker_margin_m'] < 0
    assert trial('ramp', soc_pct=99.99999)['result']['recovered_wh'] <= .000401


@pytest.mark.parametrize('fault', ['laser','radio','power'])
def test_no_auto_resume(fault):
    r = trial('ramp', fault=fault)['result']
    assert r['restart_end'] is None and r['outcome']=='held'
    assert r['stopping_m'] > trial('ramp')['result']['stopping_m']


@pytest.mark.parametrize('profile', ['v20b2','v20b4'])
@pytest.mark.parametrize('turn', ['left','right'])
def test_pivot_and_exit(profile,turn):
    r = trial('warehouse', profile=profile, turn=turn)['result']
    assert r['straight_m']==pytest.approx(1.4)
    assert r['swept_m']==pytest.approx(2.504254,abs=1e-5)
    assert r['exit_clear'] and not r['pivot_clear']
    assert r['first_contact']['piece'].startswith('tire_')
    assert r['pivot_margin_m']==pytest.approx(-.052127,abs=1e-5)
    assert trial('warehouse', width_m=3.)['result']['pivot_clear']


@pytest.mark.parametrize('turn,tires', [('left',['tire_ad','tire_bg']), ('right',['tire_ag','tire_bd'])])
def test_wall_contacts_include_mirrored_tyres(turn,tires):
    report = trial('warehouse',profile='v20b4',turn=turn)
    first = report['result']['first_contact']
    assert first['piece']==tires[0] and first['pieces']==tires
    assert report['samples'][report['events'][0]['sample']][5] == tires
    assert report['samples'][report['events'][0]['sample']-1][5] == []
    for n in [58,59,66,89,95]:
        assert report['samples'][n][4]==tires[0]


def test_rack_clearance_and_load():
    open_bay = dict(obstacle='rack', pitch_m=4., width_m=1.8)
    assert trial('warehouse', **open_bay)['result']['pivot_clear']
    assert not trial('warehouse', obstacle='rack', pitch_m=1.4, width_m=1.8)['result']['pivot_clear']
    loaded = trial('warehouse', load_height_m=.8, beam_m=.85, **open_bay)['result']
    assert loaded['first_contact']['piece']=='load'
    assert loaded['first_contact']['obstacle']=='beam'
    assert not trial('warehouse', width_m=1.35)['result']['exit_clear']


def test_arm_and_load_transfer():
    r = trial('terrain')['result']
    long = trial('terrain', arm_mm=400)['result']
    assert r['geometric_travel_mm']==pytest.approx(200,abs=.01)
    assert long['geometric_travel_mm']==pytest.approx(242,abs=.3)
    assert long['track_m']>r['track_m']
    level = trial('terrain', bump_mm=0,cross_pct=0)['result']
    assert sum(level['load_n'])==pytest.approx(200*9.81)
    assert len(set(level['load_n']))==1
    assert not trial('terrain', spring_n_mm=95, bump_mm=100)['result']['continuous_contact']
    assert trial('terrain', cross_pct=20, grip=.1)['result']['grip_margin']<0


@pytest.mark.parametrize('end',['A','B'])
@pytest.mark.parametrize('fault,expected', [('none','arrived'),('laser','stale_scan'),
                                             ('obstacle','too_close'),('frozen','frozen')])
def test_both_approaches(end,fault,expected):
    r = trial('approach', end=end, fault=fault)['result']
    assert r['result']==expected and not r['resumed']
    assert (end=='A')==(r['final_x_m']<0)
    if not fault or fault=='none':
        assert abs(r['distance_m']-2.2)<.025


def test_age_and_orientation():
    room = scan((1.,0.,0.))
    assert reading(room,-pi,STEP,0.,16.,'A')==7.
    assert reading(room,-pi,STEP,0.,16.,'B')==5.
    assert reading(room,0.,STEP,0.,16.,'A')==5.
    assert reading([float('nan')],0.,STEP,0.,16.,'B') is None
    assert reading([1.],0.,STEP,0.,16.,'A') is None
    g = RangeGuard('A',2.2)
    g.accept(1.,3.,.8)
    assert g.last is None and g.sample(1.)==0.
    g.accept(2.,3.,.12)
    assert g.sample(2.)<0.
    g.accept(2.25,4.)
    assert g.sample(2.26)==0. and g.result=='stale_scan'


@pytest.mark.parametrize('case,inputs', [
    ('warehouse',{'profile':'v33'}),('terrain',{'arm_mm':0}),('terrain',{'cross_pct':float('nan')}),
    ('ramp',{'soc_pct':101}),('ramp',{'fault':'other'}),('ramp',{'speed_m_s':True}),
    ('ramp',{'cmd_vel':1}),('approach',{'end':'C'}),('drive',{}),('ramp',{'restart':1})])
def test_bad_input(case,inputs):
    with pytest.raises(ValueError):
        evaluate(dict(version=VERSION,case=case,inputs=inputs))


def score(event='pack.wait'):
    return dict(version='half.signature/1', name='Echo',event=event, frames=[[128]*24 for i in range(4)],
                tempo=100, wave='sine', notes=[60,0,64,0,67,0,0,0])


@pytest.mark.parametrize('event', SOCIAL)
def test_artist(event):
    s = score(event)
    assert valid(['signature',s]) and from_json(json.dumps(s))==s
    c = Companion()
    c.register(s)
    c.hear(event)
    assert c.state('idle',STOP)['signature']==s
    assert 'signature' not in c.state('fault',STOP)
    assert 'signature' not in c.state('idle',STOP)
    c.hear(event)
    assert c.state('moving',(-.5,0,0))['event']=='moving'
    assert c.state('idle',STOP)['brake']
    assert 'signature' not in c.state('idle',STOP)
    c.clear_signature(event)
    assert 'signature' not in c.state('idle',STOP)


@pytest.mark.parametrize('field,value', [('event','halted'),('event','moving'),('event','fault'),
    ('name','\n'),('name',''),('frames',[[1]*24]),('frames',[[4096]*24]*4),('tempo',False),
    ('notes',[2]*8),('notes',[60]*100),('wave','file'),('op','drive'),('version','next')])
def test_untrusted_score(field,value):
    s = score()
    s[field]=value
    with pytest.raises(ValueError):
        validate(s)
    assert not valid(['signature',s])


@pytest.mark.parametrize('name,event', [('wait','pack.wait'),('welcome','pack.reunited'),('done','done')])
def test_open_signatures(name, event):
    path = Path(__file__).resolve().parents[3]/'examples'/(name+'.json')
    score = from_json(path.read_text())
    assert score['event'] == event and valid(['signature', score])
    assert 0 in score['notes']


def test_observation_times_and_start_boundary():
    guard = RangeGuard('B', 2.2, epoch=12.)
    guard.accept(12.1, 4., .2)
    assert guard.last is None
    guard.accept(12.2, 4., .1)
    assert guard.sample(12.2) > 0.
    assert guard.sample(12.47) == 0.
    report = guard.state(12.47)
    assert report['last_valid_s'] == pytest.approx(.1)
    assert report['max_gap_s'] >= .35 and report['command_m_s'] == 0.
    assert report['last_command_m_s'] > 0 and report['source'] == 'mission'
