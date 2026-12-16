"""Isolated HELIOS++ 2.2.2 check, no ROS network or hardware input."""
import csv
import math
from pathlib import Path
from statistics import median
from subprocess import run
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SCANNERS = {
    'vlp16': 'pulseFreq_hz="18750" scanFreq_hz="0" scanAngle_deg="1" '
             'headRotatePerSec_deg="3600" headRotateStart_deg="-180" headRotateStop_deg="180"',
    'livox_mid-40': 'pulseFreq_hz="100000" headRotatePerSec_deg="0"',
}


def sample(scanner, reflectance, angle, distance, seed):
    tilt = math.tan(math.radians(angle))
    with TemporaryDirectory(dir=HERE) as tmp:
        folder = Path(tmp)
        # Positive y faces the target. Tilt around the point (0,d,1.65).
        obj = 'mtllib wall.mtl\no panel\nusemtl panel\n'
        for x, z in [(-1.5, 0), (1.5, 0), (1.5, 3.3), (-1.5, 3.3)]:
            obj += f'v {x} {distance+tilt*x} {z}\n'
        (folder/'wall.obj').write_text(obj+'f 1 2 3\nf 1 3 4\n')
        (folder/'wall.mtl').write_text(
            'newmtl panel\nKd 1.0 1.0 1.0\nKs 0.0 0.0 0.0\nNs 10\n'
            f'helios_reflectance {reflectance}\nhelios_classification 6\n')
        (folder/'scene.xml').write_text('''<?xml version="1.0"?>
<document><scene id="paroi" name="wall">
<part><filter type="objloader"><param type="string" key="filepath" value="wall.obj"/>
</filter></part></scene></document>''')
        (folder/'trial.xml').write_text(f'''<?xml version="1.0"?>
<document>
<survey name="half" scene="scene.xml#paroi" platform="data/platforms.xml#tripod"
scanner="data/scanners_tls.xml#{scanner}">
<leg maxDuration_s="0.1"><platformSettings x="0" y="0" z="0.15" onGround="false"/>
<scannerSettings active="true" {SCANNERS[scanner]}/></leg>
</survey></document>''')
        proc = run(['helios', 'trial.xml', '--seed', str(seed), '-j', '1',
                    '--kdtJobs', '1', '--rebuildScene'], cwd=folder, capture_output=True,
                   text=True, timeout=35)
        files = list(folder.rglob('*_points.xyz'))
        if proc.returncode or len(files) != 1:
            raise RuntimeError((proc.returncode, list(folder.rglob('*.*')),
                                proc.stderr[-500:], proc.stdout[-1950:]))
        points = [list(map(float, row.split()[:4])) for row in files[0].read_text().splitlines()
                  if row.strip() and not row.startswith('#')]
        patch = [(y-x*tilt-distance, i) for x, y, z, i in points
                 if abs(x) < .24 and abs(z-1.65) < .24]
        if not patch:
            raise ValueError((scanner, len(points), points[:3],proc.stdout[-1250:]))
        residual, intensity = zip(*patch)
        return dict(scanner=scanner, reflectance_pct=reflectance, angle_deg=angle,
                    range_m=distance, seed=seed, hits=len(points), patch_hits=len(patch),
                    median_intensity=median(intensity),
                    median_axial_mm=round(median(residual)*1000, 4),
                    p95_abs_axial_mm=round(sorted(map(abs, residual))[math.ceil(.95*len(patch))-1]*1000, 4))


if __name__ == '__main__':
    results = [sample(s, r, a, d, 42) for s in SCANNERS for d in (2.2, 5.)
               for a in (0, 30) for r in (10, 50, 90)]
    with (HERE/'surfaces.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=results[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
