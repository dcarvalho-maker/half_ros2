"""Reproducible virtual work and energy budget. No cell model or vendor protocol."""
from dataclasses import dataclass, fields
import json
from math import hypot, isfinite, pi
from pathlib import Path


FAMILIES = (1000, 1300)  # nominal Wh. Parallel groups contain one family only.
MAX_PACKS = 8


def number(x, low, high):
    return type(x) in (int, float) and low <= x <= high and isfinite(x)


@dataclass(frozen=True)
class Assumptions:
    base_kg: float
    virtual_bus_v: float
    rolling_coefficient: float
    motor_efficiency: float
    gear_efficiency: float
    reduction: float
    reference_w: float
    reference_seconds: float
    peak_w: float
    peak_trial_seconds: float
    ambient_c: float
    thermal_capacity_j_per_k: float
    cooling_w_per_k: float
    trial_stop_c: float
    electronics_w: float
    steering_w: float
    lift_w: float
    port_budget_w: float
    transfer_efficiency: float
    initial_soc: float
    low_soc: float
    reserve_soc: float

    @classmethod
    def load(cls, path):
        return cls(**json.loads(Path(path).read_text()))

    def __post_init__(self):
        if not all(number(getattr(self, f.name), 1e-6, 1e6) for f in fields(self)
                   if f.name != 'ambient_c'):
            raise ValueError('Parameters must be finite positive numbers')
        if not (number(self.ambient_c, -60, 60) and self.ambient_c < self.trial_stop_c
                and self.reference_w < self.peak_w
                and max(self.gear_efficiency, self.motor_efficiency, self.transfer_efficiency) <= 1
                and self.reserve_soc < self.low_soc < self.initial_soc <= 1):
            raise ValueError('Check efficiency, power, temperature and charge bounds')


class Bank:
    """Ideal equalization in a virtual group. A swap explicitly adds/removes Wh."""
    def __init__(self, count, family, soc):
        if (type(count) is not int or not 1 <= count <= MAX_PACKS
                or type(family) is not int or family not in FAMILIES or not number(soc, 0, 1)):
            raise ValueError('Invalid pack group')
        self.count, self.family = count, family
        self.wh = self.capacity * soc
        self.swaps = 0

    @property
    def capacity(self):
        return self.count * self.family

    @property
    def soc(self):
        return self.wh / self.capacity

    def swap(self, family, soc):
        if self.count < 2:
            raise ValueError('last_pack')
        if type(family) is not int or family != self.family:
            raise ValueError('mixed_packs')
        if not number(soc, 0, 1):
            raise ValueError('invalid_soc')
        old = self.wh
        self.wh += (soc - self.soc) * self.family
        self.swaps += 1
        return self.wh - old


class Energy:
    """Step at the applied joint speeds. Never infer electric limits from Wh."""
    def __init__(self, profile, config, count=0, family=1000):
        self.p, self.c = profile, config
        default = min(profile.packs or 4, 4)
        self.bank = Bank(default if count == 0 else count, family, config.initial_soc)
        self.grade = self.payload = 0.
        self.driven = [i for i, w in enumerate(profile.wheels)
                       if profile.family != 'trike' or w.steer]
        self.temps = [config.ambient_c] * len(self.driven)
        self.high_s = [0.] * len(self.driven)
        self.peak_s = [0.] * len(self.driven)
        self.aux_wh = 800.  # independent, finite UpperHALF reservoir
        self.peer_wh = 0.
        self.spent_wh = self.distance_m = self.upper_wh = self.added_wh = 0.
        self.speed = 0.
        self.reason = ''
        self.last = self.estimate([0.] * len(profile.joints), 0., 0., '')

    def estimate(self, rates, module_kg, load_w, task):
        """Conservative uphill resistance in either direction, at steady speed."""
        c, p = self.c, self.p
        grade = self.grade / 100
        mass = c.base_kg + module_kg + self.payload
        force = mass * 9.81 * (c.rolling_coefficient + grade) / hypot(1, grade)
        drive = []
        for j, i in enumerate(self.driven):
            wheel = p.wheels[i]
            omega = rates[i-len(p.wheels)] * c.reduction
            torque = force * p.radius / (len(self.driven)*c.reduction*c.gear_efficiency)
            shaft = abs(omega) * torque
            drive.append(dict(wheel=wheel.name, rpm=omega*30/pi,
                              shaft_nm=(torque if omega > 0 else -torque) if omega else 0.,
                              shaft_w=shaft, input_w=shaft/c.motor_efficiency))
        traction = sum(m['input_w'] for m in drive)
        joints = dict(zip(p.joints, rates))
        steer = sum(c.steering_w for k, v in joints.items() if k.endswith('_steer') and abs(v) > 1e-8)
        lift = joints.get('deck_lift', 0.)
        vertical = c.lift_w + max(0., lift)*(module_kg+self.payload)*9.81 if lift else 0.
        total = traction + steer + vertical + c.electronics_w + load_w
        return dict(motors=drive, mass_kg=mass, traction_w=traction, steering_w=steer,
                    lifting_w=vertical, base_w=c.electronics_w, upper_w=load_w,
                    requested_w=total, pack_w=total, assist_w=0., peer_w=0., task=task)

    def check(self, demand, dt):
        c = self.c
        if self.bank.soc <= c.reserve_soc + 1e-10:
            return 'reserve'
        if demand['upper_w'] > c.port_budget_w:
            return 'port_overload'
        for i, motor in enumerate(demand['motors']):
            watts = motor['shaft_w']
            if watts > c.peak_w:
                return 'peak'
            if watts > c.reference_w and self.peak_s[i]+dt > c.peak_trial_seconds:
                return 'peak_time'
            if watts >= c.reference_w and self.high_s[i]+dt > c.reference_seconds:
                return 'reference_time'
            if max(self.temps[i], self.temperature(i, motor, dt)) >= c.trial_stop_c:
                return 'temperature'
        net = demand['pack_w']
        if demand['task'] == 'extend':
            net -= min(c.port_budget_w, net, self.aux_wh*c.transfer_efficiency*3600/dt)
        if self.bank.wh - net*dt/3600 <= c.reserve_soc*self.bank.capacity:
            return 'reserve'
        return ''

    def temperature(self, i, motor, dt):
        c = self.c
        heat = motor['input_w']-motor['shaft_w']
        cooling = c.cooling_w_per_k*(self.temps[i]-c.ambient_c)
        return self.temps[i] + (heat-cooling)*dt/c.thermal_capacity_j_per_k

    def integrate(self, demand, dt, speed):
        """Settle accepted work once. External transfers use independent ledgers."""
        c = self.c
        hours = dt/3600
        if demand['task'] == 'extend':
            power = min(c.port_budget_w, demand['requested_w'], self.aux_wh*c.transfer_efficiency/hours)
            demand['assist_w'] = power
            demand['pack_w'] -= power
            self.aux_wh = max(0., self.aux_wh - power*hours/c.transfer_efficiency)
        elif demand['task'] == 'share':
            # Only draw what the 1 kWh virtual recipient can still accept.
            power = min(demand['upper_w']*c.transfer_efficiency, (1000-self.peer_wh)/hours)
            unused = demand['upper_w'] - power/c.transfer_efficiency
            for key in ('upper_w', 'requested_w', 'pack_w'):
                demand[key] -= unused
            demand['peer_w'] = power
            self.peer_wh = min(1000., self.peer_wh + power*hours)
        for i, m in enumerate(demand['motors']):
            self.temps[i] = self.temperature(i, m, dt)
            self.high_s[i] = self.high_s[i]+dt if m['shaft_w'] >= c.reference_w else 0.
            self.peak_s[i] = self.peak_s[i]+dt if m['shaft_w'] > c.reference_w else 0.
        # With the traction bus isolated at reserve, telemetry runs out of band.
        if self.bank.soc <= c.reserve_soc+1e-10:
            demand['base_w'] = demand['requested_w'] = demand['pack_w'] = 0.
        draw = min(max(0., self.bank.wh - self.bank.capacity*c.reserve_soc),
                   demand['pack_w']*hours)
        demand['pack_w'] = draw / hours
        self.bank.wh -= draw
        self.spent_wh += draw
        self.upper_wh += demand['upper_w']*hours
        self.speed = speed
        self.distance_m += speed*dt
        self.last = demand

    def state(self):
        b, c = self.bank, self.c
        motors = [dict(m, temperature_c=self.temps[i], reference_s=self.high_s[i],
                       peak_s=self.peak_s[i]) for i, m in enumerate(self.last['motors'])]
        # Instantaneous constant-load extrapolation, never a certified range.
        available = max(0., b.wh - c.reserve_soc*b.capacity)
        km = None
        if self.speed > .02 and self.last['pack_w'] > 0 and not self.last['assist_w']:
            km = 3.6 * self.speed * available / self.last['pack_w']
        return dict(self.last, motors=motors, count=b.count, family_wh=b.family, range_km=km,
                    virtual_bus_v=c.virtual_bus_v, current_a=-self.last['pack_w']/c.virtual_bus_v,
                    capacity_wh=b.capacity, remaining_wh=b.wh, soc=b.soc, low=b.soc <= c.low_soc,
                    swaps=b.swaps, added_wh=self.added_wh, spent_wh=self.spent_wh,
                    upper_wh=self.upper_wh, aux_wh=self.aux_wh, peer_wh=self.peer_wh,
                    distance_m=self.distance_m, grade_pct=self.grade, payload_kg=self.payload,
                    reduction=c.reduction, reference_w=c.reference_w, peak_w=c.peak_w,
                    port_budget_w=c.port_budget_w, reserve_soc=c.reserve_soc, fault=self.reason)
