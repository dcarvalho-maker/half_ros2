"""Quasi-static four-corner comparison with linear springs and a rigid plane."""
from math import hypot

from half_description.geometry import V20, with_arm_length


def terrain(c):
    p = with_arm_length(V20, c['arm_mm']/1000.)
    mass = 110 + c['payload_kg']
    cross = c['cross_pct']/100
    weight = mass*9.81/hypot(1, cross)
    half_track = p.track/2 + p.offset
    # Left side is downhill for a positive cross slope. The centre of mass
    # is centred horizontally. Its height affects left-to-right transfer.
    transfer = weight*cross*c['cg_height_m']/(4*half_track)
    k = c['spring_n_mm']
    rows, events = [], []
    for index in range(21):
        step = c['bump_mm']*index/20
        # A bump on AG changes the diagonal reactions by k*h/4. The other
        # three degrees of freedom are rigid-body heave, roll and pitch.
        loads = [weight/4 + side*transfer + diagonal*k*step/4
                 for side, diagonal in ((1,1),(-1,-1),(1,-1),(-1,1))]
        if min(loads) <= 0:
            events.append(dict(action='unloaded', bump_mm=step))
            break
        rows.append([step, *loads, *(load/k for load in loads)])
    stroke = 1000*(p.lift[1]-p.lift[0])
    result = dict(mass_kg=mass, wheelbase_m=p.span, track_m=2*half_track,
                  geometric_travel_mm=stroke, continuous_contact=not events,
                  grip_margin=c['grip']-abs(cross),
                  load_n=None if events else rows[-1][1:5],
                  deflection_mm=None if events else rows[-1][5:])
    return dict(result=result, assumptions=dict(base_kg=110, corner='ag',
                mode='static-linear', reference_travel_mm=200),
                columns=['bump_mm', 'ag_n', 'ad_n', 'bg_n', 'bd_n',
                         'ag_mm', 'ad_mm', 'bg_mm', 'bd_mm'],
                samples=rows, events=events)
