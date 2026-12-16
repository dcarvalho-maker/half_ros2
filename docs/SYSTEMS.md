# HALF electronics and software map

Each interface has an owner, a candidate transport, a simulation endpoint and a level of implementation in the [equipment inventory](../src/half_sim/config/systems.json). The **Système** tab reads this file. Select an item to see its role and the corresponding ROS interface. All active links in this release are local simulations.

## Layers

| Device or function | Intended boundary | What runs here |
|---|---|---|
| Application computer, Jetson Orin candidate | ROS 2 Jazzy applications, operator intentions, perception and mission supervision | Python 3 and rclpy on the developer machine. Mission authority and the single cold cycle. No Jetson image required. |
| Real-time controller, STM32 candidate | Separate firmware, link to the computer over UART or USB under study | A virtual device responds to a timed challenge. Python controller and plant share the simulation loop. No real-time scheduling claim. |
| Traction and steering controllers | Motor network, CAN under consideration | Ideal joint feedback, geared motor estimates, software trip rules and link timeout. No CAN IDs, wire format, controller drivers or firmware. |
| Battery management system | Local pack supervision and telemetry, CAN or UART under consideration | Homogeneous virtual bank, energy summaries and a simulated heartbeat. No BMS protocol, cell logic or power switching. |
| UpperHALF | Four seats plus a data interface and an energy budget | [half.sim/1](UPPERHALF.md) runs in a separate process. Use the supplied equipment or replace the virtual endpoint. |
| Local control | Wired input, radio and operator console | Simulated Twist streams, expiration and explicit handover. No receiver or physical handset required. |
| Lidar | Range sensing | Ideal 360-ray room scan. A [separate trial](LOAD_AND_LIDAR.md) injects synthetic errors and reads the selected module profile. |
| Camera, IMU, fleet gateway | Sensor drivers, network and fleet services to specify | Inventory only. No stream, wireless transport, MQTT broker, tracking or fleet autonomy is provided. |
| Physical emergency stop and power isolation | Independent hardware architecture | Outside this package. The ROS halt service requests a software hold only. |

## What changes with an UpperHALF

The module profile supplies mass where known, dimensions and a power request. The simulation uses these fields to estimate loads at pickup, check clearance to the virtual laser plane and model acceleration in a separate approach trial. An unknown mass remains unknown. The static levelling study assumes independent corner motion. The current vehicle command still exposes a single lift target. There is no sensor calibration, closed-loop attitude controller or physical load-cell stream in this release.

## Running graph

```text
operator / wired / radio     gated mission or selected cold run
                 ↘             ↙
             half_sim  (simulation domain)
             ├─ half/io/request    → half_electronics → half/io/feedback
             ├─ upper/request      → half_equipment   → upper/feedback
             ├─ joint_states       → robot_state_publisher → TF
             ├─ odom, scan, upper/markers, battery_state, diagnostics
             └─ half/power, upper/state, half/io/state → local console
```

The simulator checks inputs before applying motion. Wired has priority over radio, followed by local console and the gated mission stream. This is the selected testing policy when two simulated sources disagree. A live manual stream on `/wired/cmd_vel` or `/radio/cmd_vel` preempts lower priorities. These topics use `geometry_msgs/msg/Twist`. A timeout clears the motion reference without replaying an older stream. Manual input interrupts the cold run. A separate hold through `/halt` supersedes them. A wired stream is considered present only while fresh messages arrive. The software does not detect a physical plug.

## Inspect the links

Use the [initial workspace setup](../README.md) in both terminals. In the first, run the web simulation with an empty V20. In the second, inspect the graph and subscribe before the outage.

```bash
ros2 node list
ros2 topic echo /diagnostics
# Or inspect the JSON sample, then request one simulated missing MCU heartbeat.
ros2 topic echo --once /half/io/state
ros2 topic pub --once /half/lab std_msgs/msg/String "{data: '{\"op\":\"fault\",\"kind\":\"link_mcu\"}'}"
```

The emulator echoes a per-process epoch and increasing sequence number from `/half/io/request` in `/half/io/feedback`, together with the list of live virtual devices. The simulator accepts a response to a pending challenge once. The age is measured from the sender’s monotonic clock. The timeout is 600 ms. Old epochs, replayed messages and late responses cannot renew a link. This is a timing experiment. The echo is not authentication or a model of real electronics.

* Watch `/half/io/state` for source, age in seconds, stale keys and latched fault. The four injectable omissions are `link_computer`, `link_mcu`, `link_bms` and `link_drives`.
* The model blocks travel and isolates a connected module on timeout. A test outage ends after the trip. Wait for fresh feedback and then use **Réarmer** or send `{"op":"recover"}`. New motion and job commands are required. No restart is inferred from returning data.
* The [DiagnosticArray](https://github.com/ros2/common_interfaces/blob/jazzy/diagnostic_msgs/msg/DiagnosticArray.msg) contains four logical devices and the module. Each [DiagnosticStatus](https://github.com/ros2/common_interfaces/blob/jazzy/diagnostic_msgs/msg/DiagnosticStatus.msg) identifies a virtual component. A stale link, a latched trip, an idle device and a warning are distinct. When BMS feedback is stale the battery topic is withheld. The simulator’s energy ledger remains available for analysis.
* For a process-level test, launch with `electronics:=false`. Motion remains unavailable until `ros2 run half_sim electronics` responds on the same isolated domain. Stopping that process causes a real loss of simulated heartbeat messages. A loss of the simulator process itself requires independent supervision outside this model.

## Reproducible deployment targets

The kit is exercised on Ubuntu 24.04 with ROS 2 Jazzy and on Apple Silicon using the Pixi lockfile. RViz is optional. Only the Ubuntu test job exercises the separate ros2_control mock bench. The console binds to 127.0.0.1. Avoid mixing ROS installations in one terminal. The test scripts use isolated local domains and do not open serial devices, CAN interfaces, fleet accounts or cloud services.

For a new controller, contribute a versioned simulator contract and trace first. State measurement direction, quantities, units, clock, update interval, timeout, failure semantics and replay behavior. Confirm real controller documentation, rights to redistribute it, and an independent bench plan separately. Keep vendor-specific schemas and implementation details out of the public tree.
