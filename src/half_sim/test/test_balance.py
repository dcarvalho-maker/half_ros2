from math import cos, hypot, radians
import json
from types import SimpleNamespace

import pytest

from half_description.geometry import V20
from half_sim.balance import G, equilibrium, live_balance, reactions
from half_sim.trials import VERSION, evaluate
from half_sim.upper import Dock, SEAT, TRAVEL
from half_sim.wall_trial import MODULES, _resources


def trial(**inputs):
    return evaluate(dict(version=VERSION,case='balance',inputs=inputs))


def test_flat_and_pickup_moments():
    report=trial(grade_pct=0,cross_pct=0)
    rows=report['samples']
    assert rows[0]['cg_m']==pytest.approx([0,0,.4])
    assert rows[0]['wheel_n']==pytest.approx([110*G/4]*4)
    assert rows[6]['cone_n']==[0]*4
    for i in range(6,17):
        r=rows[i]
        f=(i-6)/10
        assert r['mass_kg']==pytest.approx(110+65*f)
        assert r['cone_n']==pytest.approx([65*f*G/4]*4)
        assert r['wheel_n']==pytest.approx([(110+65*f)*G/4]*4)
        assert r['projected_m']==pytest.approx([0,0])
    assert rows[-1]['cg_m'][2]==pytest.approx((110*.4+65*(.5341+.172+.035+.33))/175)
    assert rows[-1]['tilt_deg']==0


@pytest.mark.parametrize('module',MODULES[1:])
@pytest.mark.parametrize('grade,cross',[(0.,12.),(8.,12.),(-12.,0.),(-8.,-10.)])
def test_balance_preserves_moments_and_limits(module,grade,cross):
    r=trial(module=module,grade_pct=grade,cross_pct=cross)
    assert len(json.dumps(r,allow_nan=False,indent=2).encode())<131072
    if module=='cargo':
        assert r['result']['result']=='mass_unknown' and len(r['samples'])==1
        return
    for q in r['samples']:
        assert all(-100.00001<=x<=100.00001 for x in q['pivot_mm'])
        assert sum(q['wheel_n'])==pytest.approx(q['ground_n'])
        assert sum(q['cone_n'])==pytest.approx(q['cone_total_n'])
        assert q['ground_n']==pytest.approx(q['mass_kg']*G/hypot(
            1.,q['grade_pct']/100,q['cross_pct']/100))
        for j in [0,1]:
            moment=sum(f*xy[j] for f,xy in zip(q['wheel_n'],q['wheel_xy_m']))
            assert moment==pytest.approx(q['ground_n']*q['projected_m'][j],abs=1e-8)


def test_level_deck_does_not_mean_equal_tyres():
    r=trial()
    before=r['samples'][31]
    after=r['samples'][-1]
    assert after['residual_deg']==pytest.approx(0)
    assert before['wheel_n'][2] > before['wheel_n'][1]
    assert before['cone_n'][2] > before['cone_n'][1]
    assert after['cone_n']==pytest.approx([65*G/4]*4)
    assert after['wheel_n'][2] > after['wheel_n'][1]
    assert hypot(*after['projected_m']) < hypot(*before['projected_m'])
    assert max(after['wheel_n'])-min(after['wheel_n']) < max(before['wheel_n'])-min(before['wheel_n'])


def test_cone_moments_and_symmetry():
    a=trial(payload_kg=50,grade_pct=10,cross_pct=0,correction_pct=0,
            offset_b_mm=50,offset_g_mm=40)['samples'][-1]
    b=trial(payload_kg=50,grade_pct=-10,cross_pct=0,correction_pct=0,
            offset_b_mm=-50,offset_g_mm=-40)['samples'][-1]
    assert a['wheel_n']==pytest.approx(list(reversed(b['wheel_n'])))
    assert a['cone_n']==pytest.approx(list(reversed(b['cone_n'])))
    assert sum(x*f for (x,y),f in zip(V20.mounts,a['cone_n']))==pytest.approx(
        a['cone_total_n']*(.050+.1*(.172+.035+.33)))
    assert sum(y*f for (x,y),f in zip(V20.mounts,a['cone_n']))==pytest.approx(
        a['cone_total_n']*.04)
    assert a['ground_n']==pytest.approx(a['mass_kg']*G*cos(radians(a['residual_deg'])))


def test_limits_can_prevent_correction():
    r=trial(grade_pct=15,cross_pct=12,ride_mm=60,payload_kg=90)
    q=r['samples'][-1]
    assert q['travel_limited'] and q['residual_deg']>0
    assert max(q['pivot_mm'])==pytest.approx(100.)
    assert 'limited' in r['result']['warnings']
    q=trial(ride_mm=100)['samples'][-1]
    assert q['tilt_deg']==0 and q['travel_limited']


def test_negative_force_and_slip_are_explicit():
    r=trial(grade_pct=15,cross_pct=20,offset_g_mm=190,payload_kg=90)
    assert 'cone_unloaded' in r['result']['warnings']
    assert r['samples'][31]['cone_n'] is None
    r=trial(module='cold',grade_pct=25,cross_pct=25,offset_b_mm=800,offset_g_mm=400,
            payload_kg=500,grip=.02)
    assert set(r['result']['warnings'])>={'wheel_unloaded','cone_unloaded','slip'}
    assert reactions([(0,0)]*4,[0,0],1) is None
    assert equilibrium(110,0,(0,0,0),0)['cone_n']==[0.]*4


def test_live_reference_follows_seats_not_just_identity():
    modules,base=_resources()
    dock=Dock(V20,modules)
    energy=SimpleNamespace(c=SimpleNamespace(base_kg=base),payload=0.)
    dock.module=modules['cold']
    dock.phase='locking'
    dock.contacts=dock.locks=[True]*4
    assert live_balance(dock,energy,SEAT)['fraction']==0
    dock.mounted=True
    for phase in ('lifting','returning'):
        dock.phase=phase
        for f in [0,.25,.5,.75,1]:
            q=live_balance(dock,energy,SEAT+(TRAVEL-SEAT)*f)
            assert q['fraction']==pytest.approx(f)
            assert q['mass_kg']==pytest.approx(base+65*f)
    dock.phase='ready'
    assert live_balance(dock,energy,0)['mass_kg']==175
    dock.phase='isolating'
    assert live_balance(dock,energy,SEAT)['mass_kg']==110
    dock.module=modules['cargo']
    assert live_balance(dock,energy,0)['reason']=='mass_unknown'
    dock.fault='contact_ag'
    assert not live_balance(dock,energy,0)['available']


@pytest.mark.parametrize('fields',[dict(grade_pct=26),dict(height_pct=101),dict(ride_mm=-101),
                                   dict(module='survey',offset_b_mm=400),dict(module='bare'),
                                   dict(correction_pct=101),dict(offset_g_mm=True)])
def test_balance_invalid(fields):
    with pytest.raises(ValueError):
        trial(**fields)
