import pytest
from half_sim.systems import LINKS, Monitor, Operator, inventory
from half_control.kinematics import Authority, STOP


def echo(monitor, now, subset=LINKS):
    request = monitor.request(now)
    reply = dict(request, alive=list(subset))
    monitor.receive(reply, now+.01)
    return reply


def test_inventory():
    devices = inventory()
    assert len({d['id'] for d in devices}) == len(devices)
    assert all(d['topic'] is None for d in devices if d['mode'] in ('hardware', 'planned'))


@pytest.mark.parametrize('link', LINKS)
def test_injected_loss_latches_and_recovers(link):
    m = Monitor()
    assert m.update(0.) == 'waiting'
    echo(m, .1)
    assert not m.update(.11)
    m.muted = link
    for i in range(2, 9):
        echo(m, .1*i)
    assert m.update(.81) == 'link_'+link
    with pytest.raises(ValueError):
        m.recover(.82)
    echo(m, .9)
    assert m.update(.91) == 'link_'+link
    m.recover(.92)
    assert not m.update(.93)


def test_late_forged_and_missing_responses():
    m = Monitor()
    reply = echo(m, .1)
    assert m.update(.12) == ''
    m.receive(reply, .4)
    request = m.request(.5)
    m.receive(dict(request, epoch='different', alive=list(LINKS)), .51)
    m.receive(dict(request, alive=list(LINKS)), 1.4)
    assert m.stale(1.41) == list(LINKS)
    assert m.update(1.41) == 'link_computer'


def test_priority_and_timeout():
    operator = Operator()
    a = Authority()
    a.enable(True)
    assert operator.source(a) == 'mission'
    for i, name in enumerate(('local', 'radio', 'wired')):
        t = i*.05
        assert operator.accept(a, name, t)
        a.receive((1., 0., 0.), t)
        assert not a.mission and operator.source(a) == name
    assert not operator.accept(a, 'radio', .11)
    assert not operator.accept(a, 'local', .12)
    assert a.sample(.48) == STOP
    assert operator.source(a) == 'idle'
    a.halt(True)
    assert not operator.accept(a, 'wired', .5)
    assert operator.source(a) == 'halt'
    a.halt(False)
    assert a.sample(.51) == STOP
