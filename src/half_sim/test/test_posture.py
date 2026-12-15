"""Interaction is a visual overlay on a stationary, empty model."""
from pathlib import Path
from math import radians
import pytest

from half_control.kinematics import STOP
from half_description.geometry import LIFT_RATE, STEER_RATE, PROFILES
from half_sim.console import valid
from half_sim.posture import order, STYLES, pose
from half_sim.signature import validate, from_json
from test_lab import Rig


BARE = ('v20', 'v20b2', 'v20b4', 'v33base')
FILE = Path(__file__).resolve().parents[3] / 'examples' / 'with_me.json'


def say(r, words):
    return r.lab.say(words, r.a, r.now)


def body(r):
    return r.lab.cue['body']


def still(r, frames):
    for _ in range(frames):
        assert r.tick().twist == STOP


@pytest.mark.parametrize('word', (' STOP ! ', 'Stop!', 'arrête', 'halte', '止まれ。', 'ＳＴＯＰ！'))
def test_whole_phrase(word):
    assert order(word) == 'down' and valid(['cue',word])
    assert order('Debout !') == order('stand up.') == 'up'
    for text in ['do not stop', 'Stop, debout', 'stop2', 'stop'+' '*80, [], True, None]:
        assert not order(text) and not valid(['cue',text])


@pytest.mark.parametrize('profile', BARE)
def test_stop_first_then_lower_then_wait_for_an_explicit_release(profile):
    p = PROFILES[profile]
    r = Rig(p=p)
    assert r.tick((.4,0.,0.)).twist[0] == .4
    before = r.pose
    initial = r.drive.roll[:]
    assert say(r,'Stop !') == 'down'
    assert r.lab.blocked and r.a.last is None
    still(r,3)
    assert body(r)['phase'] == 'stopping' and not body(r)['depth']
    still(r,57)
    assert r.lab.cue['brake'] and r.lab.cue['event'] == 'crouch'
    assert body(r)['phase'] == 'down' and body(r)['depth'] == 1.
    assert body(r)['lift_m'] == pytest.approx(p.lift[0])
    q = body(r)['joints']
    assert set(q) == set(p.joints) | set(p.passive(0.))
    assert any(q[k] != 0 for k in q if k.endswith('_roll'))
    if p.family == 'trike':
        assert q['b_steer'] == 0.
    else:
        for c in p.wheels:
            steer = q[c.name+'_steer']
            assert abs(steer) == pytest.approx(radians(27 if p.family == 'swing4' else 6.5))
            assert p.bounds(c)[0] <= steer <= p.bounds(c)[1]
    for k,v in p.passive(p.lift[0]).items():
        assert q[k] == pytest.approx(v)
    r.op('bank','stand_first',wh=1000,count=2,soc=.4)
    say(r,'hello')
    assert r.tick((.5,0.,0.)).twist == STOP
    assert r.pose == before and body(r)['held']
    assert r.drive.roll == initial and r.drive.lift == 0. and not any(r.drive.angles)
    assert say(r,'Debout') == 'up'
    assert r.tick((.2,0.,0.)).twist == STOP
    assert body(r)['phase'] == 'rising' and r.lab.blocked
    still(r,64)
    assert not r.lab.blocked and not body(r)['joints']
    assert r.pose == before and r.a.last is None and r.drive.roll == initial
    assert r.tick((.4,0.,0.)).twist[0] == .4


@pytest.mark.parametrize('style', STYLES)
@pytest.mark.parametrize('tempo', (60,160))
def test_scores_never_move_the_base_and_follow_joint_limits(style,tempo):
    for key in BARE:
        r = Rig(p=PROFILES[key])
        s = dict(from_json(FILE.read_text()), gesture=style, tempo=tempo)
        assert r.lab.friend.register(s) == 'pack.wait' and valid(['signature',s])
        say(r,'Attends-moi !')
        last = {}
        changed = False
        for _ in range(90):
            out = r.tick()
            assert r.pose == STOP and out.twist == STOP
            assert not any(out.positions) and not any(out.rates)
            b = body(r)
            changed |= b['active']
            q = b['joints']
            for name in set(q) | set(last):
                diff = abs(q.get(name,0.)-last.get(name,0.))
                if name == 'deck_lift':
                    assert diff <= .05*LIFT_RATE + 1e-8
                if name.endswith('_steer'):
                    assert diff <= .05*STEER_RATE + 1e-8
            last = q
        assert changed == (style != 'still')
        assert not last and r.lab.cue['event'] == 'idle'


def test_interrupted_gesture_and_stop_during_rise_are_continuous():
    r = Rig()
    say(r,'Attends-moi')
    still(r,24)
    assert body(r)['lift_m'] < -.01
    for cmd,frames in [('stop',50),('debout',23),('stop',56),('debout',61)]:
        last = body(r)['lift_m']
        say(r,cmd)
        for _ in range(frames):
            r.tick()
            value = body(r)['lift_m']
            assert abs(value-last) <= .05*LIFT_RATE + 1e-8
            last = value
    assert last == 0. and r.pose == STOP


@pytest.mark.parametrize('key', sorted(set(PROFILES)-set(BARE)))
def test_permanent_upper_and_fixed_profiles_keep_their_posture(key):
    r = Rig(p=PROFILES[key])
    say(r,'hello')
    still(r,8)
    assert not body(r)['active'] and body(r)['reason'] in ('loaded','fixed')
    say(r,'stop')
    still(r,65)
    assert body(r)['phase'] == 'stopped' and r.lab.blocked
    say(r,'debout')
    still(r,1)
    assert not r.lab.blocked


@pytest.mark.parametrize('obstacle', ('payload','slope','low','halt','module','fault'))
def test_stop_does_not_override_an_interlock(obstacle):
    r = Rig('cargo' if obstacle=='module' else None)
    if obstacle == 'slope':
        r.op('conditions',grade_pct=.1,payload_kg=0.)
    elif obstacle == 'payload':
        r.op('conditions',grade_pct=0.,payload_kg=.1)
    elif obstacle == 'low':
        r.op('bank', count=2,wh=1000,soc=r.e.c.low_soc)
    elif obstacle == 'halt':
        r.a.halt(True)
    elif obstacle == 'fault':
        r.op('fault', kind='reserve')
    say(r,'Stop !')
    still(r,50)
    assert r.lab.blocked and not body(r)['active'] and body(r)['phase']=='stopped'
    if obstacle == 'halt':
        assert r.lab.cue['event'] == 'halted'
        r.a.halt(False)
        still(r,15)
        assert body(r)['reason']=='cancelled' and not body(r)['active']
    say(r,'Debout')
    still(r,1)
    assert not r.lab.body.held and r.pose == STOP
    if obstacle == 'fault':
        assert r.lab.blocked and r.lab.fault


def test_transfer_and_mission_cannot_restart_a_social_gesture():
    r = Rig()
    r.op('dock',id='cold')
    still(r,8)
    say(r,'stop')
    still(r,4)
    assert r.d.fault == 'interrupted' and not body(r)['active']
    r = Rig()
    r.a.enable(True)
    say(r,'bonjour')
    still(r,5)
    assert body(r)['reason']=='busy'
    r.a.enable(False)
    still(r,5)
    assert body(r)['reason']=='cancelled' and not body(r)['active']
    say(r,'bonjour')
    still(r,3)
    assert body(r)['active']
    r.op('stop')
    still(r,3)
    assert not body(r)['active'] and not body(r)['held']
    say(r,'hello')
    still(r,4)
    assert r.tick((-.4,0.,0.)).twist[0] == -.4
    assert not body(r)['active'] and r.lab.cue['lead']=='A'
    assert r.tick(STOP).twist == STOP
    still(r,45)
    assert r.lab.cue['event']=='idle' and not body(r)['active']


def test_invalid_or_reserved_gestures_cannot_be_registered():
    s = from_json(FILE.read_text())
    for change in (dict(gesture='stop'),dict(gesture='stand'),dict(gesture=None),
                   dict(gesture={'drive':1}),dict(event='crouch'),dict(event='stand'),
                   dict(deck_lift=.03),dict(version='half.signature/1'),dict(joints={})):
        obj = dict(s, **change)
        with pytest.raises(ValueError):
            validate(obj)
        assert not valid(['signature',obj])
    del s['gesture']
    with pytest.raises(ValueError):
        validate(s)


def test_symmetry_and_passive_pins_at_both_ends():
    p = PROFILES['v20']
    for h in p.lift:
        qa = pose(p,{'deck_lift':h}, .025,.1,.4,'A')
        qb = pose(p,{'deck_lift':h}, .025,.1,.4,'B')
        for side in ['g','d']:
            assert qa['a'+side+'_steer'] == pytest.approx(qb['b'+('d' if side=='g' else 'g')+'_steer'])
            for end in ['a','b']:
                q = qa[end+side+'_suspension']
                assert qa[end+side+'_level'] == -q
                assert p.lift[0] <= qa['deck_lift'] <= p.lift[1]

def test_tempo_travels_with_no_history_and_no_control_fields():
    file = FILE.with_name('tempo.json')
    character = from_json(file.read_text())
    assert valid(['signature',character])
    assert character['signatures'][1] == from_json(FILE.read_text())
    for profile in BARE:
        r = Rig(p=PROFILES[profile])
        assert r.lab.friend.register(character) == 'character'
        assert len(r.lab.friend.scores) == 5
        still(r,4)
        assert r.lab.cue['character'] == 'Tempo' and r.lab.cue['event'] == 'idle'
        for score in character['signatures']:
            say(r,score['event'])
            still(r,7)
            assert r.lab.cue['signature'] == score and body(r)['style'] == score['gesture']
            assert body(r)['active'] and not any(r.drive.roll)
        say(r,'stop')
        still(r,5)
        assert 'signature' not in r.lab.cue and r.lab.cue['brake']


def test_invalid_character_does_not_replace_a_valid_response():
    r = Rig()
    character = from_json(FILE.with_name('tempo.json').read_text())
    scores = character['signatures']
    r.lab.friend.register(character)
    bad = dict(scores[-1], event='halted')
    for change in [dict(signatures=scores[:-1]),dict(signatures=scores*2),dict(name=''),
                   dict(signatures=scores[:-1]+[bad]),dict(signatures=scores[:-1]+[scores[0]]),
                   dict(signatures=None),dict(memory=[]),dict(speaker='url'),dict(drive=[1])]:
        packet = dict(character,**change)
        with pytest.raises(ValueError):
            r.lab.friend.register(packet)
        assert not valid(['signature',packet])
        assert r.lab.friend.character == 'Tempo'
        assert list(r.lab.friend.scores.values()) == scores
    scores[0]['notes'][0] = 84
    assert r.lab.friend.scores['hello']['notes'][0] != 84


def test_an_edit_is_heard_on_the_next_cue_only():
    r = Rig()
    c = from_json(FILE.with_name('tempo.json').read_text())
    r.lab.friend.register(c)
    say(r,'hello')
    still(r,3)
    current = r.lab.cue.copy()
    new = dict(c['signatures'][0],name='Nova',tempo=66,gesture='rest')
    r.lab.friend.register(new)
    still(r,4)
    assert r.lab.cue['signature'] == current['signature']
    assert r.lab.cue['seq'] == current['seq']
    say(r,'hello')
    still(r,4)
    assert r.lab.cue['signature'] == new
    assert body(r)['style']=='rest' and r.lab.cue['seq'] > current['seq']
