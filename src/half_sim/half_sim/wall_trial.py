"""Reproducible, isolated V20 wall experiments. No scan or drive publishers."""
from collections import deque
from functools import lru_cache
from math import cos, radians, sin, tan
from pathlib import Path
from random import Random

from half_description.geometry import V20
from .energy import Assumptions
from .equipment import catalog
from .proximity import EXPIRY_S, RangeGuard
from .wall import ANGLES, BAND, CONFIRM, MIN_POINTS, NEAR_RESIDUAL, SETTLE, WallGuard

# Hypothetical perturbations, not sensor data. Independent and common sigma
# in mm, per-beam missing probability, probability of one longer return.
SURFACES = {
    'ideal': (0., 0., 0., 0.),
    'matte': (5., 1., .002, 0.),
    'dark': (12., 4., .035, 0.),
    'gloss': (8., 6., .015, .05),
}
MODULES = ('bare', 'cold', 'cargo', 'locker', 'tools', 'bin', 'survey', 'reserve', 'relay')
DT, FORCE_N = .02, 180.


@lru_cache(maxsize=1)
def _resources():
    # Fixed package paths only. Trial requests cannot designate files.
    root = Path(__file__).resolve().parents[1]
    if (root/'modules').is_dir():  # compact browser distribution
        description = simulation = root
    elif (root.parent/'half_description'/'modules').is_dir():
        description, simulation = root.parent/'half_description', root
    else:
        from ament_index_python.packages import get_package_share_path
        description = get_package_share_path('half_description')
        simulation = get_package_share_path('half_sim')
    modules, _ = catalog(description/'modules')
    return modules, Assumptions.load(simulation/'config'/'energy.json').base_kg


def profile(module, payload_kg, lift_mm, extra_height_mm=0):
    """Centred envelopes, straight wheels and a horizontal plane. No CG inferred."""
    modules, base = _resources()
    m = modules[module] if module != 'bare' else {}
    plate, load = m.get('tray_m'), m.get('load_envelope_m')
    mass = m.get('mass_kg', 0)
    total = None if mass is None else base+mass+payload_kg
    half_length = max(V20.span/2+V20.radius, V20.deck[0]/2, plate[0]/2 if m else 0.)
    half_width = max(V20.track/2+V20.offset+V20.width/2, V20.deck[1]/2,
                     plate[1]/2 if m else 0.)
    top = V20.seat_z+(lift_mm+extra_height_mm)*.001+.172+plate[2]+load[2] if m else None
    return dict(id=module, revision=m.get('revision'), base_kg=base, module_kg=mass,
                payload_kg=payload_kg, total_kg=total, power_w=m.get('power_w'),
                center_of_mass_m=m.get('center_of_mass_m'), tray_m=plate,
                load_envelope_m=load, upper_top_m=top, laser_z_m=1.65,
                vertical_gap_m=None if top is None else 1.65-top,
                coverage_verified=False, front_m=half_length, width_m=2*half_width,
                footprint_m=[2*half_length, 2*half_width],
                brake_from_07_m=None if total is None else total*.7**2/(2*FORCE_N))


def perturbation(c):
    independent, common, drop, echo = SURFACES[c['surface']]
    return dict(sigma_mm=independent+c['noise_mm'], common_mm=common+c['common_mm'],
                miss=1-(1-drop)*(1-c['loss_pct']/100.), echo=echo, bias_mm=c['bias_mm'])


def scan_fan(rng, d, slope, noise, fault):
    """Intersect seven rays with x = d + slope*y, then corrupt ranges only."""
    shared = rng.gauss(noise['bias_mm'], noise['common_mm'])
    secondary = rng.randrange(7) if rng.random() < noise['echo'] else -1
    points, axial = [], None
    for i, a in enumerate(ANGLES):
        value = d/(cos(a)-slope*sin(a))
        value += (shared+rng.gauss(0., noise['sigma_mm']))*.001
        if i == secondary:
            value += .25
        if fault == 'spike' and i == 3:
            value -= .020
        missing = rng.random() < noise['miss']
        if fault == 'obstacle' and i == 3:
            value = .90  # injected, visible single-ray return
            missing = False
        if not missing and .02 <= value <= 16.:
            points.append((a, value))
            if i == 3:
                axial = value
    return points, axial


def _run(c, sheet, noise, sector):
    guard = (WallGuard if sector else RangeGuard)(c['end'], c['target_m'])
    rng = Random(int(c['seed']))
    sign = 1 if c['end'] == 'B' else -1
    tilt = radians(c['angle_deg'])
    slope = tan(tilt)
    delay = c['lag_ms']*.001
    events, rows, queue = [], [], deque()
    x = velocity = speed = 0.
    missing = emitted = valid = 0
    first_stop = axial = None
    rays = [None]*7
    inertia = c['drive'] == 'inertia'
    if inertia and sheet['total_kg'] is None:
        guard.result = 'mass_unknown'
    elif sheet['vertical_gap_m'] is not None and sheet['vertical_gap_m'] <= 0:
        guard.result = 'occluded'
    for tick in range(1201):
        now = tick*DT
        truth = 6.-sign*x
        fault = c['fault'] if 50 <= tick < 90 else 'none'
        if tick == 370 and c['fault'] == 'spike':
            fault = 'spike'
        if tick % 5 == 0 and fault not in ('laser','frozen') and not guard.result:
            points, raw = scan_fan(rng, truth, slope, noise, fault)
            missing += 7-len(points)
            emitted += 7
            queue.append((now, points, raw, velocity == 0.))
            if fault == 'spike':
                events.append(dict(t_s=now, action='spike', raw_m=raw, truth_m=truth))
        if fault == 'frozen' and tick >= 62 and not guard.result:
            guard.result = 'frozen'
        if fault in ('laser', 'frozen') and not queue:
            rays, valid, axial = [None]*7, 0, None
        while queue and queue[0][0]+delay <= now+1e-9 and not guard.result:
            stamp, points, axial, stopped = queue.popleft()
            valid = len(points)
            by_angle = dict(points)
            rays = [by_angle.get(a) for a in ANGLES]
            if sector:
                guard.observe(now, points, now-stamp, at_rest=stopped, sequence=stamp)
            else:
                guard.accept(now, axial, now-stamp)
        if not guard.result and now >= 20.:
            guard.result = 'timeout'
        if not guard.result and guard.last is None and now >= EXPIRY_S:
            guard.result = 'stale_scan'
        speed = guard.sample(now)
        if not speed and first_stop is None and (velocity or guard.result):
            first_stop = x
            events.append(dict(t_s=now, action='stop', truth_m=truth))
        if not inertia:
            velocity = speed
        finished = guard.result and not velocity
        if tick % 5 == 0 or finished:
            age = None if guard.last is None else now-guard.last
            rows.append([now, x, velocity, guard.distance, age, guard.state(now)['result'],
                         truth, axial, valid, speed, getattr(guard, 'confirmed', 0), rays])
        if finished:
            events.append(dict(t_s=now, action=guard.result))
            break
        if inertia:
            a_dt = FORCE_N*DT/sheet['total_kg']
            next_speed = velocity + max(-a_dt, min(a_dt, speed-velocity))
            x += (velocity+next_speed)*.5*DT
            velocity = next_speed
        else:
            x += velocity*DT
    result = guard.state(now)
    error = truth-c['target_m']
    # Evaluation only. Neither the true plane nor the residual reaches the guard.
    clearance = ((truth-sheet['front_m'])*cos(tilt)-sheet['width_m']*.5*abs(sin(tilt)))
    result.update(final_x_m=x, truth_m=truth, error_mm=1000*error, clearance_m=clearance,
                  in_band=abs(error) <= BAND, false_arrival=bool(guard.result == 'arrived'
                  and abs(error) > BAND), missed_beams=missing, emitted_beams=emitted,
                  coast_m=None if first_stop is None else abs(x-first_stop))
    guard.accept(now+1., 4.)
    result['resumed'] = guard.sample(now+1.) != 0.
    return result, rows, events


def approach_trial(c):
    sheet = profile(c['module'], c['payload_kg'], c['lift_mm'], c['extra_height_mm'])
    noise = perturbation(c)
    result, rows, events = _run(c, sheet, noise, True)
    reference, _, _ = _run(c, sheet, noise, False)
    return dict(result=result, module=sheet, reference=reference,
                assumptions=dict(expiry_s=EXPIRY_S, scan_hz=10., step_s=DT, band_m=BAND,
                    settle_m=SETTLE, confirmations=CONFIRM, min_beams=MIN_POINTS,
                    nearer_m=NEAR_RESIDUAL, force_n=FORCE_N, synthetic=True, noise=noise),
                columns=['t_s','x_m','body_m_s','range_m','age_s','phase','truth_m',
                         'axial_m','valid_beams','command_m_s','confirmations','ranges_m'],
                samples=rows, events=events)
