"""Deterministic checks with the very same protocol used by the ROS nodes."""
from dataclasses import replace
import json
from math import pi

import pytest
from ament_index_python.packages import get_package_share_path

from half_control.kinematics import Authority, Drive, STOP
from half_description.geometry import COMPACT, PROFILES, V20
from half_description.model import read_module
from half_sim.console import valid
from half_sim.display import shapes
from half_sim.energy import Assumptions, Energy
from half_sim.equipment import Device, catalog
from half_sim.lab import Lab, valid_command
from half_sim.upper import FEET, LOW, TRAVEL, aligned


CONFIG = Assumptions.load(get_package_share_path('half_sim')/'config/energy.json')
MODULES, _ = catalog(get_package_share_path('half_description')/'modules')


class Rig:
    def __init__(self, initial=None, p=V20, config=CONFIG):
        self.lab = Lab(p, MODULES, initial, config)
        self.d, self.e = self.lab.dock, self.lab.energy
        self.device = Device(MODULES)
        self.drive, self.a = Drive(p), Authority()
        self.now, self.pose, self.height = 0., STOP, 0.
        self.feedback = True
        self.history = []

    def op(self, op, error='', **kw):
        result = self.lab.command(dict(kw, op=op), self.pose, self.drive.lift, self.a.halted)
        assert result['error'] == error, result

    def tick(self, move=None):
        self.now += .05
        if move is not None and not self.lab.blocked:
            self.a.receive(move, self.now)
        out, self.height, self.pose = self.lab.tick(
            self.now, .05, self.drive, self.a, self.height, self.pose)
        req = self.d.request(self.now, self.e, 5.2)
        if req and self.feedback:
            self.d.receive(self.device.reply(req, self.now), self.now)
        self.history.append(self.d.phase)
        if self.d.powered:
            assert self.d.mounted and all(self.d.contacts+self.d.locks)
        return out

    def until(self, phase, seconds=9):
        for _ in range(round(20*seconds)):
            self.tick()
            if self.d.phase == phase and (phase != 'ready' or self.d.confirmed or self.d.passive):
                return
        raise AssertionError((phase, self.d.phase, self.lab.fault, self.history[-8:]))


@pytest.mark.parametrize('name', MODULES)
def test_complete_exchange(name):
    r = Rig()
    r.op('dock', id=name)
    r.op('start', 'not_ready')
    assert all(x['frame'] in ('upper_tray', 'upper_load') for x in shapes(MODULES[name]))
    r.until('ready')
    d = r.d
    assert r.drive.lift == pytest.approx(TRAVEL)
    assert 'locking' in r.history and d.mounted and all(d.locks)
    assert d.state(r.pose, r.drive.lift, r.now)['tray'][3] == pytest.approx(.5341+.172+TRAVEL)
    if name == 'cargo':
        assert not d.powered and d.draw == 0.
        r.op('start', 'not_ready')
    else:
        assert d.powered and d.draw == MODULES[name]['standby_w']
        r.op('start')
        r.op('undock', 'not_ready')
        for _ in range(25):
            r.tick()
        assert d.reading and d.task == MODULES[name]['capabilities'][0]
        if d.moving_job:
            assert r.tick((.4, 0., 0.)).twist[0] == .4
            r.tick(STOP)
        else:
            assert r.tick((1., 0., 0.)).twist == STOP
        if name == 'reserve':
            assert r.e.aux_wh < 800 and r.e.last['assist_w'] > 0
        if name == 'relay':
            assert r.e.peer_wh > 0 and r.e.last['peer_w'] == pytest.approx(360.)
        if name == 'cold':
            assert d.reading['cold_c'] < 18.
        if name in ('bin', 'tools', 'locker'):
            r.until('ready')
            assert d.result == 'done'
        else:
            r.op('stop')
        assert r.e.upper_wh > 0
    r.op('undock')
    r.until('empty')
    assert 'isolating' in r.history and 'unlocking' in r.history
    assert not any(d.contacts+d.locks) and not d.mounted and not d.bus and not d.draw
    assert r.drive.lift == pytest.approx(LOW)
    assert r.e.bank.wh+r.e.spent_wh == pytest.approx(3200.)


@pytest.mark.parametrize('fault', [kind+'_'+key for key in FEET for kind in ('lock', 'contact')])
def test_each_socket(fault):
    r = Rig('cold')
    r.op('fault', kind=fault)
    r.until('fault')
    assert r.lab.fault == fault and 'identifying' not in r.history
    assert not r.d.powered and not r.d.mounted
    r.op('recover')
    r.until('empty')
    assert not any(r.d.contacts+r.d.locks)


@pytest.mark.parametrize('fault', ['contact_bg', 'lock_ad', 'identity', 'heartbeat', 'overload'])
def test_stop_on_fault_and_require_new_command(fault):
    r = Rig('cold')
    r.until('ready')
    r.op('start')
    for _ in range(4):
        r.tick((.4, 0., 0.))
    r.op('fault', kind=fault)
    r.until('fault')
    assert r.tick((.4, 0., 0.)).twist == STOP
    assert not r.d.bus and not r.d.draw and r.d.mounted and not r.a.mission
    r.op('recover')
    r.until('ready')
    assert r.tick().twist == STOP and not r.d.task and r.d.result == 'interrupted'


def test_timeline_captures_sequence_and_isolation():
    r = Rig()
    r.op('dock', id='cold')
    r.until('ready')
    r.op('start')
    for _ in range(12):
        r.tick((-.4, 0., 0.))
    events = r.lab.events
    assert events[-1]['end'] == 'A' and events[-1]['module'] == 'cold'
    assert any(any(e['contacts']) and not all(e['locks']) for e in events)
    assert any(e['data'] and e['powered'] and e['reading'] for e in events)
    assert all(not e['powered'] or all(e['contacts'] + e['locks']) for e in events)
    online = events[-1]
    r.op('fault', kind='lock_ad')
    r.until('fault')
    loss = events[-1]
    assert loss['fault'] == 'lock_ad' and not loss['data'] and not loss['powered']
    assert loss['draw_w'] == 0 and all(online['locks'])  # independent snapshots
    r.op('recover')
    r.until('ready')
    assert not events[-1]['fault'] and not r.d.task and r.tick().twist == STOP
    for i in range(60):
        r.tick((0.1 * (-1)**i, 0., 0.))
    assert len(events) == 48 and all(x['t_s'] < y['t_s'] for x, y in zip(events, events[1:]))


@pytest.mark.parametrize('phase', ['lowering', 'seating', 'locking', 'identifying', 'lifting',
                                   'returning', 'isolating', 'unlocking', 'separating'])
def test_cancel_in_every_phase(phase):
    r = Rig('cold')
    if phase in ('returning', 'isolating', 'unlocking', 'separating'):
        r.until('ready')
        r.op('undock')
    r.until(phase)
    r.op('stop')
    assert not r.d.powered and r.d.phase == 'fault'
    frozen = r.drive.lift
    assert r.tick().twist == STOP and r.drive.lift == frozen
    r.op('recover')
    if r.d.mounted:
        r.until('ready')
        r.op('undock')
    r.until('empty')
    assert not r.d.mounted


def test_identification_and_stale_reply():
    r = Rig('cold')
    r.feedback = False
    r.until('identifying')
    req = r.d.request(r.now, r.e, 4.)
    good = r.device.reply(req, r.now)
    r.d.receive(dict(good, session='previous'), r.now)
    r.d.receive(good, r.now+1)
    assert not r.d.confirmed
    r.d.receive(dict(good, id='locker'), r.now)
    assert r.d.fault == 'identity'
    r.op('recover')
    r.until('empty')
    r.op('dock', id='cold')
    r.until('identifying')
    r.d.receive(good, r.now)
    r.until('fault')
    assert r.d.fault == 'heartbeat'


def test_replay_does_not_keep_data_alive():
    r = Rig('cold')
    r.until('ready')
    req = r.d.request(r.now, r.e, 4.)
    reply = r.device.reply(req, r.now)
    r.d.receive(reply, r.now)
    r.feedback = False
    for _ in range(15):
        r.tick()
        r.d.receive(reply, r.now)
    assert r.d.fault == 'heartbeat' and not r.d.powered


@pytest.mark.parametrize('bad,reason', [
    ({'revision': 2}, 'identity'), ({'draw_w': float('nan')}, 'port_overload'),
    ({'draw_w': 2000}, 'port_overload'), ({'reading': {'x': float('inf')}}, 'invalid_feedback'),
    ({'done': 'yes'}, 'invalid_feedback'), ({'protocol': 'other'}, 'identity')])
def test_invalid_return(bad, reason):
    r = Rig('cold')
    r.until('ready')
    req = r.d.request(r.now, r.e, 5.)
    reply = r.device.reply(req, r.now)
    r.d.receive(dict(reply, **bad), r.now)
    assert r.lab.fault == reason and not r.d.powered


def test_no_power_before_proof_or_outside_budget():
    r = Rig('cold', config=replace(CONFIG, port_budget_w=100))
    r.until('fault')
    assert not r.d.powered and r.d.fault == 'port_overload'


def test_bay_and_profile():
    r = Rig(p=COMPACT)
    r.op('dock', 'unsupported', id='cold')
    assert not aligned((.09, 0, 0), V20.mounts)
    assert not aligned((0, 0, .2), V20.mounts)
    assert aligned((0, 0, -pi), V20.mounts)
    r = Rig()
    r.tick((.8, 0., 0.))
    r.op('dock', 'stop_first', id='cold')
    r.tick(STOP)
    r.op('dock', 'align', id='cold')
    r.pose = (0, 0, pi)
    r.op('dock', id='cold')
    r.until('ready')
    r.pose = (1, 0, 0)
    r.op('undock', 'align')


@pytest.mark.parametrize('p', PROFILES.values(), ids=PROFILES)
def test_motor_mapping_and_gear(p):
    r = Rig(p=p)
    for direction in (-1., 1.):
        r.tick((direction, 0., 0.))
        info = r.e.state()
        drives = info['motors']
        assert len(drives) == (1 if p.family == 'trike' else 4)
        if p.family == 'trike':
            assert drives[0]['wheel'] == 'b'
        assert drives[0]['rpm'] == pytest.approx(direction*20*30/pi/p.radius)
        assert sum(m['shaft_w'] for m in drives) == pytest.approx(
            CONFIG.base_kg*9.81*CONFIG.rolling_coefficient/CONFIG.gear_efficiency)
        assert 0 < info['range_km'] < 1000 and info['traction_w'] > 0
    assert r.e.bank.count <= 8
    if p == COMPACT:
        assert r.e.bank.count == 2


def test_energy_accounting_and_static_load():
    r = Rig()
    for _ in range(1200):
        r.tick()
    assert r.e.spent_wh == pytest.approx(CONFIG.electronics_w/60)
    assert r.e.state()['range_km'] is None
    r.op('conditions', grade_pct=18, payload_kg=300)
    r.tick((1., 0., 0.))
    assert r.e.last['traction_w'] > 800.
    assert r.e.temps[0] > CONFIG.ambient_c
    r.tick(STOP)
    r.op('bank', count=8, wh=1300, soc=.4)
    assert r.e.bank.capacity == 10400
    r.op('swap', 'mixed_packs', wh=1000, soc=.9)
    r.op('swap', wh=1300, soc=1)
    assert r.e.bank.soc == pytest.approx((7*.4+1)/8)
    assert r.e.bank.wh + r.e.spent_wh == pytest.approx(3200+r.e.added_wh)
    r.op('bank', count=1, wh=1000, soc=.5)
    r.op('swap', 'last_pack', wh=1000, soc=1.)


def test_power_trip_has_no_phantom_travel():
    r = Rig(p=COMPACT)
    r.op('conditions', grade_pct=30, payload_kg=1000)
    before = r.drive.roll.copy()
    assert r.tick((2., 0., 0.)).twist == STOP
    assert r.lab.fault == 'peak' and r.lab.rejected > 3000
    assert r.pose == STOP and r.drive.roll == before and not r.e.distance_m
    r.op('conditions', grade_pct=0, payload_kg=0)
    r.op('recover')
    assert r.tick().twist == STOP


def test_high_load_exposure_and_cooling():
    e = Energy(COMPACT, CONFIG)
    demand = e.estimate([0.]*len(COMPACT.joints), 0., 0., '')
    m = demand['motors'][0]
    m.update(shaft_w=2000., input_w=2300.)
    e.high_s[0] = 899.95
    assert not e.check(demand, .05)
    e.integrate(demand, .05, 0.)
    assert e.check(demand, .05) == 'reference_time'
    e.high_s[0] = 0.
    m.update(shaft_w=2500., input_w=2850.)
    e.peak_s[0] = 5.
    assert e.check(demand, .05) == 'peak_time'
    e.peak_s[0] = 0.
    e.temps[0] = CONFIG.trial_stop_c
    assert e.check(demand, .05) == 'temperature'


def test_pack_reserve_and_recovery():
    r = Rig('cold')
    r.until('ready')
    r.op('start')
    r.op('fault', kind='reserve')
    r.tick()
    assert r.e.last['pack_w'] == 0 and not r.d.powered
    r.op('recover', 'reserve')
    r.op('swap', wh=1000, soc=1.)
    r.op('recover')
    r.until('ready')
    assert not r.d.task and r.e.bank.soc > .25


@pytest.mark.parametrize('data', [
    None, [], {}, {'op': 'drive'}, {'op': 'dock', 'id': []},
    {'op': 'bank', 'count': 9, 'wh': 1300, 'soc': 1},
    {'op': 'bank', 'count': True, 'wh': 1000, 'soc': 1},
    {'op': 'swap', 'wh': 1300, 'soc': float('nan')},
    {'op': 'start', 'extra': []}, {'op': 'fault', 'kind': 'teardown'},
    {'op': 'conditions', 'payload_kg': 0, 'grade_pct': -1}])
def test_exclude_invalid_commands(data):
    assert not valid_command(data) and not valid(['lab', data])


@pytest.mark.parametrize('patch', [
    {'power_w': None}, {'data_protocol': 'unknown'}, {'mass_kg': -1}, {'id': '../abc'},
    {'standby_w': 999}, {'revision': True}, {'load_envelope_m': [0, 1, 2]},
    {'tray_m': [2, True, .04]}, {'capabilities': []}, {'qualification': 'real'}])
def test_manifest_validation(tmp_path, patch):
    path = tmp_path/'module.json'
    path.write_text(json.dumps(dict(MODULES['cold'], **patch)))
    with pytest.raises(ValueError):
        read_module(path)


@pytest.mark.parametrize('end', ['a', 'b'])
@pytest.mark.parametrize('heading', [0., pi])
def test_cold_delivery_and_ledger(end, heading):
    r = Rig()
    r.pose = (0., 0., heading)
    r.op('cycle', end=end)
    r.op('start', 'busy')
    sign = (1 if end == 'b' else -1)*(1 if heading == 0. else -1)
    phases = set()
    furthest = 0.
    for _ in range(900):
        out = r.tick()
        if out.twist != STOP:
            assert r.a.mission and r.d.task == 'cool' and r.d.reading['cold_c'] <= 6.
        phases.add(r.lab.cycle.phase)
        furthest = max(furthest, sign*r.pose[0])
        if not r.lab.cycle.active:
            break
    assert {'outbound', 'pause', 'inbound', 'dropoff', 'done'} <= phases
    assert r.d.phase == 'empty' and not r.d.draw and not r.a.mission
    assert abs(r.pose[0]) < .004 and .996 < furthest <= 1.
    assert 1.98 < r.lab.cycle.distance <= 2.
    assert r.lab.cycle.spent > r.lab.cycle.upper_wh > 0
    assert r.lab.cycle.spent == pytest.approx(r.e.spent_wh, abs=.001)


@pytest.mark.parametrize('interrupt', ['stop', 'halt', 'contact_bg', 'heartbeat', 'reserve'])
def test_cycle_interruption(interrupt):
    r = Rig()
    r.op('cycle', end='b')
    for _ in range(400):
        if r.tick().twist[0] > .2:
            break
    assert r.a.mission
    if interrupt == 'stop':
        r.op('stop')
        r.a.clear()  # manual Stop clears the command mux in the node
    elif interrupt == 'halt':
        r.a.halt(True)
    else:
        r.op('fault', kind=interrupt)
    for _ in range(25):
        r.tick()
    assert not r.a.mission and not r.lab.cycle.active and r.lab.cycle.phase == 'cancelled'
    stop = r.pose
    r.a.halt(False)
    for _ in range(10):
        r.tick()
    assert r.pose == stop


def test_cycle_energy_and_unsupported_guards():
    r = Rig()
    r.op('bank', count=2, wh=1300, soc=.10)
    r.op('cycle', 'low_charge', end='a')
    r.op('cycle', 'invalid', end='z')
    r = Rig(p=COMPACT)
    r.op('cycle', 'unsupported', end='b')


def test_receiver_limit_and_auxiliary_accounting():
    e = Energy(V20, CONFIG)
    rates = [0.]*len(V20.joints)
    e.peer_wh = 999.999
    before = e.bank.wh
    work = e.estimate(rates, 0., 400., 'share')
    e.integrate(work, .1, 0.)
    assert e.peer_wh == pytest.approx(1000.)
    assert e.upper_wh == pytest.approx(.001/CONFIG.transfer_efficiency)
    assert before-e.bank.wh == pytest.approx(e.upper_wh+.1*CONFIG.electronics_w/3600)
    e.aux_wh = .0001
    work = e.estimate(rates, 0., 8., 'extend')
    e.integrate(work, .1, 0.)
    assert work['assist_w']*.1/3600 == pytest.approx(.0001*CONFIG.transfer_efficiency)
    assert e.aux_wh == pytest.approx(0.)
    assert e.spent_wh+e.bank.wh == pytest.approx(before)


@pytest.mark.parametrize('bad_reading', [{}, {'cold_c': True}, {'cold_c': 250}])
def test_bad_temperature_cannot_authorize_travel(bad_reading):
    r = Rig('cold')
    r.until('ready')
    r.op('start')
    req = r.d.request(r.now, r.e, 5.)
    reply = r.device.reply(req, r.now)
    r.d.receive(dict(reply, reading=bad_reading), r.now)
    assert r.lab.fault == 'invalid_feedback' and not r.d.powered


def test_radio_gap_before_last_reply_cannot_rearm():
    r = Rig('cold')
    r.until('ready')
    req = r.d.request(r.now+.5, r.e, 4.)
    r.d.receive(r.device.reply(req, r.now+.69), r.now+.69)
    assert r.d.fault == 'heartbeat'


def test_unlisted_capability_is_stationary():
    r = Rig('cold')
    r.until('ready')
    r.op('start')
    r.d.module = dict(r.d.module, capabilities=['weigh'])
    assert r.lab.blocked


def test_overflow_rejected_by_protocol():
    assert not valid_command({'op': 'swap', 'wh': 1300, 'soc': 10**400})
    r = Rig('cold')
    r.until('ready')
    req = r.d.request(r.now, r.e, 4.)
    r.d.receive(dict(r.device.reply(req, r.now), draw_w=10**400), r.now)
    assert r.d.fault == 'port_overload'
