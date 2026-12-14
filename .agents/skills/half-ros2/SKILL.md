---
name: half-ros2
description: Develop and check the HALF ROS 2 mobile base, profile geometry, UpperHALF modules, simulated missions and nonverbal signals. Use for the half_ros2 project and its simulation contracts.
---

Start in the half_ros2 repository. Read README.md and the relevant document in docs. Keep base_link fixed with X toward B and Y toward G. Reverse commands without renaming frames. Verify wheel constraints for each family before reusing a controller.

- Geometry lives in src/half_description/half_description/geometry.py. Model changes must keep the checked-in bare V20 URDF in sync. Rebuild before testing the install overlay.
- Compare the module interface against docs/UPPERHALF.md. Unknown mass and electrical properties remain null. Read docs/ENERGY.md and docs/SYSTEMS.md before changing the trial inputs. Keep proprietary protocols out of the kit. Use examples/scale.py for an independent UpperHALF device.
- Check command expiry, operator takeover, halt and release in simulation. Use scripts/smoke.py on a dedicated local domain. Run scripts/exchange_test.py for cold delivery, communication loss and the scale. Run scripts/bench_test.py only on the separate mock setup.
- A companion cue describes a state. It cannot grant motion or authorize a mission. Keep audio optional and nonverbal.
- On Apple Silicon use the Pixi tasks in README.md. On Jazzy Linux use colcon, pytest and the smoke script. Check both steering signs and both leading ends. Document what was run and separate measured dimensions from assumptions.
- For review of a running graph, prefer read-only discovery and telemetry. A live prototype requires a separately defined and authorized hardware procedure.
