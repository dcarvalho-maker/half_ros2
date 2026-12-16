"""Illustrative V20 load transfer. No control publishing or plant mutation."""
from math import asin, atan, cos, degrees, hypot, sin, sqrt

from half_description.geometry import V20
from .upper import LOW, SEAT, TRAVEL
from .wall_trial import profile

G = 9.81
BASE_Z = .40  # unmeasured reference lump, height at zero lift


def reactions(points, centre, force):
    """Equal compliance, rigid plate. Enforce force and both first moments."""
    if not force:
        return [0.]*4
    x0, y0 = (sum(p[j] for p in points)/4 for j in (0,1))
    rel = [(x-x0,y-y0) for x,y in points]
    xx = sum(x*x for x,y in rel)
    yy = sum(y*y for x,y in rel)
    xy = sum(x*y for x,y in rel)
    det = xx*yy-xy*xy
    if det < 1e-12:
        return None
    u,v = centre[0]-x0, centre[1]-y0
    a,b = (u*yy-v*xy)/det, (v*xx-u*xy)/det
    values = [force*(.25+a*x+b*y) for x,y in rel]
    # Four compressive supports are no longer a valid model at zero.
    return values if min(values) > 1e-8 else None


def tilt(x, y, z, ux, uy, angle):
    """Rotate z toward the uphill side about the transverse contour axis."""
    along = ux*x + uy*y
    shift = along*(cos(angle)-1)-z*sin(angle)
    return (x+ux*shift, y+uy*shift, z*cos(angle)+along*sin(angle))


def wheels(heights):
    # Straight rolling axes only. Estimate each projected arm reach
    # independently, using the V20 geometry at that corner's lift.
    points = []
    for i,h in enumerate(heights):
        w = V20.wheels_at(h)[i]
        points.append((w.x, w.y+w.offset))
    return points


def equilibrium(base, upper, upper_cg, lift, grade=0., cross=0., correction=0.,
                base_z=BASE_Z):
    """Ground-fixed axes. Positive grade descends to B, positive cross to G."""
    size = hypot(grade, cross)
    ux,uy = (grade/size,cross/size) if size else (1.,0.)
    slope = atan(size)
    required = slope*correction
    # The rigid deck rotates about its centre. Bound each pivot by its own
    # remaining travel. Heights and angles are hypothetical independent inputs.
    reach = max(abs(x*ux+y*uy) for x,y in V20.pivots)
    room = max(0., min(lift-V20.lift[0], V20.lift[1]-lift))
    actual = min(required, asin(min(1., room/reach)))
    heights = [lift+sin(actual)*(x*ux+y*uy) for x,y in V20.pivots]
    tyre_xy = wheels(heights)
    # Fixed base lump follows the deck. The frame origin is the centre of
    # the mounting plane. The module's z is relative to the seats.
    centre_z = V20.seat_z+lift
    lower = tilt(0.,0.,base_z-V20.seat_z,ux,uy,actual)
    load = tilt(*upper_cg,ux,uy,actual)
    mass = base+upper
    cx,cy,cz = [(base*l+upper*u)/mass for l,u in zip(lower,load)]
    cz += centre_z
    projection = (cx+cz*grade, cy+cz*cross)
    ground_n = mass*G*cos(slope)
    wheel_n = reactions(tyre_xy, projection, ground_n)
    # At the cones only the transferred module and its extra payload act.
    # Express gravity in the tilted seat frame before taking moments.
    gx,gy,gz = tilt(grade,cross,-1.,ux,uy,-actual)
    sx,sy,sz = upper_cg
    sockets = (sx-gx*sz/gz, sy-gy*sz/gz)
    seat_n = reactions(V20.mounts, sockets, upper*G*cos(slope-actual))
    return dict(mass_kg=mass, cg_m=[cx,cy,cz], projected_m=list(projection),
                wheel_xy_m=tyre_xy, wheel_n=wheel_n, cone_n=seat_n,
                pivot_mm=[h*1000 for h in heights], tilt_deg=degrees(actual),
                residual_deg=degrees(slope-actual), travel_limited=actual+1e-9<required,
                ground_n=ground_n, cone_total_n=upper*G*cos(slope-actual))


def live_balance(dock, energy, lift):
    """Stationary level-ground reference for the actual simulated dock phase."""
    if not dock.supported:
        return None
    if dock.fault or (dock.mounted and not all(dock.contacts+dock.locks)):
        return dict(available=False, reason='fault')
    share, upper, z = 0., 0., 0.
    if dock.mounted:
        m = dock.module
        if m.get('mass_kg') is None:
            return dict(available=False, reason='mass_unknown')
        share = 1.
        if dock.phase in ('lifting','returning'):
            share = max(0., min(1., (lift-SEAT)/(TRAVEL-SEAT)))
        elif dock.phase == 'isolating':
            share = 0.
        upper = share*m['mass_kg']
        z = .172+m['tray_m'][2]+m['load_envelope_m'][2]/2
    # The independent drive-lab payload is already on the base, not the bay.
    base = energy.c.base_kg+energy.payload
    q = equilibrium(base, upper, (0.,0.,z), lift)
    return dict(available=True, assumed=True, fraction=share, **q)


def balance(c):
    sheet = profile(c['module'], c['payload_kg'], c['ride_mm'])
    length, width, height = sheet['load_envelope_m']
    upper_cg = (c['offset_b_mm']/1000, c['offset_g_mm']/1000,
                .172+sheet['tray_m'][2]+height*c['height_pct']/100)
    if abs(upper_cg[0]) > length/2 or abs(upper_cg[1]) > width/2:
        raise ValueError('Centre outside the UpperHALF envelope')
    unknown = sheet['module_kg'] is None
    rows, events = [], []
    for i in range(45 if not unknown else 1):
        # Sequence for visual comparison only. Transfer is linear between
        # first support and full lift. Apply slope only after leaving the bay.
        share = min(1., max(0., (i-6)/10))
        incline = min(1., max(0., (i-21)/10))
        comp = min(1., max(0., (i-31)/10))*c['correction_pct']/100
        if i <= 2:
            lift = LOW*i/2
        elif i <= 6:
            lift = LOW+(SEAT-LOW)*(i-2)/4
        elif i <= 16:
            lift = SEAT+(TRAVEL-SEAT)*share
        else:
            lift = TRAVEL+(c['ride_mm']*.001-TRAVEL)*min(1.,(i-16)/5)
        phase = ('mass_unknown' if unknown else 'seating' if i<6 else
                 'lifting' if i<16 else 'loaded' if i<=21 else
                 'slope' if i<=31 else 'levelling' if i<41 else 'corrected')
        if not events or events[-1]['action']!=phase:
            events.append(dict(t_s=i/5, action=phase))
        grade, cross = (c[k]*incline/100 for k in ('grade_pct','cross_pct'))
        upper = 0. if unknown else share*(sheet['module_kg']+c['payload_kg'])
        q = equilibrium(sheet['base_kg'], upper, upper_cg, lift, grade, cross, comp,
                        c['base_cg_mm']/1000)
        q.update(t_s=i/5, phase=phase, fraction=share, grade_pct=100*grade,
                 cross_pct=100*cross, lift_mm=lift*1000, grip_margin=c['grip']-hypot(grade,cross))
        rows.append(q)
    loss = any(row['wheel_n'] is None for row in rows)
    release = any(row['cone_n'] is None for row in rows)
    warnings = [reason for reason, flag in (
        ('mass_unknown',unknown), ('wheel_unloaded',loss), ('cone_unloaded',release),
        ('slip',q['grip_margin']<0), ('limited',q['travel_limited'])) if flag]
    return dict(result=dict(result=warnings[0] if warnings else 'corrected', warnings=warnings,
                uncorrected_frame=min(31,len(rows)-1), loaded_frame=min(16,len(rows)-1)),
                assumptions=dict(model='static-equal-compliance', gravity_m_s2=G, measured=False,
                    seats_m=V20.mounts, upper_cg_from_seats_m=upper_cg,
                    seat_z_m=V20.seat_z, base_cg_m=c['base_cg_mm']/1000,
                    lift_bounds_mm=[1000*x for x in V20.lift]),
                module=sheet, columns=list(rows[0]), samples=rows, events=events)
