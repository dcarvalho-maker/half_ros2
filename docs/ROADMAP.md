# Toward the first working mule

**First shared experiment.** Carry an empty UpperHALF tray in simulation, drive toward a known wall, allow a person to interrupt, recover only after a new command and repeat toward the opposite end. The present example approaches toward B. A mirrored approach is a useful first contribution.

| Workstream | Available now | Next deliverable | Acceptance evidence |
|---|---|---|---|
| Mechanics | Three families of planar geometry | Contact and steering survey for a single unloaded mule | Compare measured centres, travel and clearances at minimum, neutral and maximum lift. State measurement uncertainty. |
| Control | Joint references, timeout, hold and manual priority | Mock feedback faults and an interface specification | Show units, command ownership, stale-state detection and no unexpected restart after a fault. |
| Operator | Browser controls, direction change and lift | Guarded reversal, walking mode, joystick mapping, physical stop design review | Repeat both ends, disconnect control, verify interruption and re-engagement protocol. |
| Perception | Ideal laser and odometry | Calibrated transforms, time synchronization, IMU, range and camera data with recorded bags | Replay a static scene, annotate blind spots, delay, dropped messages and odometry drift. |
| UpperHALF | Virtual four-point V20 bay, one passive tray, seven active devices and a separate scale example | Measured station geometry and additional seat patterns | Replay measured contact sequences and validate alignment on both ends. |
| Energy | Estimated geared motor work and independent module ledger | Characterize duty cycle, efficiency and battery curves | Compare measured Wh at equal speed and load, record uncertainty. |
| Electronics | Independent device nodes, liveness and diagnostics | Interface contracts reviewed with the hardware team | Replay allowed traces and verify loss, reset and takeover behavior on a separate bench. |
| Navigation | B-end wall approach | [Nav2 setup](https://docs.nav2.org/rolling/configuration_and_development/first_time_robot_setup_guide/) with profile-specific footprint, localization and a feasible motion planner | Show a map, failed goal, cancellation, recovery and both approach directions. |
| Behavior | Manual control and one opt-in mission | Person-following with explicit pairing, separation limits and loss-of-target stop in simulation | Accompany the selected operator, stop on occlusion, never select a passer-by automatically. |
| Community | Nonverbal cues, group events | Mission scheduling, mutual assistance, shared routes and charging | Replay a delayed group member, loss of communications and a reassigned task. |

## Autonomy is granted per routine

N0 means the person drives. N1 adds assistance. At N2 the person approves a proposed plan. N3 supervises a tested routine. N4 delegates within a qualified operating domain. These are project intentions. Version 0.2 includes simulated source priority, gated motion, a wall approach and an opt-in round trip with cooling. It has no qualification engine. Separate plan acceptance from execution, expose the active source and let the operator take over. When terrain, payload, light, people or weather change, revisit the assumptions. A routine must never promote its own privileges.

Extend the cold run with route selection, fleet coordination, return to charger and supervised handover. Manual, teleoperation, following, supervised autonomy and coordinated fleets should reuse the same authority and module contracts. A mission board can assign payloads, manage energy, reserve stations and compare strategies. Remote messaging and spoken input belong above the local control boundary. Driving must remain independent of social cues.

## Test environment

The [Jazzy and Gazebo pairing](https://gazebosim.org/docs/harmonic/ros_installation/) for a future physics project is Ubuntu 24.04 with Gazebo Harmonic. First obtain inertias, measured tyre behavior and suspension rates. The current URDF is designed for kinematics and visualization. A Gazebo launch, Nav2 integration, fleet management, hardware transport, autonomous following and real-world operation are future work. Passenger and accessibility studies need their own engineering and validation. No simulated limit is a real vehicle rating.
