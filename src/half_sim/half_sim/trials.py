"""Bounded, deterministic experiments. No clock, network or actuator dependencies."""
from math import isfinite

from .ramp import ramp
from .proximity import approach_trial
from .terrain import terrain
from .warehouse import warehouse

VERSION = 'half.trial/1'
MODELS = {'ramp': ramp, 'warehouse': warehouse, 'terrain': terrain,
          'approach': approach_trial}
# A triple of numbers defines default, min and max. Strings are enumerated.
FIELDS = {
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
                     fault=('none','laser','obstacle','frozen')),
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
        if not good:
            raise ValueError('Invalid '+key)
        values[key] = value
    return values


def evaluate(request):
    if (not isinstance(request, dict) or set(request) != {'version','case','inputs'}
            or request['version'] != VERSION):
        raise ValueError('Expected half.trial/1, case, inputs')
    name = request['case']
    c = parameters(name, request['inputs'])
    data = MODELS[name](c)
    return dict(version=VERSION, model_version='0.3.0', scope='simulation-only',
                case=name, profile=c.get('profile','v20'), inputs=c, **data)
