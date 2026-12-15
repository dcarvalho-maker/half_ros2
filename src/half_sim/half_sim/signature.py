"""The artist-facing contract. No commands, audio uploads or executable fields."""
import json
from .posture import STYLES

SOCIAL = ('hello', 'pack.wait', 'pack.reunited', 'pack.rest', 'done')
FORMAT = 'half.signature/1'
GESTURE_FORMAT = 'half.signature/2'
CHARACTER = 'half.character/1'
MAX_DOCUMENT = 16384


def bounded_int(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def check_name(name):
    if type(name) is not str or not 1 <= len(name) <= 36 or not name.isprintable() or not name.strip():
        raise ValueError('Invalid name')


def validate(score):
    if type(score) is not dict:
        raise ValueError('Invalid signature')
    keys = {'version', 'event', 'name', 'frames', 'notes', 'tempo', 'wave'}
    if score.get('version') == GESTURE_FORMAT:
        keys.add('gesture')
        if score.get('gesture') not in STYLES:
            raise ValueError('Unknown visual gesture')
    elif score.get('version') != FORMAT:
        raise ValueError('Unknown signature version')
    if (score.keys() != keys or score['event'] not in SOCIAL or
            score['wave'] not in ('sine', 'triangle') or
            not bounded_int(score['tempo'], 60, 160)):
        raise ValueError('Invalid signature')
    check_name(score['name'])
    frames = score['frames']
    if (type(frames) is not list or len(frames) != 4 or
            any(type(frame) is not list or len(frame) != 24 or
                any(not bounded_int(row, 0, 4095) for row in frame) for frame in frames)):
        raise ValueError('Expected four pairs of 12x12 eyes')
    notes = score['notes']
    if (type(notes) is not list or len(notes) != 8 or
            any(not bounded_int(n, 0, 0) and not bounded_int(n, 48, 84) for n in notes)):
        raise ValueError('Expected eight MIDI notes or rests')
    return dict(score, frames=[frame[:] for frame in frames], notes=notes[:])


def document(obj):
    """Validate the entire character before an existing response can change."""
    if type(obj) is not dict or obj.get('version') != CHARACTER:
        return validate(obj)
    if obj.keys() != {'version', 'name', 'signatures'}:
        raise ValueError('Invalid character')
    check_name(obj['name'])
    items = obj['signatures']
    if type(items) is not list or len(items) != len(SOCIAL):
        raise ValueError('Expected five responses')
    scores = [validate(s) for s in items]
    if {s['event'] for s in scores} != set(SOCIAL):
        raise ValueError('Expected each social event once')
    return dict(obj, signatures=scores)


def from_json(text):
    if (not isinstance(text, str) or len(text) > MAX_DOCUMENT or
            len(text.encode('utf-8')) > MAX_DOCUMENT):
        raise ValueError('Signature too large')
    data = document(json.loads(text))
    if data['version'] != CHARACTER and len(text) > 4096:
        raise ValueError('Signature too large')
    return data
