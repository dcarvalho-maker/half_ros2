# Geometry and mechanical work

## Two ends, one stable frame

HALF has two ends **A** and **B**. Choosing the other leading end changes travel intent, eye placement and operator perspective. Frame names and steering signs stay fixed. The simulator uses a right-handed frame at floor level under the reference centre. X points to B, Y to G, Z up. D is opposite G. Blender coordinates convert as `(Y, −X, Z)`. Positive yaw is counterclockwise viewed from above. Reversal means negative longitudinal velocity. For a body command expressed looking toward A, rotate the translation by π and keep yaw sign. A short wheelbase or three wheels can make available maneuvers asymmetric.

## Reference profiles

Values in metres from HALF studies, rounded. Four-wheel spacing and track are measured at steering pivots. A three-wheel row gives straight axle spacing and the track of the paired wheels. The offset is lateral on four wheels and longitudinal on a single arm.

| Launch profile | Wheels | Spacing × track | Offset | Tyre Ø × width | Modeled steering | Lift in mm | Work module |
|---|---:|---|---:|---|---|---|---|
| v20 | 4 | 1.8634 × 1.146 | .174 | .755 × .283 | ±60° | −100…100 | base or cargo |
| v20b2 | 4 | 1.54 × .570 | .350 | .400 × .130 | outward 0…90° | fixed | hall base |
| v20b4 | 4 | 1.54 × .570 | .350 | .400 × .130 | outward 0…90° | fixed | sensor supports |
| v29 | 4 | 1.8634 × 1.146 | .174 | .600 × .200 | ±30° | −185…120 | cabin envelope |
| v30 | 3 | 1.100 × .770 | .385 | .400 × .130 | ±95° | −30…40 | sorted mail |
| v31 | 3 | 1.100 × .770 | .385 | .400 × .130 | ±95° | −30…40 | folding bag envelope |
| v32 | 3 | .900 × .670 | .335 | .400 × .130 | ±95° | fixed | compact mail |
| v33 | 3 | .900 × .670 | .335 | .400 × .130 | ±92° | −30…30 | single bag |
| v34 | 4 | 1.8634 × 1.146 | .174 | .755 × .283 | ±35° | −60…120 | service cart |
| long3 | 3 | 2.920 × 1.084 | 0 | .700 × .150 | ±32° | fixed | abstract long-base study |

[Source of truth](../src/half_description/half_description/geometry.py) · [URDF builder](../src/half_description/half_description/model.py)

The V20 uses separate steering and rolling axes at each corner. Its nominal wheel centre track is 1.494 m. The outward swing arms on V20B2 allow lateral travel when all four reach 90°. The V20B4 shares that chassis. V29 uses the demonstrated steering range. V34 has a reduced range. The fixed A pair on the postal family rolls freely in the reference concept. The driven B wheel rotates with the single arm. V32 removes lift, V33 restores it. The long-base study collapses an inclined fork to a planar steering axis. Its tyre width and mounts are placeholders. Compact body shapes, feet, seals, bags, tools, batteries, seats and support arms are envelopes. Sensor visibility and self-intersection are not tested by the primitive solids.

The V20 design study uses upper and lower sandwich plates, removable energy cartridges, independent suspension arms and a movable spring attachment for height and attitude. V20 shows 14 cartridge faces, V33 two. Energy, load capacity, sprung mass and fatigue are unknown to this model. The simulator uses one vertical joint instead of coupled suspension arms or roll and pitch. The nominal 60° limit enables the calculated 58.4° spin. Earlier mechanical studies showed possible motor and arm interference below that limit. Measure the actual clearance before treating it as achievable. The collision tags are partial. Zero URDF effort values stand for unspecified actuator limits. No inertias are inferred.

## Add a geometry

Create an entry in `PROFILES` using the existing family that matches the actual wheel constraints. A local experiment in a sourced workspace can generate a different chassis without editing the baseline.

```python
from dataclasses import replace
from half_description.geometry import V20
from half_description.model import model
from half_control.kinematics import Drive

sample = replace(V20, key="experiment", span=1.70, track=1.10, offset=.15)
print(Drive(sample).step((.3, 0., 0.), 0., .02))
with open("/tmp/experiment.urdf", "w") as f:
    f.write(model(sample))
```

For a release, update socket positions, lift, wheel envelopes, limits and direction tests together. Rebuild to expose the new key in launch and the console. Add a new steering family when the kinematic constraints change. The tests iterate over the registry. Regenerate the checked-in bare V20 with `python3 -m half_description.model > src/half_description/urdf/half.urdf` after a V20 change.

For a real prototype, record frame convention, unloaded and loaded contact centres, radius under load, axis offsets, steering limits across lift, backlash, mechanical stops, suspension travel, weight at each corner, tyre rating and centre of gravity. Supply provenance, uncertainty, configuration and a repeatable measurement procedure. Never infer payload rating from the number of wheels.
