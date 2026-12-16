# Control and ROS contracts

Use one instance per isolated ROS domain. Units are m, s and rad. The simulator uses a monotonic timer for expiry and ROS timestamps for messages. Use wall time. It does not publish /clock. The integrated controller and plant share one 50 Hz loop. The optional bench uses the same controller with a different output adapter.

| Name | ROS type | Contract |
|---|---|---|
| /cmd_vel | geometry_msgs/msg/Twist | Manual body X, Y, angular Z. Every command, including zero, revokes mission authority. |
| /mission/cmd_vel | geometry_msgs/msg/Twist | Accepted only after explicit enable. One mission publisher. |
| /mission/enable | std_srvs/srv/SetBool | Enable or revoke mission authority and clear previous motion. |
| /mission/enabled | std_msgs/msg/Bool | Current selection. |
| /deck_target | std_msgs/msg/Float64 | Absolute lift relative to neutral, retained until reached. Bounded by profile, at .05 m/s. |
| /halt | std_srvs/srv/SetBool | Latch a software hold, freeze lift, discard commands. Releasing still requires fresh inputs. |
| /reset_pose | std_srvs/srv/Trigger | Simulation only. Reset odometry, clear motion and mission. |
| /half/reference | sensor_msgs/msg/JointState | Accepted joint positions and rates in the simulator, group references on the mock bench. Use names. |
| /joint_states | sensor_msgs/msg/JointState | Simulated joint positions and rates, or mock bench feedback. |
| /half/status | std_msgs/msg/String | idle, moving, aligning, curvature_limited, infeasible, blocked, transfer, working, waiting, fault or halted |
| /odom | nav_msgs/msg/Odometry | Ideal integrated body motion, no measured uncertainty. |
| /tf, /tf_static | tf2_msgs/msg/TFMessage | odom → base_link → deck, wheels, laser and upper_mount. The detachable tray is published under odom. |
| /scan | sensor_msgs/msg/LaserScan | Ideal 360° room scan at about 10 Hz. Beam 180 faces B. The scanner is a virtual point above the centre. |
| /wired/cmd_vel, /radio/cmd_vel | geometry_msgs/msg/Twist | [Simulated local sources](SYSTEMS.md), ordered by priority. |
| /battery_state | sensor_msgs/msg/BatteryState | Simulated group fraction, nominal virtual bus voltage and current. |
| /half/power | std_msgs/msg/String | [Drive and work estimates](ENERGY.md) in JSON at about 10 Hz. |
| /upper/state, /upper/request, /upper/feedback | std_msgs/msg/String | [Equipment status, question and response](UPPERHALF.md) with versioned JSON, session and job IDs. |
| /half/lab, /half/lab_result | std_msgs/msg/String | [Test operations and acknowledgements](UPPERHALF.md#reproduce-from-a-terminal), JSON. |
| /half/io/request, /half/io/feedback, /half/io/state | std_msgs/msg/String | Challenge, simulated link response and supervisor status. |
| /half/approach/state | std_msgs/msg/String | Leading end, wall estimate, valid rays, confirmation count, command, timestamps and [arrival or stop reason](LOAD_AND_LIDAR.md). |
| /half/timeline | std_msgs/msg/String | Up to 48 transition snapshots, including contacts, locks, power, reading and fault. |
| /half/trials/request, /half/trials/report | std_msgs/msg/String | [Isolated studies](WORKSHOP.md) on the optional `ros2 run half_sim trials` node. No actuation. |
| /companion/signature, /companion/result | std_msgs/msg/String | [Custom score, five-response character and acceptance](COMPANION.md#draw-and-score-an-event). No motor authority. |
| /diagnostics | diagnostic_msgs/msg/DiagnosticArray | Virtual links and module status. |
| /upper/markers | visualization_msgs/msg/MarkerArray | Exchangeable tray and payload for RViz. |
| /companion/event, /companion/state | std_msgs/msg/String | [Intent and expression](COMPANION.md). Explicit stop and stand-up phrases can hold and release simulation travel. They cannot start a drive or clear an independent halt. |
| /companion/joint_states | sensor_msgs/msg/JointState | [Visual pose](COMPANION.md#stop-and-stand-up) at simulation rate. Keep separate from feedback, TF for the driven base, controllers and odometry. |

On the V20 the nine commanded values on `/half/reference` remain unchanged. Simulation adds four suspension angles and four compensating rotations to `/joint_states`. The lower return links mimic suspension angles. The mock bench retains its nine feedback joints and supplies the expanded positions separately on `/half/display_states` for robot_state_publisher. Address joints by name.

### Wall approach and load display

The [approach node](../src/half_sim/half_sim/approach.py) needs `/scan` and `/odom`. The scan subscription uses a one-sample best-effort queue. The simulator publishes the current pose at a nominal 10 Hz without replaying missed periods. Both topics use the simulation clock for stamped samples. The watchdog uses monotonic time. `max_gap_s` tracks the age of the previous accepted measurement, including the interval that triggers an expiry. The three additional maxima `max_stamp_gap_s`, `max_transport_s` and `max_loop_gap_s` describe the stamp interval between received scans, the delay at receipt and the control loop interval. They need not peak at the same time.

The simulated UpperHALF state includes `balance` when the dock supports it. Check `available` before reading the centre, projection and normal loads. The estimate is for level ground. The separate `balance` and `approach` studies exchange `half.trial/1` files. Their inputs never change the ROS scan publisher or command lift.

## Drive the mule

```bash
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.4, y: 0.2}}"
# Ctrl+C stops the stream. Motion expires after 350 ms by default.
ros2 topic pub --once /deck_target std_msgs/msg/Float64 "{data: 0.05}"
ros2 service call /halt std_srvs/srv/SetBool "{data: true}"
ros2 service call /halt std_srvs/srv/SetBool "{data: false}"
ros2 topic echo --once /joint_states
```

The operator selects a leading end through the sign of X. The physical controller concept uses a guarded reversal at rest, a three-axis hand control for translation, crab and yaw, progressive braking, separate height and attitude controls, and a lower speed alongside a walking operator. This simulator accepts direct twist commands, including immediate reversal. It limits translation to 10 km/h and yaw to 45°/s as simulation assumptions. It does not integrate acceleration or braking under load. The 350 ms timeout applies to motion, independently of lift. The room rejects steps that would move the conservative wheel envelope beyond a wall. Blocked commands cancel mission authority. No hardware stop is provided. [The power model](ENERGY.md) estimates work at accepted speeds. The motion solver does not simulate actuator dynamics.

## Wheel commands

At each steering pivot (x,y) the required velocity is `(u − ωy, v + ωx)`. For four wheels choose an equivalent heading modulo π within the travel limits. Hold translation and yaw while steering at up to 110°/s. A request outside the common steering envelope stops the simulation. The roll rate is the pivot velocity projected onto the heading, minus the signed lateral offset times the sum of steering and body yaw rates, divided by wheel radius. Hence even a stationary pivot can turn the tyre during alignment.

A tricycle accepts X and yaw. It rejects independent lateral velocity and a pure spin. The A axle cannot slip sideways, so centre Y velocity is `−x_A ω`. With wheelbase L, positive longitudinal offset t and arm angle δ, steady curvature is `sin(δ) / ((L−t) cos(δ) + t)`. Steering the arm also induces yaw. [The controller](../src/half_control/half_control/kinematics.py) includes the term `−t δ̇` in the numerator of yaw rate. Travel beyond 90° is reserved for packaging studies. V33 turns around the inside wheel at 90°. Free rolling is represented by a calculated joint rate, not a motor on that wheel.

## Optional ROS 2 Control bench on Ubuntu

Run separately from the simulator. The [mock hardware](https://control.ros.org/jazzy/doc/ros2_control/hardware_interface/doc/mock_components_userdoc.html) tests controller wiring. It has no dynamics or motor driver.

```bash
sudo apt install ros-jazzy-ros2-control ros-jazzy-forward-command-controller ros-jazzy-joint-state-broadcaster
ros2 launch half_control mock.launch.py
```

[Position and velocity groups](../src/half_control/config/mock.yaml) use [forward command controllers](https://control.ros.org/jazzy/doc/ros2_controllers/forward_command_controller/doc/userdoc.html). V20 ordering is lift, AG, AD, BG, BD for position and AG, AD, BG, BD for roll velocity. Test with `python3 scripts/bench_test.py` after closing the manual launch. The bench provides joint feedback only. Its command groups can retain their last values if a process disappears. Keep them on mock hardware.

Before any hardware adapter, obtain motor commands and feedback definitions, signed units, time bases, homing, steering calibration, encoder resolution, contact and interlock signals, fault codes, measured stopping response, power restrictions and the independent stop architecture. Test stale feedback, process death, resets and manual intervention with the hardware team on an isolated bench. Do not bind a real bus to the demo topics.
