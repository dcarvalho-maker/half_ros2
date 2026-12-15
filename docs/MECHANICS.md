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
| v33base | 3 | .900 × .670 | .335 | .400 × .130 | ±92° | −30…30 | same geometry, bare deck for gestures |
| v34 | 4 | 1.8634 × 1.146 | .174 | .755 × .283 | ±35° | −60…120 | service cart |
| long3 | 3 | 2.920 × 1.084 | 0 | .700 × .150 | ±32° | fixed | abstract long-base study |

[Source of truth](../src/half_description/half_description/geometry.py) · [URDF builder](../src/half_description/half_description/model.py)

The V20 uses separate steering and rolling axes at each corner. Its nominal wheel centre track is 1.494 m. The outward swing arms on V20B2 allow lateral travel when all four reach 90°. The V20B4 shares that chassis. V29 uses the demonstrated steering range. V34 has a reduced range. The fixed A pair on the postal family rolls freely in the reference concept. The driven B wheel rotates with the single arm. V32 removes lift, V33 restores it. The long-base study collapses an inclined fork to a planar steering axis. Its tyre width and mounts are placeholders. Compact body shapes, feet, seals, bags, tools, batteries, seats and support arms are envelopes. Sensor visibility and self-intersection are not tested by the primitive solids.

The V20 design study uses upper and lower sandwich plates, removable energy cartridges, independent suspension arms and a movable spring attachment for height and attitude. V20 shows 14 cartridge faces, V33 two. The [energy trial](ENERGY.md) selects active packs separately. Load capacity, sprung mass and fatigue remain unverified. One height command drives the modeled arms. Body pitch and roll are still outside this model. The nominal 60° limit enables the calculated 58.4° spin. Earlier mechanical studies showed possible motor and arm interference below that limit. Measure the actual clearance before treating it as achievable. The collision tags are partial. Zero URDF effort values stand for unspecified actuator limits. No inertias are inferred.

## What the chassis shapes represent

| Family | Represented in the model | Still to establish |
| --- | --- | --- |
| 4 wheels · v20, v29, v34 | Two simplified sandwich skins, centre body, arm anchors and steering pivots. The powered exchange study uses v20. | Materials, core, structural load path, fixings, production section sizes and joint interference. |
| 4 arms · v20b2, v20b4 | Swing-arm axes, a simplified central frame and envelope. The sensing variant includes external support shapes. | Tube shapes and connections, bracket tolerances, harness routing and measured swept volume. |
| 3 wheels · v30–v33, v33base, long3 | Axles, single steering arm or fork, body and work-module envelopes. | Production chassis construction, stiffening, masses, compliant joints and wheel clearances. |

A tubular frame is a candidate way to carry loads in a future mule. A box primitive, a visible panel or an accessory rail cannot establish a production frame topology. No variant here specifies tubes, welding, laminate schedules or structural approval. Mark an assumption as measured only when you have permission to share its source, profile and uncertainty.

Try the [aisle and suspension experiments](WORKSHOP.md) to separate the swept geometry of the swing-arm base, the steering-arm lift range and the quasi-static loads at each wheel. These experiments leave the live URDF unchanged.

## Why arm length matters

The V20 deck is 1,083.8 mm across only at its centre. At the steering stations it narrows to about 694 mm. The upper and lower skins share a [sampled outline](../src/half_description/half_description/skin.py). Keep the entire installed description package when opening the URDF so the mesh resolves. This outline omits holes, surface details and manufacturing tolerances.

At neutral, each V20 upper link spans 161.7 mm longitudinally, 288 mm across and 3.12 mm upward. The horizontal projection is 330.289 mm, the pin distance about 330.304 mm. The 174 mm lateral offset from swivel to wheel centre is separate. The ideal lower link follows the upper one. A counter-rotation preserves the vertical steering axis. The return link uses URDF mimic and closes visually because URDF describes a tree. This ideal parallelogram has no joint compliance.

With neutral horizontal reach `r`, signed pin height difference `z`, and arm rotation `q` from neutral, the deck rise is `r sin(q) + z (1 − cos(q))`. The horizontal reach becomes `r cos(q) + z sin(q)`. The inverse solver preserves link length and wheel-centre height. The drive model uses projected pivots and trail at each height. It omits tyre scrub while changing height. Static ride height is intended to change by moving the spring anchorage. Dynamic travel comes from flex under load. Actuator stroke, spring curve, coupling, interference, wheel travel under load and hardware stops still need data. The simulator commands height directly.

![Inspecting the steering and suspension axes](arms.jpg)

Use **Bras** in the console to inspect the mechanism. The separate length study holds the inferred angular limits constant. An arm of 400 mm would give about 242 mm of total geometric stroke instead of 200 mm on the V20. This does not establish a safe operating range. Changing length also changes the track and wheelbase. To produce an experimental geometry in Python, use `from half_description.geometry import V20, with_arm_length` then `sample = with_arm_length(V20, .400)`. Confirm clearances separately.

V20B2 and V20B4 swing a 350 mm arm around a vertical pivot. At A, V30, V31 and V33 use a 240 mm pivot-to-wheel distance with a separate hinge 124 mm from the pivot. V32 has fixed spindles. At B, the single-sided arm bends around the wheel with a 102 mm lateral jog. Its trail is 385 or 335 mm, measured along X at neutral. Small changes of track and trail through lift follow the ideal pin geometry.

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
