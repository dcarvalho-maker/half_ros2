"""Language-independent cues. This module has no motion output."""
from time import monotonic

from .signature import CHARACTER, document

# event -> (eye animation, sound motif, hold seconds)
CUES = {
    'idle': ('pret', '', 0),
    'hello': ('complice', 'pouic', 1.8),
    'listening': ('attentif', 'tic', 1.4),
    'understood': ('compris', 'bip_bip', 1.3),
    'accepted': ('oui', 'bip_bip', 1.4),
    'declined': ('non', 'bou_bou', 2.2),
    'clarify': ('incompris', 'hmm', 2.2),
    'confirm': ('doute', 'hmm', 2.2),
    'unexpected': ('surprise', 'ouh', 1.8),
    'left': ('vise_g', '', 1),
    'right': ('vise_d', '', 1),
    'pack.joined': ('synchro', 'ding', 2.3),
    'pack.wait': ('attentif', 'toc_toc', 3),
    'pack.reunited': ('joie', 'home', 2.8),
    'pack.rest': ('veille', 'rest', 4),
    'help': ('doute', 'toc_toc', 3),
    'learning': ('apprend', 'bilibip', 2),
    'done': ('joie', 'tadaa', 2.4),
    'effort': ('effort', 'rrr', 1.8),
    'slip': ('galere', 'hnn', 1.8),
    'blocked': ('agace', 'pff', 2),
    'low': ('energie_basse', 'hoaa', 3),
    'charging': ('recharge', 'mmmh', 3),
    'released': ('veille', 'ouf', 1.8),
    'offline': ('hors_service', 'tuuu', 3),
    'fault': ('bug', 'bzzt', 3),
    'halted': ('arret', '', 0),
    'moving': ('attentif', '', 0),
    'crouch': ('veille', '', 0),
    'stand': ('attentif', '', 0),
}
ALIASES = {
    'attends-moi': 'pack.wait', 'attends': 'pack.wait', 'wait for me': 'pack.wait',
    'on se retrouve': 'pack.reunited', 'à demain': 'pack.rest',
    'bonjour': 'hello', 'salut': 'hello', 'ciao': 'hello', 'hola': 'hello',
    'こんにちは': 'hello', 'مرحبا': 'hello', '你好': 'hello', 'olá': 'hello',
    'merci': 'pack.joined', 'thanks': 'pack.joined', 'grazie': 'pack.joined',
    'gracias': 'pack.joined', 'شكرا': 'pack.joined', 'ありがとう': 'pack.joined',
    'boa noite': 'pack.rest', 'bonne nuit': 'pack.rest', 'good night': 'pack.rest',
}


class Companion:
    def __init__(self):
        self.until = self.duration = self.began = 0.
        self.pending = 'idle'
        self.last = None
        self.sequence = 0
        self.lead = 'B'
        self.scores = {}
        self.character = ''
        self.playing = None
        self.brake_until = 0.
        self.moving = False

    def register(self, score):
        data = document(score)
        if data['version'] == CHARACTER:
            self.scores = {item['event']: item for item in data['signatures']}
            self.character = data['name']
            return 'character'
        self.scores[data['event']] = data
        return data['event']

    def clear_signature(self, event):
        self.scores.pop(event, None)
        if self.pending == event:
            self.playing = None
        self.last = None

    def hear(self, message, now=None):
        key = message.strip().casefold().rstrip('!.。 ').strip()
        key = ALIASES.get(key, key)
        if key in ('halted', 'blocked', 'moving', 'left', 'right', 'crouch', 'stand'):
            return  # reserved for the simulated platform
        self.pending = key if key in CUES else 'clarify'
        # Keep the active response intact until the next intentional cue.
        score = self.playing = self.scores.get(self.pending)
        duration = 240/score['tempo'] if score else CUES[self.pending][2]
        self.began = monotonic() if now is None else now
        self.duration = duration
        self.until = self.began + duration
        if self.last == self.pending:
            self.last = None

    def state(self, status, twist, now=None, stance=''):
        now = monotonic() if now is None else now
        u, v, w = twist
        if abs(u) > .001:
            self.lead = 'B' if u > 0 else 'A'
        moving = max(abs(u), abs(v), abs(w)) > .001 or status == 'aligning'
        if self.moving and not moving:
            self.brake_until = now + .65
        self.moving = moving
        if moving:
            # A greeting interrupted by motion cannot play after the operator
            # has stopped. A new social event can be requested at rest.
            self.until = 0.
        if status in ('halted', 'blocked', 'infeasible', 'fault'):
            key = 'declined' if status == 'infeasible' else status
            self.until = 0.
        elif stance in ('crouch','stand') and not moving:
            key = stance
            self.until = 0.
        elif abs(w) > .02 or abs(v) > .02:
            sign = w if abs(w) > .02 else v * (1 if self.lead == 'B' else -1)
            key = 'left' if sign > 0 else 'right'
        elif moving:
            key = 'moving'
        else:
            key = self.pending if now < self.until else 'idle'
        if key != self.last:
            self.sequence += 1
            self.last = key
        eye, sound, _ = CUES[key]
        state = dict(version=1, seq=self.sequence, event=key, eyes=eye, sound=sound,
                     lead=self.lead, tail='A' if self.lead == 'B' else 'B',
                     elapsed_s=max(0.,now-self.began) if key == self.pending and key != 'idle' else 0.,
                     duration_s=self.duration if key == self.pending and key != 'idle' else 0.,
                     brake=key == 'crouch' or (not moving and now < self.brake_until) or
                     status in ('blocked', 'fault', 'halted'))
        if self.character:
            state['character'] = self.character
        if self.playing and key == self.pending:
            state.update(signature=self.playing, sound='')
        return state
