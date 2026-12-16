# The HALF workshops

[Try the studio](https://www.halfplatform.com/ros2/studio?lang=en) · [Guide français](FR.md#les-ateliers) · [Contribute a trial or character](CONTRIBUTIONS.md)

A mule has stopped. Is it waiting for someone, asking for help or unable to move? A designer can try the first idea with a gaze, a pause and a shift of the suspension. A controls engineer can test the third one by interrupting the laser. A person watching should be able to tell them apart.

**Scope.** Version 0.4.0 is a simulator. The web lab runs the shared Python models locally in a browser worker. The ROS console connects to a local ROS 2 simulation. The studies below have no actuator publishers. Changing a brake assumption in a study leaves the manual drive, cold delivery and the energy ledger unchanged. The three-dimensional drive remains kinematic.

## Choose an experiment

| Open directly | First comparison | Save |
| --- | --- | --- |
| [Expression](https://www.halfplatform.com/ros2/studio?lang=en) | Try **Reunion** with sound, then muted. Change the gesture and compare all three bare geometries. | A signature or a character |
| [Ramp](https://www.halfplatform.com/ros2/lab?lang=en&model=v20&workshop=ramp) | Keep the downhill run and change the leading end. Repeat with a full battery. | A trial |
| [Aisle](https://www.halfplatform.com/ros2/lab?lang=en&model=v20b4&workshop=warehouse) | Compare a half-turn and a straight reverse exit. Compare the bare base and a load under the beam. | A trial |
| [Suspension](https://www.halfplatform.com/ros2/lab?lang=en&model=v20&workshop=terrain) | Compare 330.304 and 400 mm arms, then increase the bump. | A trial |
| [Balance](https://www.halfplatform.com/ros2/lab?model=v20&workshop=balance) | Pick up the cold box, compare wheel and cone loads on a slope, then level the deck. | A trial |
| [Lidar](https://www.halfplatform.com/ros2/lab?lang=en&model=v20&workshop=approach) | Compare a lost scan, a close obstacle and a frozen state with either end leading. | A trial |
| [Log](https://www.halfplatform.com/ros2/lab?lang=en&model=v20&workshop=journal) | In the lab, run a cold-box pickup and break a lock. Open the log in the same session. | A timeline |

Select **Workshops** or **Ateliers** to switch studies. **Lab** or Escape closes the workshop. Stop sends a stop request to the underlying simulation. A running lab mission may continue behind a study until stopped. Open a new lab to start with a fresh state. In the local console only the launched ROS profile can move. Choose the underlying profile separately from the study's reference geometry.

For **Expression**, try [Tempo](../examples/tempo.json) in **Character → Import all 5**. Apply all five and choose **Waiting** in Drive. Try the same file with [three wheels](https://www.halfplatform.com/ros2/studio?lang=en&model=v33base) and [four arms](https://www.halfplatform.com/ros2/studio?lang=en&model=v20b4). The [companion guide](COMPANION.md#when-half-uses-its-whole-body) covers gesture eligibility, the special **Stop !** and **Stand up** cues and the limits of the visual pose.

## A file another person can reproduce

On the five study pages, change one setting, press **Run trial** and use the slider to inspect the trace. Its playback is accelerated. Read the time axis or sample columns for simulated time. The export records the inputs, version of the model, units in the field names, assumptions, samples, events and result. Sample columns belong to that specific case. Importing an export recalculates the result from the inputs. A hand-edited result cannot affect the calculation.

The minimal request is a JSON object. Use a full stop for decimal values in JSON.

```json
{"version":"half.trial/1","case":"ramp","inputs":{"end":"B","grade_pct":10,"payload_kg":90}}
```

The [input table](../src/half_sim/half_sim/trials.py) contains the allowed fields, defaults, units, ranges and enumerations. No arbitrary file paths, scripts or driver commands are accepted. Use the same revision on both sides to compare reports. A future version may change the assumptions. Record the release or commit alongside the report. Compare floating point values with a tolerance when moving between runtimes.

After [building and sourcing the workspace](../README.md#first-drive-on-ubuntu-2404), from the repository root, replay without starting a vehicle. Replace the second input with a browser export if desired.

```bash
ros2 run half_sim replay < examples/ramp.json > /tmp/half-ramp.json
ros2 run half_sim replay < /tmp/half-ramp.json
ros2 run half_sim replay < examples/aisle.json
ros2 run half_sim replay < examples/suspension.json
ros2 run half_sim replay < examples/laser.json
ros2 run half_sim replay < examples/spike.json
ros2 run half_sim replay < examples/balance.json
```

On Apple Silicon prefix each command with `pixi run bash scripts/overlay.sh`. Replay accepts a full report or a request up to 128 KiB. The local console uses `POST /study` with the three request fields. The ROS node accepts compact requests of up to 4096 characters. In separate, sourced terminals on the same isolated domain, start the calculation node, listen for the result, then submit a request.

```bash
ros2 run half_sim trials
```

```bash
ros2 topic echo --once /half/trials/report std_msgs/msg/String
```

```bash
ros2 topic pub --once /half/trials/request std_msgs/msg/String \
  "{data: '{\"version\":\"half.trial/1\",\"case\":\"warehouse\",\"inputs\":{\"width_m\":2.4}}'}"
```

Both topics use `std_msgs/msg/String` carrying JSON. Invalid input returns `invalid_trial`. A trial executes on demand. The topic carries no velocity, lift, fault injection or arming command to the live simulation.

## Ramp · one fixed downhill direction

[Source](../src/half_sim/half_sim/ramp.py) · [Request](../examples/ramp.json) · [Energy model](ENERGY.md)

The four-wheel base starts at speed. The default virtual mass is 110 kg plus 90 kg inert payload. World X points down the slope. Changing A to B reverses the signs of body velocity and target while gravity stays put. A grade of 10% means 0.10 m of rise per horizontal metre. The angle is the arctangent of that ratio.

Every 20 ms, the solver estimates the slope component of weight, rolling resistance, available grip, traction and braking. It integrates speed and position along the slope, with a zero-speed clamp for dissipation. The initial approach lasts one second. An uphill stall before the trigger returns `approach_failed`. The initial approach includes any braking needed to regulate speed on a descent.

1. A stop is requested. The first line is the trigger and the second is a comparison marker. Distance is measured at a single reference point. The vehicle icon has no physical scale. The software delay is 120 ms plus 350 ms for the injected radio or laser loss. The 20 ms step quantizes the observed transition.
2. Friction and available electrical braking share a grip limit. The default test uses 570 N service force, up to 150 N regeneration, 360 W recovery input and 72% efficiency. A full pack refuses regeneration throughout the test. A traction supply loss leaves an assumed 260 N backup force. These are editable model hypotheses, with no measured brake curves behind them.
3. At first rest the solver tests holding force for 10 s. It ends the observation earlier at 2 m of drift. Seat the marker beyond the expected stopping point and try low retention. The minimum margin includes later drift and rollback. A negative value indicates the reference crossed the marker. A dash means an observation was unavailable.
4. A restart requires a request, sufficient retention, no injected fault and available traction. The opposite end leads. With assistance off, the model releases the hold 160 ms before drive torque is available. A return of 0.45 m completes this short restart check. If energy runs out during the return, the report records the last observed velocity and cancels the request with `restart_failed`. The model makes no prediction about how far the vehicle would coast beyond that point. The rollback metric measures any motion in the previous direction during restart.

For the supplied run, a 1 m/s descent at 10% and 80% initial charge gives approximately **0.338 m** from the request to first rest. A full battery gives **0.415 m** and zero recovered Wh. At reduced grip the run can end without stopping in the observation window. A successful restart can coexist with a negative marker margin. Check the individual metrics.

`recovered_wh` is stored energy. `dissipated_wh` includes brake work and modeled conversion losses on braking. Rolling losses are separate from that quantity. `aux_wh` covers the assumed 42 W base plus the configured accessory demand while powered. `drive_wh` is positive motor work adjusted by assumed drive efficiency. The energy counters cover the entire run. A simulated power outage does not model a physical emergency stop. No grade, load, stopping distance or safe area for a real machine follows from this calculation.

## Aisle · when a turn costs space

[Source](../src/half_sim/half_sim/warehouse.py) · [Request](../examples/aisle.json)

Use `v20b2` or `v20b4`. The steering phase comes from the four-arm controller. The model then samples a centred 180° yaw change in 1° steps. Each sample rotates the plan outlines of the tyres, arms, frame, deck, sensor supports and optional load. The violet circle is the sweep envelope. The drawing highlights every outline touching the boundary in that sample. The summary lists all involved outlines at the first sampled contact. The `piece` field uses construction order when opposite corners tie to within 10⁻¹² m. This affects labels only. `touching` lists all contact names using the unrounded projections. Playback continues through a conflict so it can be examined.

Continuous walls use the maximum corner radius during the turn. Rack bays use 100 mm wide uprights spaced by the selected pitch, with the base centred between uprights. Parts reaching the beam height also encounter a continuous boundary. Initial overall width is compared to the aisle for straight exit with either end leading. That comparison assumes a straight, unobstructed route with straight wheels. It excludes any transition from a turn already in progress.

In a 2.40 m solid aisle the straight base is 1.40 m wide and the calculated sweep is about 2.504 m. Turning exceeds the boundary by about **52 mm per side**. A straight reversal fits the simplified scenario. Try **Below rack**, then **Loaded**. The same opening can admit the platform and obstruct the load. Sampling can miss narrow contacts. There are no construction tolerances, load shift during travel, tyre deformation or safety clearances. The [three-wheel profile](https://www.halfplatform.com/ros2/lab?lang=en&model=v33) uses a curve in Drive instead of a centred pivot.

## Suspension · distinguish travel from deflection

[Source](../src/half_sim/half_sim/terrain.py) · [Request](../examples/suspension.json) · [Geometry](MECHANICS.md)

One calculation changes the V20 pivot-to-steering-axis distance while preserving the reference joint angles. It changes the theoretical lift range from about 200 mm at 330.304 mm to 242 mm at 400 mm. The other estimates wheel reactions and spring compression for the given mass and a centred load. A positive cross slope places G downhill. A rising step at AG transfers load across the diagonals. The four linear springs share an assumed rate. Grip margin is the selected coefficient minus the absolute cross slope ratio. This simple indicator omits tyre deformation.

The calculation stops when a corner unloads. The chart then shows the last four-contact state. Final deflections are unknown. Sag is measured from an unloaded spring. The two calculations have no measured linkage ratio between them. Damping, compliance, dynamic pitch, impact, stability limits and physical travel stops require measurements.

## Balance · the load path

In the lab, follow the centre of gravity as the V20 takes the load from the bay and puts it back. In **Balance**, the timeline separates pickup, slope and attitude correction. Compare the spread between the largest and smallest reactions for each set of supports. **Offset load**, **Travel limit** and **Unloaded cone** explore the limits of this model. [Assumptions and examples](LOAD_AND_LIDAR.md).

## A and B · looking in the direction of travel

[Wall fit](../src/half_sim/half_sim/wall.py) · [Paired trials](../src/half_sim/half_sim/wall_trial.py) · [Live node](../src/half_sim/half_sim/approach.py) · [Request](../examples/laser.json)

The lab's **Cam A** and **Cam B** look out from opposite ends. They render the same 12 × 10 m room as the ideal laser. Wall labels indicate world coordinates. The age is the age of the pose used to render the virtual view. Laser range is measured from the centre. The end lights are a visual study. The leading end shows the gaze. The opposite end displays a separate red pattern on a simulated stop. No camera driver, image topic or physical signalling system is connected.

[Compare two controllers](LOAD_AND_LIDAR.md) under independent noise, shared bias, missed returns and latency. The isolated **Lidar** study simulates an approaching wall, a frozen producer, a measurement dropout or a close object. A stale scan stops the requested motion. A frozen producer leaves the live state unknown. The study checks that a later measurement alone does not restart the mission.

To try the live ROS example start the default simulation in a separate terminal. Run one line below at a time. Return to the origin with the console or `/reset_pose` between runs, while stationary and with no active mission.

```bash
ros2 run half_sim approach --ros-args -p end:=A
ros2 service call /reset_pose std_srvs/srv/Trigger '{}'
ros2 run half_sim approach --ros-args -p end:=B
ros2 service call /reset_pose std_srvs/srv/Trigger '{}'
ros2 run half_sim approach --ros-args -p end:=A -p drop_after_s:=1.0
```

The last command intentionally fails. It ignores new scans after one second. `/half/approach/state` carries the leading end, source, target, last valid time relative to arming, observation age, largest observed gap, most recent approach velocity, current request and termination reason. Scans at or beyond 350 ms are unusable. An interrupted approach needs a new request. The two-second startup check and 20 s mission deadline are distinct from that threshold. This example assumes the empty simulated room.

### Reproduce a run

Use `python3 scripts/workshop_test.py --repeat 10` in a sourced workspace. The script starts its own local simulation, checks the studio and trials, then alternates ten approaches per end. It injects a scan loss at each end after those 20 approaches. In this test only, `wait_for_observer:=true` waits for a report subscriber before requesting motion and allows time for reliable report delivery after requesting zero and relinquishing authority. The observer must see the expected result and zero speed. The script fails on any unexpected termination and reports the reason. Keep the failed runs alongside the successful ones.

On a 0.4.0 Apple Silicon run, **20 of 20 nominal approaches** arrived within tolerance. The maximum observed age in those runs was **303 ms**. Both forced losses stopped the mission, at 372 and 361 ms. During development, separate attempts on this Mac aborted after gaps of 355 to 466 ms or a simulated computer link fault. The simulator now schedules scans against a fixed cadence and the approach node subscribes to the latest scan with best-effort delivery. The diagnostic counters help distinguish reception delay from control-loop delay. A successful run does not rule out host scheduling delays. The 350 ms cutoff is unchanged.

On one isolated Apple Silicon run of the 0.3 simulation, all 20 approaches reached the requested 2.20 m range within the 25 mm tolerance. The largest observed gap was 242 ms. Both deliberate losses ended in `stale_scan`. Other runs on the same host stopped at gaps of 369 and 374 ms, or refused a pose reset after a `link_computer` fault. The cause of those delays is unresolved. The 350 ms gate stayed in place. These results describe local software timing and carry no guarantee for a vehicle.

## UpperHALF · what happened between two readings

The [powered exchange](UPPERHALF.md) on `v20` records up to 48 changes in simulation time. Each row preserves the order AG, AD, BG, BD for four contacts and four locks. Check the identification, power, received data, channel reading, module energy and interruption reason. State changes are recorded at the simulation step. Steady readings are available in the live panel. The log is a bounded history of transitions, with no continuous telemetry archive.

Try a cold box, start cooling, break the AD lock, and observe isolation. Clear the fault and verify that a new task is needed. `/half/timeline` carries the transitions on ROS. Exporting the journal saves `half.timeline/1` for inspection. Only study reports go into the replay tool. Changing profiles or reinitializing the lab discards its in-memory history.
