# HALF · ROS 2

**One mobile base, interchangeable work modules, either end leading.** Build a steering controller, a new UpperHALF payload or a behavior for a logistics mule. Test it in a small virtual room before you need a vehicle.

[Français](docs/FR.md) · [Mechanics](docs/MECHANICS.md) · [ROS interfaces](docs/CONTROL.md) · [UpperHALF](docs/UPPERHALF.md) · [Companion](docs/COMPANION.md) · [First contributions](CONTRIBUTING.md)

![HALF V20 running in the local ROS 2 console](docs/mule.jpg)

**Simulation preview 0.1.1** · ROS 2 Jazzy · Apache-2.0 · No hardware driver. Geometry comes from the HALF design studies. Wheel contact, loading, power, brakes and safety functions have no physical validation here. Keep this workspace on a separate ROS domain from machinery.

## First drive on Ubuntu 24.04

Start with [ROS 2 Jazzy](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html) installed. Use a fresh terminal.

```bash
sudo apt update
sudo apt install git python3-colcon-common-extensions python3-pytest ros-jazzy-ros-base ros-jazzy-robot-state-publisher ros-jazzy-tf2-ros-py ros-jazzy-rviz2
git clone https://github.com/dcarvalho-maker/half_ros2.git
cd half_ros2
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=42 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
colcon build --base-paths src
source install/setup.bash
ros2 launch half_sim sim.launch.py web:=true
```

Open [the console](http://127.0.0.1:8848/). Hold **B ↑** to drive toward end B, release, then try **A ↓**. Hold **Pivot** for more than half a second while the wheels align. Drag to orbit. Sound is opt-in. The French console previews every geometry. The entry marked **ROS** is the active simulation. Stop with Ctrl+C and relaunch with `profile:=v33` to drive the compact tricycle.

## Apple Silicon

Use [Pixi and RoboStack](https://robostack.github.io/GettingStarted.html) on macOS 14 or newer. The lockfile is for Apple Silicon. In a terminal without another ROS distribution sourced, clone the repository and run these from its root.

```bash
pixi install --locked
pixi run build
pixi run check
pixi run smoke
pixi run sim web:=true
```

## First robot behavior

In a **second** Ubuntu terminal, from the project directory, while the default V20 runs at its initial pose, use the commands below. On Mac use `pixi run bash scripts/overlay.sh ros2 run half_sim approach` instead.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=42 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
ros2 run half_sim approach
```

[Read the small example](src/half_sim/half_sim/approach.py). It asks for motion authority, observes the middle laser beam and slows near the wall. The target is 2.2 m from the **sensor origin**, with 25 mm tolerance on the approach side. Press **Stop** to interrupt. It demonstrates feedback in an empty room. It cannot find a real dock or avoid people.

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
| [half_sim](src/half_sim/half_sim/node.py) | Joint feedback, odometry, transforms, synthetic scan, companion events and the localhost console |

## Check a change

```bash
colcon build --base-paths src
source install/setup.bash
python3 -m pytest -q src/half_sim/test
python3 scripts/smoke.py
```

The smoke test launches a separate domain with a V20 and cargo, checks transforms and feedback, tests direction reversal, command loss, hold and release, and runs the wall approach. [Linux CI](https://github.com/dcarvalho-maker/half_ros2/actions) also exercises the mock controllers.

## Where the project is heading

The first field goal is an unloaded mule that an operator can steer and stop reliably, then a repeatable, supervised transport cycle with a known module. The [roadmap](docs/ROADMAP.md) separates experiments, measurements needed from the prototype, and future autonomy. [Open a focused issue](https://github.com/dcarvalho-maker/half_ros2/issues/new) with a profile, command and observable success criterion.

Source and simplified models are distributed under [Apache 2.0](LICENSE). The browser bundles [Three.js under MIT](src/half_sim/web/THREE-LICENSE.txt). No production CAD, proprietary vendor files or private project documents are distributed.
