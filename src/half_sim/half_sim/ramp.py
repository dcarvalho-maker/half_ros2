"""One-dimensional ramp experiment, separate from live command authority.

World X points downhill. Positive s is along the initial travel direction.
Forces and capacities here are illustrative inputs for software comparisons.
"""
from math import hypot, copysign

DT = .02
BASE_KG = 110.
MODEL = dict(base_kg=BASE_KG, rolling=.02, drive_n=750., service_n=570.,
             backup_n=260., regen_n=150., regen_limit_w=360., regen_eff=.72,
             drive_eff=.79, capacity_wh=4000., overhead_w=42.,
             delay_s=.12, expiry_s=.35, hold_s=10., drive_delay_s=.16,
             max_stop_s=6., max_drift_m=2., restart_distance_m=.45)


def ramp(c):
    m = MODEL
    kg = BASE_KG + c['payload_kg']
    travel = 1 if c['direction'] == 'down' else -1
    heading = 1 if c['end'] == 'B' else -1
    slope = c['grade_pct']/100
    normal = kg*9.81/hypot(1, slope)
    gravity = travel*normal*slope
    rolling = normal*m['rolling']
    grip = c['grip']*normal
    # Keep acceptance and stored energy separate. A pack which refused
    # regeneration at the trigger continues to refuse it for this test.
    room = (1-c['soc_pct']/100)*m['capacity_wh']
    stored = m['capacity_wh']-room
    fault = c['fault']
    delay = m['delay_s'] + (m['expiry_s'] if fault in ('radio', 'laser') else 0)
    request_at = 1.
    applied_at = request_at + delay
    v, s = c['speed_m_s'], 0.
    mark = stop_t = stopped = start_s = None
    drift = rollback = recovered = dissipated = overhead = consumed = 0.
    samples, events = [], []
    last_phase = ''
    restart = c['restart'] and fault == 'none'
    outcome = 'no_stop'
    most_forward = 0.
    depleted = False
    end_time = 0.
    max_v = v
    for i in range(1150):
        t = i*DT
        end_time = t
        if not depleted and stored+recovered-consumed-overhead <= 0.:
            depleted = True
            restart = False
            events.append(dict(t_s=round(t, 3), action='depleted', reason='empty_pack'))
            if start_s is not None:
                # The return is already under way. Preserve the observed speed
                # at loss of traction and cancel the request. Rest is unknown.
                outcome, target = 'restart_failed', 0.
                break
        power = not depleted and not (fault == 'power' and t >= request_at)
        motor = min(grip, m['drive_n']) if power else 0.
        if t >= request_at and mark is None:
            mark = s
        if stop_t is not None and t >= stop_t + m['hold_s'] - 1e-8:
            if not restart or drift > .001:
                outcome = 'drift' if drift > .001 else 'held'
                break
            if start_s is None:
                start_s = s
        starting = start_s is not None
        lifting = starting and t >= stop_t+m['hold_s']+m['drive_delay_s']-1e-8
        standing = stop_t is not None and not lifting
        if starting:
            phase = 'restart'
        elif standing:
            phase = 'hold'
        elif t >= applied_at-1e-8:
            phase = 'brake'
        elif t >= request_at:
            phase = 'delay'
        else:
            phase = 'approach'
        if phase != last_phase:
            events.append(dict(t_s=round(t, 4), action=phase,
                               reason=fault if phase == 'delay' else ''))
            last_phase = phase

        brake = regen = drive = 0.
        # Use a fixed start point in the world, even with A leading.
        target = c['speed_m_s'] if phase == 'approach' else (-.45 if starting else 0.)
        if standing:
            # Start assistance holds until drive torque is available.
            brake = 0. if starting and not c['assist'] else min(grip, c['hold_n'])
        elif phase == 'brake':
            friction = m['service_n'] if power else m['backup_n']
            if power and c['regen'] and room > 1e-9 and abs(v) > .05:
                regen = min(grip, m['regen_n'], m['regen_limit_w']/abs(v),
                            room*3600/(m['regen_eff']*abs(v)*DT))
            brake = min(grip, friction+regen)
        elif phase in ('approach', 'restart'):
            desired = (target-v)*kg/DT - gravity + copysign(rolling, target)
            if desired*v < 0 and target*v >= 0:
                brake = min(grip, m['service_n'] if power else m['backup_n'], abs(desired))
                if power and c['regen'] and room > 1e-9 and abs(v) > .05:
                    regen = min(brake, m['regen_n'], m['regen_limit_w']/abs(v),
                                room*3600/(m['regen_eff']*abs(v)*DT))
            else:
                drive = max(-motor, min(motor, desired))
        # Implicit Coulomb resistance avoids a fictitious sign change when
        # the available braking force exceeds the force needed for rest.
        free = v + (gravity+drive)*DT/kg
        after = copysign(max(0., abs(free)-(rolling+brake)*DT/kg), free)
        if v*after < 0 and phase in ('brake', 'delay', 'approach'):
            after = 0.
        duration = DT
        if v and not after and not drive:
            decel = (brake+rolling-copysign(1., v)*gravity)/kg
            if decel > 0:
                duration = min(DT, abs(v)/decel)
        dx = .5*(v+after)*duration
        if t >= request_at:
            most_forward = max(most_forward, s-mark, s+dx-mark)
        if i % 5 == 0 or (events and abs(events[-1]['t_s']-t)<1e-7):
            samples.append([round(t, 3), round(travel*s, 5), round(heading*v, 5),
                            round(heading*target, 5), phase, round(recovered, 6),
                            round(dissipated, 6)])
        work = abs(dx)/3600
        regained = min(room, regen*work*m['regen_eff'])
        recovered += regained
        room -= regained
        dissipated += max(0., brake*work-regained) + max(0., -drive*dx/3600)
        consumed += max(0., drive*dx/3600)/m['drive_eff']
        overhead += (m['overhead_w'] + c['aux_w'])*DT/3600 if power else 0.
        s, v = s+dx, after
        end_time = t+DT
        max_v = max(max_v, abs(v))
        if phase == 'approach' and v <= 0.:
            # A heavy load on an icy incline can stall before a stop is even
            # requested. Never count a roll back downhill as a successful run.
            outcome = 'approach_failed'
            break
        if mark is not None and stopped is None and v == 0:
            stop_t, stopped = t+DT, s
            events.append(dict(t_s=round(stop_t, 3), action='stationary', reason=''))
        if stopped is None and t > applied_at+m['max_stop_s']:
            break
        if stopped is not None and not starting:
            drift = max(drift, abs(s-stopped))
            if drift >= m['max_drift_m']:
                outcome = 'drift'
                break
        if starting:
            rollback = max(rollback, s-start_s)
            if not power:
                outcome = 'restart_failed'
                break
            if lifting and s <= start_s-m['restart_distance_m']:
                outcome = 'returned'
                break
            if t-stop_t > m['hold_s']+3.:
                outcome = 'restart_failed'
                break
    events.append(dict(t_s=round(end_time, 4), action=outcome, reason=fault))
    samples.append([round(end_time, 4), round(travel*s, 5), round(heading*v, 5),
                    round(heading*target, 5), outcome, round(recovered, 6), round(dissipated, 6)])
    result = dict(outcome=outcome, mass_kg=kg, delay_s=delay, max_speed_m_s=max_v,
                  time_s=None if stop_t is None else stop_t-request_at,
                  stopping_m=None if stopped is None else stopped-mark,
                  marker_margin_m=None if mark is None else c['margin_m']-most_forward,
                  marker_crossed=None if mark is None else most_forward > c['margin_m'],
                  pack_depleted=depleted, requested_stop_s=request_at if mark is not None else None,
                  drift_m=None if stopped is None else drift,
                  rollback_m=rollback if starting else None,
                  recovered_wh=recovered, dissipated_wh=dissipated,
                  aux_wh=overhead, drive_wh=consumed, net_wh=consumed+overhead-recovered,
                  restart_end=('A' if c['end']=='B' else 'B') if starting else None,
                  trigger_x_m=None if mark is None else travel*mark,
                  stop_x_m=None if stopped is None else travel*stopped)
    return dict(result=result, assumptions=dict(m, step_s=DT, world_downhill='+X'),
                columns=['t_s','x_m','body_m_s','target_m_s','phase','recovered_wh','dissipated_wh'],
                samples=samples, events=events)
