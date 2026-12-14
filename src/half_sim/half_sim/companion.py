"""Language-independent cues. This module has no motion output."""
from time import monotonic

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
}
ALIASES = {
    'bonjour': 'hello', 'salut': 'hello', 'ciao': 'hello', 'hola': 'hello',
    'こんにちは': 'hello', 'مرحبا': 'hello', '你好': 'hello', 'olá': 'hello',
    'merci': 'pack.joined', 'thanks': 'pack.joined', 'grazie': 'pack.joined',
    'gracias': 'pack.joined', 'شكرا': 'pack.joined', 'ありがとう': 'pack.joined',
    'boa noite': 'pack.rest', 'bonne nuit': 'pack.rest', 'good night': 'pack.rest',
}


class Companion:
    def __init__(self):
        self.until = 0.
        self.pending = 'idle'
        self.last = None
        self.sequence = 0
        self.lead = 'B'

    def hear(self, message):
        key = message.strip().casefold()
        key = ALIASES.get(key, key)
        if key in ('halted', 'blocked', 'moving', 'left', 'right'):
            return  # reserved for the simulated platform
        self.pending = key if key in CUES else 'clarify'
        self.until = monotonic() + CUES[self.pending][2]

    def state(self, status, twist):
        u, v, w = twist
        if abs(u) > .001:
            self.lead = 'B' if u > 0 else 'A'
        if status in ('halted', 'blocked', 'infeasible'):
            key = 'declined' if status == 'infeasible' else status
            self.until = 0.
        elif abs(w) > .02 or abs(v) > .02:
            sign = w if abs(w) > .02 else v * (1 if self.lead == 'B' else -1)
            key = 'left' if sign > 0 else 'right'
        elif abs(u) > .001 or status == 'aligning':
            key = 'moving'
        else:
            key = self.pending if monotonic() < self.until else 'idle'
        if key != self.last:
            self.sequence += 1
            self.last = key
        eye, sound, _ = CUES[key]
        return dict(version=1, seq=self.sequence, event=key, eyes=eye, sound=sound,
                    lead=self.lead, tail='A' if self.lead == 'B' else 'B')
