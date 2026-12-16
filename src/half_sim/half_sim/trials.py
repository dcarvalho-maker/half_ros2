"""Bounded, deterministic experiments. No clock, network or actuator dependencies."""
from math import isfinite

from .ramp import ramp
from .balance import balance
from .wall_trial import MODULES, SURFACES, approach_trial
from .terrain import terrain
from .warehouse import warehouse

VERSION = 'half.trial/1'
MODELS = {'ramp': ramp, 'warehouse': warehouse, 'terrain': terrain,
          'approach': approach_trial, 'balance': balance}
# A triple of numbers defines default, min and max. Strings are enumerated.
FIELDS = {
    'balance': dict(module=MODULES[1:], payload_kg=(0,0,500), grade_pct=(8,-25,25),
                    cross_pct=(12,-25,25), correction_pct=(100,0,100),
                    ride_mm=(0,-100,100), offset_b_mm=(0,-900,900),
                    offset_g_mm=(0,-450,450), height_pct=(50,0,100),
                    base_cg_mm=(400,200,600), grip=(.65,.02,1.)),
    'ramp': dict(end=('B','A'), direction=('down','up'), grade_pct=(10,0,30),
                 payload_kg=(90,0,1000), speed_m_s=(1.,.2,2.5), grip=(.65,.02,1.),
                 soc_pct=(80,0,100), regen=True, hold_n=(640,0,3000),
                 margin_m=(1.,.1,5), assist=True, restart=True, aux_w=(0,0,500),
                 fault=('none','power','radio','laser')),
    'warehouse': dict(profile=('v20b4','v20b2'), turn=('left','right'),
                      obstacle=('wall','rack'), width_m=(2.4,1.,5.),
                      pitch_m=(2.,.75,5.), beam_m=(.95,.2,3.),
                      load_width_m=(1.,.4,2.5), load_length_m=(1.84,.4,3.),
                      load_height_m=(0.,0.,2.), shift_m=(0.,-.6,.6)),
    'approach': dict(end=('B','A'), target_m=(2.2,2.1,5.5),
                     fault=('none','laser','obstacle','frozen','spike'),
                     module=MODULES, payload_kg=(0,0,500), lift_mm=(60,-100,100),
                     extra_height_mm=(0,0,1000),
                     drive=('inertia','ideal'), surface=tuple(SURFACES),
                     angle_deg=(0,-35,35), seed=(42,0,999999),
                     noise_mm=(0,0,50), common_mm=(0,0,50), bias_mm=(0,-100,100),
                     lag_ms=(0,0,500), loss_pct=(0,0,100)),
    'terrain': dict(arm_mm=(330.304,240,480), payload_kg=(90,0,1000),
                    cross_pct=(5,-25,25), bump_mm=(12,0,120),
                    spring_n_mm=(25.,5.,100.), cg_height_m=(.65,.2,2.),
                    grip=(.65,.02,1.)),
}


def parameters(name, supplied):
    if not isinstance(name, str) or name not in MODELS or not isinstance(supplied, dict):
        raise ValueError('Unknown experiment')
    fields = FIELDS[name]
    if supplied.keys() - fields.keys():
        raise ValueError('Unknown field')
    values = {}
    for key, opts in fields.items():
        if type(opts) is bool:
            value = supplied.get(key, opts)
            good = type(value) is bool
        else:
            value = supplied.get(key, opts[0])
            if isinstance(opts[0], str):
                good = type(value) is str and value in opts
            else:
                good = (type(value) in (int, float) and opts[1] <= value <= opts[2]
                        and isfinite(value))
        if not good or (key == 'seed' and type(value) is not int):
            raise ValueError('Invalid '+key)
        values[key] = value
    if name == 'approach' and values['module']=='bare' and values['extra_height_mm']:
        raise ValueError('Added height requires a module envelope')
    return values


def evaluate(request):
    if (not isinstance(request, dict) or set(request) != {'version','case','inputs'}
            or request['version'] != VERSION):
        raise ValueError('Expected half.trial/1, case, inputs')
    name = request['case']
    c = parameters(name, request['inputs'])
    data = MODELS[name](c)
    return dict(version=VERSION, model_version='0.4.0', scope='simulation-only',
                case=name, profile=c.get('profile','v20'), inputs=c, **data)
