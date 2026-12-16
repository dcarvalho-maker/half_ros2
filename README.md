# HALF · ROS 2

[Français](docs/FR.md) · [halfplatform.com](https://halfplatform.com/) · [3D configurator](https://half-configurateur.vercel.app/?lang=en) · [Try the simulator](https://www.halfplatform.com/ros2/lab?model=v20) · [Join Discord](https://discord.gg/JHdwrA8pCT)

**HALF is a modular electric robot for carrying loads.** Imagine a village where the same small vehicle delivers chilled food in the morning and carries a maintenance crew’s tools in the afternoon.

**HALF** is the mobile base, or mule. **[UpperHALF](docs/UPPERHALF.md)** is the interchangeable module you design for the job. Either end, **A** or **B**, can lead, so the mule can leave a narrow lane without turning around.

**David Carvalho**, founder of HALF, leads the project. For field trials, research or a module you want to build together, write to [contact@agentshift.pro](mailto:contact@agentshift.pro).

## Why we are building in the open

A workshop building a tool cart should be able to reuse a steering controller developed in a university lab. A field operator should be able to show both teams where it falls short. We share the ROS 2 code, simplified geometry and tests so anyone can run the same experiment before they have a physical mule.

The results will guide the first physical mule. We want two teams to reproduce the same supervised delivery with either end leading. The operator must be able to take over at any point.

We also want HALF to be a companion people can trust. How could it show, without speaking, that it is waiting for someone who has fallen behind? Roboticists, character designers and musicians can give each HALF a distinctive [gaze, musical phrase and posture](docs/COMPANION.md). Try a cue with the sound off and see what people understand.

**Simulation preview 0.4.0** · ROS 2 Jazzy · [Apache 2.0](LICENSE). This kit has no hardware driver. Wheel contact, loads, power, braking and safety functions have not been validated on a vehicle. Keep this workspace on a separate ROS domain from machinery.

[Browser experiments](#what-to-try) · [How to contribute](#from-discord-to-github) · [Ubuntu 24.04](#first-drive-on-ubuntu-2404) · [Apple Silicon](#apple-silicon) · [Roadmap](docs/ROADMAP.md)

## New in 0.4 · Picking up a load and approaching a wall

**[See the centre of gravity move](https://www.halfplatform.com/ros2/lab?model=v20&workshop=balance).** Select **Base → Pickup → Slope → Correction**. A 65 kg cold box brings the simulated V20 from 110 to 175 kg. On an 8% grade and a 12% cross slope, levelling the deck reduces the difference between the most and least loaded wheels from 136 to 113 N. Why are the wheel loads still different? Compare the four wheels with the four module seats, then move the load off centre.

[![Simulated cold box with centre of gravity, projected load and four wheel and cone reactions](docs/balance.png)](https://www.halfplatform.com/ros2/lab?model=v20&workshop=balance)

**[Try a 20 mm LiDAR error](https://www.halfplatform.com/ros2/lab?model=v20&workshop=approach).** Compare the former single ray with seven rays and three checks at rest. Now add the same bias to every return. Both methods can declare arrival in the wrong place. Swap the UpperHALF to see how its mass and envelope affect the test.

[Reproduce both experiments](docs/LOAD_AND_LIDAR.md) · [24 HELIOS++ surface trials](examples/lidar/surfaces.csv) · [What to measure on a prototype](docs/LOAD_AND_LIDAR.md#what-to-measure-next)

These are simulated loads and sensor errors. The display assumes a centre of gravity for each load and independent corner lift. The browser and native console select French or English using the browser’s preferred languages. Links with `?lang=fr` or `?lang=en` override that choice.

## Give HALF a character

![Four-wheel HALF mule in the local ROS 2 console](docs/mule.jpg)

**[Open the expression studio](https://www.halfplatform.com/ros2/studio?lang=en)**. Draw four poses, add a melody or leave a silence. Choose a gesture and try it on an empty mule. Let someone guess whether HALF is waiting, greeting or celebrating. Try the same cue muted. Export a small JSON score for an artist or a roboticist to build on. [Editable scores and a first creative brief](docs/CONTRIBUTIONS.md) are ready to remix.

What could it mean to live alongside physical AI? Collaboration is easy to picture when a robot carries a load. Conviviality can begin with something smaller, like waiting for the person who walks more slowly. A familiar welcome can give us a reason to care for a machine, repair it and pass it on. [Tempo](examples/tempo.json) is our first portable character. Change its five responses and try them with another chassis. [The character travels with you](docs/COMPANION.md#keep-a-character-through-a-repair) without retaining anyone’s conversations.

![Two smiling 12 by 12 displays and the eight-note editor](docs/studio.jpg)

In **Drive → Companion**, type **Wait for me!**. Try **Stop !**, then **Stand up**. The virtual mule first stops. When empty and level, its suspension and wheels settle into a low pose or its swing arms open. It waits for a new drive command after rising. [See the limits of this visual simulation](docs/COMPANION.md#when-half-uses-its-whole-body).

The [seven workshops](docs/WORKSHOP.md) connect this work to the mechanics and software. Compare **[slope braking](https://www.halfplatform.com/ros2/lab?lang=en&model=v20&workshop=ramp)** at different battery states. Try a **[turn under a shelf](https://www.halfplatform.com/ros2/lab?lang=en&model=v20b4&workshop=warehouse)**, a loaded suspension and a dropped lidar scan. Export a report and replay it in ROS 2. In the lab, switch between two virtual end views and inspect the UpperHALF exchange log. The studies use illustrative forces and dimensions.

## What to try

Explore dimensions in the [3D configurator](https://half-configurateur.vercel.app/?lang=en). Then open a model below to try it in your browser. The web simulator runs without installing ROS 2. Clone this repository to change the models, run ROS nodes and test your own code.

| Start a simulation | First experiment |
| --- | --- |
| [4 wheels](https://www.halfplatform.com/ros2/lab?lang=en&model=v20) · `v20` | Choose **UpperHALF → Cold box → Start from B**. Four cones lock into place. HALF powers the box and the box reports its temperature. Repeat from A. |
| [3 wheels](https://www.halfplatform.com/ros2/lab?lang=en&model=v33) · `v33` | In the top view, hold **Curve**. Watch the single wheel at B steer while the pair at A stays parallel. |
| [4 arms](https://www.halfplatform.com/ros2/lab?lang=en&model=v20b4) · `v20b4` | Choose **Arms** and hold **Side**. Watch the arms swing out for sideways travel. |

The [eleven geometry profiles](docs/MECHANICS.md#reference-profiles) share a coordinate system. [Change the arm length](docs/MECHANICS.md#why-arm-length-matters) to study lift travel or [add a geometry](docs/MECHANICS.md#add-a-geometry) of your own.

## From Discord to GitHub

1. **Discuss an idea on [HALF’s Discord](https://discord.gg/JHdwrA8pCT).** Bring a sketch, a use case or a question. Try `#mecanique`, `#ros2-control`, `#pilotage`, `#upperhalf` or `#compagnon`. Share trial results in `#essais`.
2. **Record the experiment on GitHub.** [Find an issue](https://github.com/dcarvalho-maker/half_ros2/issues) or [open one](https://github.com/dcarvalho-maker/half_ros2/issues/new) in English or French. Describe the model, steps, expected result and what happened. Include enough detail for someone outside Discord to repeat it. You can start here without joining the server.
3. **Share what worked.** Link the issue in a [pull request](CONTRIBUTING.md) with a test, a model or a documentation change. Bring the GitHub link back to the discussion so others can try it.

**A first challenge.** Repeat the [wall approach](#first-robot-behavior) with A and B leading. Interrupt the scan. What should someone standing nearby see when a mission is interrupted? Show how your waiting cue differs from a fault.

## Inside the ROS 2 kit

* **[UpperHALF](docs/UPPERHALF.md)** on the four-wheel mule supports a passive tray and seven active devices. Try the latches, identification, power budget and two-way data link.
* **[Energy](docs/ENERGY.md)** compares drive estimates across eleven profiles. Change the virtual battery group, payload or grade. Replay a battery swap or a low-charge trip.
* **[Electronics](docs/SYSTEMS.md)** shows the expected software and links for each device. Interrupt a heartbeat, inspect diagnostics and rearm. Build an [independent scale](examples/scale.py) with two ROS topics.
* **[Control](docs/CONTROL.md)** covers wheel commands, control authority, feedback and the ROS 2 Control mock bench.

![Four point interface and virtual cold box](docs/upper.jpg)

## First drive on Ubuntu 24.04

Start with [ROS 2 Jazzy](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html) installed. Use a fresh terminal.

```bash
sudo apt update
sudo apt install git python3-colcon-common-extensions python3-pytest ros-jazzy-ros-base ros-jazzy-robot-state-publisher ros-jazzy-tf2-ros-py ros-jazzy-rviz2 ros-jazzy-visualization-msgs ros-jazzy-diagnostic-msgs
git clone https://github.com/dcarvalho-maker/half_ros2.git
cd half_ros2
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=42 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
colcon build --base-paths src
source install/setup.bash
ros2 launch half_sim sim.launch.py web:=true
```

Open [the console](http://127.0.0.1:8848/). Hold **B ↑** to drive toward end B, release, then try **A ↓**. Hold **Pivot** for more than half a second while the wheels align. Drag to orbit. Sound is opt-in. The console previews every geometry. The entry marked **ROS** is the active simulation. Stop with Ctrl+C and relaunch with `profile:=v33` to drive the compact tricycle.

## Apple Silicon

Use [Pixi and RoboStack](https://robostack.github.io/GettingStarted.html) on macOS 14 or newer. The lockfile is for Apple Silicon. In a terminal without another ROS distribution sourced, clone the repository and run these from its root.

```bash
pixi install --locked
pixi run build
pixi run check
pixi run smoke
pixi run exchange
pixi run sim web:=true
```

## Run a complete mission

Open the [local console](http://127.0.0.1:8848/) with the default mule stationary at its initial pose. Select **UpperHALF → Caisson froid → Départ côté B**. Wait for pickup, cooling, a one-metre outbound drive, return and separation. Check the distance and Wh in the panel. Try the same cycle from A. **Stop** interrupts the test. This console connects to the ROS 2 simulator running on your computer.

Read the [exchange protocol](docs/UPPERHALF.md) to create another module, or follow [the power budget](docs/ENERGY.md) and [system map](docs/SYSTEMS.md). All assumed physical values are scenario inputs.

## First robot behavior

In a **second** Ubuntu terminal, from the project directory, while the default V20 runs at its initial pose, use the commands below. On Mac use `pixi run bash scripts/overlay.sh ros2 run half_sim approach` instead.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=42 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
ros2 run half_sim approach --ros-args -p end:=B
```

[Read the small example](src/half_sim/half_sim/approach.py). It asks for motion authority, fits a wall across the rays at the selected end and slows near the wall. It checks three fresh scans after odometry shows that the base has stopped. Return to the original pose before trying `end:=A`. See the [two-ended example](docs/WORKSHOP.md#a-and-b--looking-in-the-direction-of-travel) for deliberate signal loss. The target is 2.2 m from the **sensor origin**, with a ±25 mm arrival band. Press **Stop** to interrupt. It demonstrates feedback in an empty room. It cannot find a real dock or avoid people.

If the example reports `Stale laser scan`, at least 350 ms have passed without a fresh, usable scan. In the same ROS domain, check the [scan topic](docs/CONTROL.md) with `ros2 topic hz /scan` (on Mac, `pixi run bash scripts/overlay.sh ros2 topic hz /scan`). Expect about 10 Hz. Restore the initial pose and start a fresh run once the readings are steady.

## More experiments

Run one launch at a time in the sourced workspace.

```bash
ros2 launch half_sim sim.launch.py profile:=v20 upper:=cargo rviz:=true
ros2 launch half_sim sim.launch.py profile:=v20b2 web:=true
ros2 launch half_sim sim.launch.py profile:=v33 web:=true
python3 -m half_description.model --profile v31 > /tmp/half-v31.urdf
```

| Package | Start here |
| --- | --- |
| [half_description](src/half_description/half_description/geometry.py) | Ten profiles, two wheel counts, three steering families, URDF generator and module mounts |
| [half_control](src/half_control/half_control/kinematics.py) | Wheel angles and speeds, steering offset, authority, command expiry, optional ROS 2 Control mock bench |
| [half_sim](src/half_sim/half_sim/node.py) | Joint feedback, odometry, transforms, synthetic scan, energy, exchange bay, equipment nodes, diagnostics and the localhost console |

## Check a change

```bash
colcon build --base-paths src
source install/setup.bash
python3 -m pytest -q src/half_sim/test
python3 scripts/smoke.py
python3 scripts/exchange_test.py
python3 scripts/workshop_test.py
```

To check the editor with Node.js, run `node --test scripts/test_scores.mjs`. It tests the public examples, the shape of the creative brief, visual poses, rests and sound cancellation without installing dependencies.

The smoke test launches a separate domain with a V20 and cargo, checks transforms and feedback, tests direction reversal, command loss, hold and release, and runs the wall approach. The exchange test connects a powered box, injects faults, completes a cold run, then starts and disconnects an external scale. The workshop test checks the five study requests, checks the independent visual joint stream, registers a score and a character, then runs mirrored approaches with and without laser loss. Use `--repeat 10` for ten nominal runs per end. [Linux CI](https://github.com/dcarvalho-maker/half_ros2/actions) also exercises the mock controllers.

## Where the project is heading

The first field goal is an unloaded mule that an operator can steer and stop reliably, then a repeatable, supervised transport cycle with a known module. The [roadmap](docs/ROADMAP.md) separates experiments, measurements needed from the prototype, and future autonomy.

Source and simplified models are distributed under [Apache 2.0](LICENSE). The browser bundles [Three.js under MIT](src/half_sim/web/THREE-LICENSE.txt). No production CAD, proprietary vendor files or private project documents are distributed.
