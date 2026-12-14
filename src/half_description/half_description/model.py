"""Generate a portable URDF in SI units. No CAD or vendor meshes required."""
import json
import re
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
from xml.etree import ElementTree as ET

from .geometry import LIFT_RATE, STEER_RATE, V20

COLORS = dict(
    carbon='0.14 0.16 0.18', black='0.055 0.068 0.080', tire='0.095 0.11 0.12',
    gold='0.80 0.58 0.25', alloy='0.58 0.63 0.65', steel='0.26 0.31 0.34',
    white='0.90 0.98 1', red='0.99 0.19 0.11', teal='0.13 0.62 0.56',
)
ZERO = (0, 0, 0)


def numbers(values):
    return ' '.join(f'{v:.9g}' for v in values)


def shape(link, dims, xyz, color=None, rpy=ZERO):
    item = ET.SubElement(link, 'visual' if color else 'collision')
    ET.SubElement(item, 'origin', xyz=numbers(xyz), rpy=numbers(rpy))
    geo = ET.SubElement(item, 'geometry')
    if isinstance(dims, dict):
        ET.SubElement(geo, 'mesh', **dims)
    elif len(dims) == 3:
        ET.SubElement(geo, 'box', size=numbers(dims))
    else:
        ET.SubElement(geo, 'cylinder', radius=str(dims[0]), length=str(dims[1]))
    if color:
        ET.SubElement(item, 'material', name=color)


def attach(root, parent, child, xyz, name=None, axis=None, limit=None, speed=0):
    link = ET.SubElement(root, 'link', name=child)
    kind = 'fixed' if not axis else ('continuous' if limit is None else
                                     'prismatic' if name == 'deck_lift' else 'revolute')
    joint = ET.SubElement(root, 'joint', name=name or child + '_joint', type=kind)
    ET.SubElement(joint, 'parent', link=parent)
    ET.SubElement(joint, 'child', link=child)
    ET.SubElement(joint, 'origin', xyz=numbers(xyz))
    if axis:
        ET.SubElement(joint, 'axis', xyz=numbers(axis))
        bounds = {} if limit is None else dict(lower=str(limit[0]), upper=str(limit[1]))
        ET.SubElement(joint, 'limit', effort='0', velocity=str(speed), **bounds)
    return link


def read_module(path):
    data = json.loads(Path(path).read_text())
    if (not isinstance(data, dict) or data.get('interface') != 'half-v20-4-point'
            or type(data.get('revision')) is not int or data['revision'] != 1
            or data.get('qualification') != 'simulation-only'
            or not isinstance(data.get('id'), str)
            or not re.fullmatch('[a-z][a-z0-9_]{0,31}', data['id'])):
        raise ValueError('Unsupported UpperHALF interface')
    tray, load = data.get('tray_m'), data.get('load_envelope_m')
    if not all(isinstance(d, list) and len(d) == 3 for d in (tray, load)):
        raise ValueError('Expected two vectors of three dimensions')
    for dims, bounds in ((tray, (2.2, 1.1, 0.1)), (load, (tray[0], tray[1], 1.5))):
        if not all(type(d) in (float, int) and 0 < d <= b for d, b in zip(dims, bounds)):
            raise ValueError('Module exceeds this example envelope')
    if tray[0] < 1.65 or tray[1] < 0.68:
        raise ValueError('Tray must span all four feet')
    if data.get('mass_kg') is not None and (type(data['mass_kg']) not in (int, float)
                                            or not 0 <= data['mass_kg'] <= 2000):
        raise ValueError('Invalid module mass')
    if not isinstance(data.get('title', ''), str) or len(data.get('title', '')) > 64:
        raise ValueError('Invalid module title')
    caps = data.get('capabilities', ['carry'])
    if (not isinstance(caps, list) or len(caps) != 1 or not isinstance(caps[0], str)
            or not re.fullmatch('[a-z][a-z0-9_]{0,31}', caps[0])):
        raise ValueError('Declare one simulated capability')
    data['capabilities'] = caps
    if caps == ['carry']:
        if data.get('data_protocol') is not None or any(
                data.get(k) is not None for k in ('power_w', 'standby_w')):
            raise ValueError('Passive trays cannot request data or power')
    elif (data.get('data_protocol') != 'half.sim/1'
          or any(type(data.get(k)) not in (int, float) for k in ('power_w', 'standby_w'))
          or not 0 <= data['standby_w'] <= data['power_w'] <= 10000):
        raise ValueError('Specify the virtual protocol and a finite power budget')
    return data


def upper(root, p, module):
    attach(root, 'deck', 'upper_mount', (0, 0, p.seat_z))
    for i, (x, y) in enumerate(p.mounts):
        point = attach(root, 'upper_mount', 'socket_' + str(i), (x, y, 0))
        shape(point, (.066, .017), (0, 0, -.0085), 'alloy')
        shape(point, (.028, .002), (0, 0, 0), 'black')
    if module is None:
        add_envelope(root, p)
        return
    if p.key != 'v20':
        raise ValueError('The cargo example requires the V20 module interface')
    tray = attach(root, 'upper_mount', 'upper_tray', (0, 0, .172))
    for x, y in p.mounts:
        shape(tray, (.05, .15), (x, y, -.075), 'alloy')
        shape(tray, (.055, .022), (x, y, -.161), 'black')
        shape(tray, (.0275, .070), (x, y, -.207), 'steel')
    plate, load = module['tray_m'], module['load_envelope_m']
    for color in ('gold', None):
        shape(tray, plate, (0, 0, plate[2]/2), color)
    cargo = attach(root, 'upper_tray', 'upper_load', (0, 0, plate[2]))
    shape(cargo, load, (0, 0, load[2]/2))
    payload(cargo, module['capabilities'][0], *load)


def payload(link, action, x, y, h):
    """Illustrative task envelopes, authored once for URDF, RViz and the console."""
    if action == 'survey':
        shape(link, (.13, h*.76), (0, 0, h*.38), 'steel')
        for z, color in ((.8, 'black'), (.87, 'teal'), (.94, 'alloy')):
            shape(link, (.21, h*.07), (0, 0, h*z), color)
    elif action == 'unload':
        shape(link, (x, y, .045), (0, 0, .0225), 'alloy')
        for side in (-1, 1):
            shape(link, (x, .045, h), (0, side*(y-.045)/2, h/2), 'steel')
            shape(link, (.045, y, h), (side*(x-.045)/2, 0, h/2), 'teal')
    elif action in ('deliver', 'inventory'):
        shape(link, (x, y-.04, h), (0, 0, h/2), 'black')
        cols, rows = (3, 2) if action == 'deliver' else (2, 6)
        for side in (-1, 1):
            for i in range(cols):
                cx = x*((i+.5)/cols-.5)
                for j in range(rows):
                    cz = h*(j+.5)/rows
                    shape(link, (x/cols-.018, .02, h/rows-.012),
                          (cx, side*(y-.02)/2, cz), 'teal' if rows == 2 else 'steel')
                    shape(link, (x/cols*.38, .01, .014),
                          (cx, side*y/2, cz+.2*h/rows), 'alloy')
    elif action in ('share', 'extend'):
        for i in range(6):
            cx = x*((i+.5)/6-.5)
            shape(link, (x/6-.02, y, h), (cx, 0, h/2), 'steel')
            shape(link, (x/6-.04, y*.7, .016), (cx, 0, h), 'teal' if action == 'extend' else 'gold')
    else:
        shape(link, (x, y, h), (0, 0, h/2), 'white' if action == 'cool' else 'steel')
        for sign in (-1, 1):
            shape(link, (.04, y+.005, h+.005), (sign*x*.32, 0, h/2), 'teal')
        if action == 'cool':
            for i in range(6):
                shape(link, (.012, y*.52, .032), (x/2, 0, h*(.25+i*.1)), 'steel')


def add_envelope(root, p):
    if p.upper == 'none':
        return
    link = attach(root, 'upper_mount', 'upper_'+p.upper, ZERO)
    height = {'sensors': .14, 'tools': .21, 'cabin': .215}.get(p.upper, .175)
    for x, y in p.mounts:
        shape(link, (.04, height), (x, y, height/2), 'steel')
    if p.upper == 'sensors':
        for s in (-1, 1):
            shape(link, (.08, 1.34, .05), (s*.77, 0, .16), 'steel')
            shape(link, (.06, .08), (s*.77, s*.55, .22), 'teal')
        return
    if p.upper in ('bag', 'big_bag', 'mail'):
        compact = p.span < 1
        length, width = (.90, .78) if compact else (1.11, .87)
        x = -.10
        shape(link, (length, width, .032), (x, 0, .19), 'alloy')
        rows, cols = (3, 2) if p.upper == 'mail' else (1, 1)
        size = {'bag': (.8, .67, .46), 'big_bag': (.80, .60, .66),
                'mail': (.28 if compact else .30, .25 if compact else .28, .46)}[p.upper]
        for i in range(rows):
            for j in range(cols):
                shape(link, size, (x+(i-(rows-1)/2)*(size[0]+.012),
                      (j-(cols-1)/2)*(size[1]+.012), .212+size[2]/2), 'teal')
        shape(link, (length, width, .023), (x, 0, .222+size[2]), 'gold')
    elif p.upper == 'tools':
        shape(link, (2.04, .89, .64), (0, 0, .53), 'steel')
        for s in (-1, 1):
            for k in range(5):
                shape(link, (.36, .025, .48), ((k-2)*.395, s*.45, .54), 'carbon')
                shape(link, (.22, .04, .025), ((k-2)*.395, s*.47, .71), 'gold')
    elif p.upper == 'cabin':
        shape(link, (2.398, 1.599, .09), (0, 0, 1.64), 'alloy')
        for x in (-1.13, 1.13):
            for y in (-.72, .72):
                shape(link, (.085, .085, 1.36), (x, y, .94), 'steel')
                shape(link, (.39, .44, .44), (x*.62, y*.58, .48), 'teal')
        shape(link, (2.398, 1.599, .07), (0, 0, .25), 'alloy')


def bar(link, start, end, width, height, paint='alloy'):
    dx, dy, dz = (b-a for a, b in zip(start, end))
    reach = hypot(dx, dy)
    shape(link, (hypot(reach, dz), width, height),
          tuple((a+b)/2 for a, b in zip(start, end)), paint,
          (0, -atan2(dz, reach), atan2(dy, dx)))


def fork(link, start, end):
    # Route around the tyre, following the 102 mm lateral jog of the postal arm.
    x, y, z = start
    path = [start, (x+.12, y, z), (x+.19, y-.102, z),
            (end[0], y-.102, end[2]), end]
    for a, b in zip(path, path[1:]):
        bar(link, a, b, .05, .08)


def suspension(root, parent, p, i):
    arm, prefix = p.arm(i), p.wheels[i].name
    lo, hi = (arm.angle(h) for h in p.lift)
    link = attach(root, parent, prefix+'_arm', arm.origin, prefix+'_suspension',
                  arm.axis, (lo, hi), 1.)
    end = arm.delta
    if p.family == 'steer4':
        bar(link, ZERO, end, .120, .060)
        shape(link, (.048, .103), ZERO, 'gold')
        # Ideal return link. URDF is a tree, so the far pin is a visual closure.
        x, y, z = arm.origin
        lower = attach(root, parent, prefix+'_return', (x, y, z-.0575), prefix+'_parallel',
                       arm.axis, (lo, hi), 1.)
        joint = root.find(f"joint[@name='{prefix}_parallel']")
        ET.SubElement(joint, 'mimic', joint=prefix+'_suspension', multiplier='1', offset='0')
        bar(lower, ZERO, end, .025, .022, 'gold')
        for pin in (ZERO, end):
            shape(lower, (.016, .029), pin, 'steel')
    elif i == 2:
        fork(link, (-.124, 0, -.012), end)
    else:
        bar(link, ZERO, end, .070, .090)
    level = attach(root, prefix+'_arm', prefix+'_carrier', end, prefix+'_level',
                   arm.axis, (-hi, -lo), 1.)
    shape(level, (.034, .108), ZERO, 'steel')
    return prefix+'_carrier'


def wheel_chain(root, p, i, deck):
    c = p.wheels[i]
    prefix = c.name
    parent, origin = 'deck', (c.x, c.y, p.radius)
    if p.family == 'steer4':
        parent, origin = suspension(root, parent, p, i), ZERO
    elif p.family == 'trike' and not c.steer:
        if p.arm(i):
            x, y = p.pivots[i]
            shape(deck, (.066, .124), (x, y, p.radius), 'gold')
            bar(deck, (x, y, p.radius), p.arm(i).origin, .075, .10, 'steel')
            parent, origin = suspension(root, parent, p, i), ZERO
        else:
            bar(deck, (c.x, (1 if c.y > 0 else -1)*p.deck[1]/2, p.radius),
                origin, .048, .048, 'steel')
    knuckle = attach(root, parent, prefix+'_knuckle', origin, prefix+'_steer',
                     (0, 0, 1) if c.steer else None, p.bounds(c), STEER_RATE)
    shape(knuckle, (.036, .17), ZERO, 'gold')
    offset = (c.trail, c.offset, -.0187 if p.family == 'steer4' else 0.)
    parent = prefix+'_knuckle'
    if c.trail and p.arm(i):
        parent, offset = suspension(root, parent, p, i), ZERO
    elif c.trail:
        fork(knuckle, ZERO, offset)
    elif c.offset:
        if p.family == 'swing4':
            shape(knuckle, (.092, .106), ZERO, 'steel')
            bar(knuckle, ZERO, offset, .070, .10)
        else:
            bar(knuckle, ZERO, offset, .06, .054)
    return attach(root, parent, prefix+'_wheel', offset,
                  prefix+'_roll', (0, 1, 0), speed=25)


def model(p=V20, module=None, mock=False):
    root = ET.Element('robot', name='half_'+p.key)
    for name, rgb in COLORS.items():
        ET.SubElement(ET.SubElement(root, 'material', name=name), 'color', rgba=rgb+' 1')
    ET.SubElement(root, 'link', name='base_link')
    axis = (0, 0, 1) if p.lift != (0, 0) else None
    deck = attach(root, 'base_link', 'deck', ZERO, 'deck_lift', axis, p.lift, LIFT_RATE)
    length, width, skin = p.deck
    cx = p.axle_x - p.radius + length/2 if p.family == 'trike' and p.offset else 0
    top = p.seat_z - .01704
    z = top - skin - .0875
    plate = (length, width, skin)
    if p.family == 'steer4':
        plate = dict(filename='package://half_description/meshes/v20_skin.stl',
                     scale=numbers((length/2.24, width/1.0838, skin/.04)))
        shape(deck, (length, width*.66, .175+2*skin), (cx, 0, z))
        shape(deck, (.87, width, .175+2*skin), (cx, 0, z))
    else:
        shape(deck, (length, width, .175+2*skin), (cx, 0, z))
    if p.family == 'steer4':
        # Leave the corner bays open between the skins.
        shape(deck, (length-.085, .43, .175), (cx, 0, z), 'black')
        shape(deck, (.736, width-.084, .175), (cx, 0, z), 'black')
    else:
        shape(deck, (length-.048, width-.04, .175), (cx, 0, z), 'black')
    for level in (top - skin/2, top - .175 - skin*1.5):
        shape(deck, plate, (cx, 0, level), 'carbon')
    if p.family == 'trike' and p.offset:
        shape(deck, (.32, .24, .12), (p.wheels[-1].x-.06, 0, z), 'steel')
    if p.family == 'swing4':
        shape(deck, (.82, 1.084, .255), (0, 0, z-.001), 'steel')
    for side in (-1, 1):
        for slot in range(p.packs//2):
            x = cx + (slot-(p.packs//2-1)/2)*.086
            shape(deck, (.079, .032, .153), (x, side*(width/2-.014), z), 'steel')
            shape(deck, (.053, .012, .023), (x, side*width/2, z+.02), 'gold')
        for end in (-1, 1):
            shape(deck, (.044, .08, .08), (cx+end*(length/2-.02), side*width*.15, z), 'white')
    for i, c in enumerate(p.wheels):
        wheel = wheel_chain(root, p, i, deck)
        r, w = p.radius, p.width
        for frac, inset, color in [(1, 0, None), (1, .012, 'tire'), (.79, .008, 'black'),
                                   (.54, .004, 'alloy'), (.44, .002, 'carbon'), (.21, 0, 'gold')]:
            shape(wheel, (r*frac, w-inset), ZERO, color, (pi/2, 0, 0))
        for sign in ([1, -1] if not c.y else [1 if c.y > 0 else -1]):
            for k in range(12):
                a = k*pi/6
                shape(wheel, (.27*r, .004, .06*r), (.66*r*cos(a), sign*(w/2-.003), .66*r*sin(a)),
                      'steel', (0, -a+.22, 0))
            shape(wheel, (.2*r, .003, .07*r), (.33*r, sign*(w/2-.0015), 0), 'gold')
    upper(root, p, module)
    attach(root, 'base_link', 'laser', (0, 0, 1.65))
    if mock:
        system = ET.SubElement(root, 'ros2_control', name='HalfMock', type='system')
        hw = ET.SubElement(system, 'hardware')
        ET.SubElement(hw, 'plugin').text = 'mock_components/GenericSystem'
        ET.SubElement(hw, 'param', name='calculate_dynamics').text = 'true'
        for name in p.joints:
            item = ET.SubElement(system, 'joint', name=name)
            ET.SubElement(item, 'command_interface', name='velocity' if name.endswith('_roll') else 'position')
            for state in ('position', 'velocity'):
                ET.SubElement(item, 'state_interface', name=state)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='unicode')+'\n'


if __name__ == '__main__':
    import argparse
    from .geometry import PROFILES
    parser = argparse.ArgumentParser(description='Export a HALF URDF')
    parser.add_argument('--profile', default='v20', choices=PROFILES)
    parser.add_argument('--module', type=Path)
    args = parser.parse_args()
    print(model(PROFILES[args.profile], read_module(args.module) if args.module else None), end='')
