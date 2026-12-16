# What changes when HALF picks up a module?

[Balance](https://www.halfplatform.com/ros2/lab?model=v20&workshop=balance) · [Wall approach](https://www.halfplatform.com/ros2/lab?model=v20&workshop=approach) · [Guide français](FR.md) · [ROS interfaces](CONTROL.md)

A chilled box changes the mass on the wheels. It can also move the centre of gravity, change the envelope and obstruct a sensor. The two experiments below use a V20 and the [same module catalogue](../src/half_description/modules). They are isolated, repeatable calculations. They publish no vehicle commands.

## Reproduce a trial

Build and source the [ROS 2 workspace](../README.md#first-drive-on-ubuntu-2404) and run the following commands at its root. On Apple Silicon prefix each line with `pixi run bash scripts/overlay.sh`.

```bash
ros2 run half_sim replay < examples/balance.json
ros2 run half_sim replay < examples/spike.json
python3 scripts/wall_series.py --runs 1000 > paired.csv
```

The same inputs can be exported from the workshops. Keep the request, kit version, browser or ROS environment and seed with a report. The [schema](../src/half_sim/half_sim/trials.py) rejects unknown keys and non-finite values. Old `half.trial/1` requests are accepted. Replaying with this release uses the current model. Pin the original release to reproduce an earlier algorithm.

## From bay to ground

1. **Base.** The base has an assumed mass of 110 kg and a centre 400 mm above level ground at zero lift. Positive longitudinal offsets point towards B, positive transverse offsets towards G. The corner names use A and B for the ends and G and D for the sides.
2. **Pickup.** The assumed load share rises linearly from zero at first support (+33.9 mm lift) to one at +60 mm. The cold module adds 65 kg. At full lift the centre reaches about 709 mm. At zero travel lift on level ground it returns to about 649 mm. Lowering the module reverses the transfer in the lab.
3. **Slope.** Positive percentages mean downhill towards B and G respectively. The model rotates the two mass centres about the seat plane and forms their mass-weighted average. It projects gravity through that centre to the ground. For grades `p` and `q` expressed as fractions, the projection is `(x + z p, y + z q)` in terrain coordinates.
4. **Correction.** Level the deck or try a partial correction. Each corner is limited to ±100 mm around the nominal zero. The display reports residual tilt and travel limits. Moving the load sideways can unload a cone even when the four wheels still carry weight.

[The calculation](../src/half_sim/half_sim/balance.py) assumes a rigid frame on four equally compliant supports. It solves for the normal force and both first moments, taking reactions affine in the support coordinates. Static equilibrium alone would leave one of four individual reactions undetermined. Wheels carry the combined mass. Cones carry only the transferred upper load, resolved in the seat frame. Do not add the two totals. A dash means a positive four-contact solution is unavailable. A grip warning compares the resultant grade with the assumed friction coefficient.

| Cold box, centred, 8% grade, 12% cross slope | Before correction | After correction |
|---|---:|---:|
| Residual deck tilt | 8.2° | 0.0° |
| Difference between highest and lowest wheel reaction | 136 N | 113 N |
| Difference between highest and lowest cone reaction | 89 N | 0 N |

The centre is assumed halfway up the load envelope, above the tray and its support. Change this height or offset it in the study. The extra payload in this study rides with the module. The independent payload setting in the drive lab is carried by the base. The level-ground live estimate follows the simulated docking state. The slope sequence is a separate illustration of static states. It assumes independent corner adjustment. The actual simulation still commands one common lift. No dynamic load transfer, tyre deformation, physical contact measurement or active levelling loop is modelled.

## An arrival that happened too soon

The [20 mm example](../examples/spike.json) has an ideal drive, a 2.200 m target and a ±25 mm band. At 7.40 s a single short centre ray reports about 2.223 m. The single-ray controller calls that arrival. The simulated wall is still **2.243 m** from the sensor. The sector controller continues and confirms arrival near **2.209 m**. The reference is the scanner origin. The report gives body clearance separately.

The [live ROS node](../src/half_sim/half_sim/approach.py) and the [isolated trial](../src/half_sim/half_sim/wall_trial.py) share a [wall fit](../src/half_sim/half_sim/wall.py).

- Select seven distinct rays at one-degree intervals around the chosen end. Require at least five usable returns spanning both sides of the axis.
- Fit `x = d + s y` using median pairwise slopes and the median intercept. Keep a check on the nearest intercept. A return over 60 mm nearer than the fit, a slope magnitude above one, or a plane too close ends the approach.
- Request zero speed at the target plus 10 mm. Require three new, ordered, in-band scans acquired after the request while stationary. ROS uses fresh ideal odometry. The trial uses the simulated speed at acquisition. A failed check stops the attempt.
- At 350 ms without a fresh usable measurement, stop. Duplicate and out-of-order scans cannot refresh the observation. A new measurement alone never restarts a terminated mission.

Inspect `result.result`, `result.truth_m`, `result.false_arrival` and `reference` together. An `arrived` verdict comes from the controller. The scorer alone knows the true wall. `unconfirmed` means the stop could not be verified. `insufficient` means too few suitable rays. `stale_scan` means expired data. `frozen` marks a simulated frozen producer. A timeout, interrupted signal or close object requires investigation and a new run.

### What was injected

The ROS `/scan` publisher remains an ideal 360° room at about 10 Hz. The separate study advances every 20 ms and generates scans every 100 ms. Choose `drive=ideal` for the original velocity response or `drive=inertia` for an illustrative 180 N force limit applied to the combined mass. A missing module mass blocks the inertial estimate. A module envelope reaching the virtual 1.65 m scan plane yields `occluded`. Positive vertical clearance alone cannot establish coverage.

| Synthetic preset | Independent σ | Shared σ per scan | Drop per ray | One longer echo per scan |
|---|---:|---:|---:|---:|
| Ideal | 0 mm | 0 mm | 0 | 0 |
| Matte | 5 mm | 1 mm | 0.2% | 0 |
| Dark | 12 mm | 4 mm | 3.5% | 0 |
| Gloss | 8 mm | 6 mm | 1.5% | 5% |

These are deliberate stress inputs. The extra noise controls add to the preset standard deviations. Bias applies to every return. A secondary echo adds 250 mm to a randomly chosen ray. The extra drop probability applies independently. Lag is evaluated on the 20 ms time grid. Use the same seed for a paired comparison. The isolated obstacle case keeps a single visible 0.90 m return.

### Paired check

Each row uses 1,000 synthetic seeds, 0 through 999, an ideal drive and a perpendicular wall. Each triplet counts arrivals inside tolerance, arrivals outside tolerance and other stops, in that order.

| Perturbation | Single ray | Seven rays and confirmation |
|---|---:|---:|
| Independent noise, σ 10 mm | 236 / 764 / 0 | 968 / 0 / 32 |
| Shared noise, σ 10 mm | 241 / 759 / 0 | 466 / 7 / 527 |
| Constant bias, +60 mm | 0 / 1,000 / 0 | 0 / 1,000 / 0 |

A shared error survives spatial filtering. The independent-noise result cannot be used as a reliability estimate. [The script](../scripts/wall_series.py) also runs the cold module with latency, an oblique wall and the illustrative surface presets.

## An independent optical experiment

[HELIOS++ 2.2.2](https://github.com/3dgeo-heidelberg/helios/tree/v2.2.2) runs separately. No HELIOS++ executable, scanner definition or ROS driver is included in the kit. The [bench](../examples/lidar/bench.py) generates a diffuse panel using [helios_reflectance](https://github.com/3dgeo-heidelberg/helios/wiki/Scene) and uses the [scanner presets](https://github.com/3dgeo-heidelberg/helios/blob/v2.2.2/python/pyhelios/data/scanners_tls.xml) for a VLP-16 and a Livox Mid-40.

Install the `helios=2.2.2` package from conda-forge in a separate environment with Python 3.12. With its CLI on the path, run from the repository root. The first command regenerates the [24-row CSV](../examples/lidar/surfaces.csv). The second refreshes the read-only browser table.

```bash
python examples/lidar/bench.py
python examples/lidar/table.py
```

The matrix crosses two virtual scanners, 2.2 and 5 m, 0° and 30°, and diffuse reflectance of 10%, 50% and 90%. Each stationary leg lasts 0.1 s with seed 42. The script counts all hits and measures the median intensity and axial residuals in a 480 × 480 mm central window. The 95th percentile uses the absolute axial residual. The sensor presets have different sampling patterns.

At fixed scanner, geometry and seed, changing reflectance from 10% to 90% multiplied median intensity by nine. Hit counts and axial residuals stayed unchanged. This experiment does not calibrate the synthetic presets above or establish a preferred scanner. Glass, specular multipath and real detection thresholds need additional evidence.

## What to measure next

Keep raw, time-stamped scans, independent reference distances and actual stop positions for each sensor, mounting position, surface, angle and speed. Repeat with different loads and lighting. Record missing returns, inter-ray correlation, common bias, latency and braking travel. Weigh the assembled vehicle at each support and measure the module centre at known lift heights. Compare a held-out set with the predicted error and load ranges before changing any assumptions. [NIST TN 1695](https://www.nist.gov/publications/characterization-range-performance-3d-imaging-system-nist-tn-1695) provides useful context for range-performance testing.
