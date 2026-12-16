"""Emit a CSV of matched trials. Each row group starts with the same seed."""
import argparse
from collections import Counter
import csv
import sys

from half_sim.trials import evaluate, VERSION


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.runs <= 10000:
        parser.error('Use 1–10000 runs')
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['scenario', 'algorithm', 'n', 'arrived_in_band',
                  'arrived_outside', 'other_stop', 'reasons'])
    for case, cfg in [
        ('independent_10', dict(drive='ideal', noise_mm=10)),
        ('common_10', dict(drive='ideal', common_mm=10)),
        ('bias_60', dict(drive='ideal', bias_mm=60)),
        ('cold_matte', dict(module='cold', surface='matte', lag_ms=40)),
        ('cold_dark_30', dict(module='cold', surface='dark', lag_ms=40, angle_deg=30)),
        ('cold_gloss_30', dict(module='cold', surface='gloss', lag_ms=40, angle_deg=30)),
    ]:
        groups = {'reference': Counter(), 'result': Counter()}
        for seed in range(args.runs):
            report = evaluate(dict(version=VERSION, case='approach', inputs=dict(cfg, seed=seed)))
            for name, counts in groups.items():
                r = report[name]
                assert not r['resumed']
                counts['outside' if r['false_arrival'] else r['result']] += 1
        for key, counts in groups.items():
            arrived, outside = counts.pop('arrived',0), counts.pop('outside',0)
            out.writerow([case, 'axial' if key=='reference' else 'sector', args.runs,
                          arrived, outside, sum(counts.values()),
                          ' '.join(f'{k}={v}' for k,v in sorted(counts.items()))])
        sys.stdout.flush()


if __name__ == '__main__':
    main()
