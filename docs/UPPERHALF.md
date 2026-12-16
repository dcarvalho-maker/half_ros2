# UpperHALF · module developer contract 0.2

An UpperHALF attachment can describe its shape, identify itself, consume or supply virtual energy and return readings. An attachment has no motion command in this protocol. The simulation includes one V20 bay at the odometry origin and an independent ROS 2 equipment node.

## First exchange

Use a [sourced simulation workspace](../README.md). Start with `ros2 launch half_sim sim.launch.py web:=true` or `pixi run sim web:=true` on Apple Silicon. In the [local console](http://127.0.0.1:8848/) open **UpperHALF**.

* Select **Caisson froid** and **Accoupler**. Watch the deck move, four seats engage and four latches respond. **Cônes** separates the parts visually. This view adds 720 mm of display clearance only.
* Once identification succeeds, select **Activer le froid**. Monitor temperature, the module’s power and the pack balance in **Énergie**. Use **Interrompre** and then **Déposer** at the bay.
* Alternatively, from an empty bay select **Départ côté A** or **Départ côté B**. This explicitly starts a simulated mission. It picks up the box, waits for a virtual reading at or below 6 °C, drives one metre at up to 0.45 m/s, pauses for a second, reverses and puts it down. Check `cycle` in the state for phase, distance and incremental Wh. Stop cancels the mission. On manual takeover the first command cancels the cycle, then fresh manual input can move a ready mule.
* Try **Tester une panne**. On a trip the task is cancelled, the power grant is removed and motion stops. Clear the simulated issue with **Réarmer**. Identification must pass again before a new task. If the failed pickup never took the load, recovery lowers the base out of the bay.

## Task library

The values below define accelerated demonstrations. The [manifest directory](../src/half_description/modules) is the source of truth. These devices do not establish physical, medical or food preservation performance.

| ID | Capability | Standby / active | Feedback |
|---|---|---|---|
| cargo | carry | No grant | Passive tray, no data link |
| cold | cool | 8 / 180 W | Temperature, 36 W holding at 4 °C |
| locker | deliver | 5 / 45 W | Open one virtual door, close after 5 s |
| bin | unload | 4 / 320 W | Tilt, simulated empty flag, return within 5 s |
| tools | inventory | 5 / 38 W | Count 12 tools over 4 s |
| survey | survey | 12 / 90 W | Count live samples and read virtual beam B |
| reserve | extend | 3 / 8 W | Finite auxiliary energy supplied to the virtual bus |
| relay | share | 4 / 400 W | Wh received by a second, stationary virtual pack |

Only the cold box, sensors and auxiliary supply can operate while driving in the built-in set. Motion is inhibited during exchange, stationary tasks or a fault. A new task has to be declared in the motion policy before it may run while driving. The [energy ledger](ENERGY.md) separates load, assistance and energy received.

## Reproduce from a terminal

In a second sourced shell use the same local domain. Run one command, then watch the state before issuing the next. The following example begins at the origin with an empty V20. On Mac the same ROS commands run inside `pixi run bash scripts/overlay.sh bash`.

```bash
ros2 topic pub --once /half/lab std_msgs/msg/String "{data: '{\"op\":\"dock\",\"id\":\"cold\"}'}"
ros2 topic echo --once /upper/state
# Wait for startable=true.
ros2 topic pub --once /half/lab std_msgs/msg/String "{data: '{\"op\":\"start\"}'}"
ros2 topic echo --once /half/power
ros2 topic pub --once /half/lab std_msgs/msg/String "{data: '{\"op\":\"stop\"}'}"
ros2 topic pub --once /half/lab std_msgs/msg/String "{data: '{\"op\":\"undock\"}'}"
```

All lab commands are JSON objects inside `std_msgs/msg/String`. One control client per trial is recommended. Listen to `/half/lab_result` for the monotonically increasing command number, operation and error. An empty error acknowledges a request. Only state telemetry proves completion. The simulator rejects unexpected keys and out-of-range values.

| Operation | Additional keys | Preconditions and meaning |
|---|---|---|
| dock | id | Stationary, aligned V20 and empty bay. Attach the declared device. |
| start | — | Identified and ready. Execute the capability of the mounted device. |
| cycle | end equal to a or b | Stationary empty V20 at the bay and charge above the low threshold. Explicitly opt into the cold run. |
| stop | — | Clear motion and interrupt a job or transfer. A transfer interruption requires recovery. |
| undock | — | Ready, stationary and aligned. Return to support, isolate, unlock, withdraw. |
| fault | kind | contact_ag, contact_ad, contact_bg, contact_bd, lock_ag, lock_ad, lock_bg, lock_bd, identity, heartbeat, overload, reserve, temperature or a [link outage](SYSTEMS.md). |
| recover | — | Stationary, valid link feedback, sufficient charge and cooled motors. Recheck the module. No automatic job or drive restart. |
| bank | count, wh, soc | At rest, disconnected or tripped. One to eight cartridges, 1000 or 1300 Wh, fraction from 0 to 1. |
| swap | wh, soc | Stationary hot replacement with a matching cartridge and at least one other pack still present. |
| conditions | payload_kg, grade_pct | At rest, extra test mass 0–1000 kg and uphill resistance 0–30%. These are input ranges only. |

## How the module changes the vehicle

The [balance and wall studies](LOAD_AND_LIDAR.md) read the same module catalogue as the exchange. Changing the module can change the total mass, outer dimensions and height relative to the scanner. A missing mass blocks inertia and reaction estimates. The example manifests have no measured centre of mass. The lab uses the centre of the load envelope as an explicit assumption. The study lets you move it and add payload.

For a new module, document the weighing configuration, tray dimensions, centre in the seat frame, overhangs, any geometry crossing the sensor plane, the usable lift range and power draw by mode. Check these against the completed assembly. A graphic showing a clear laser plane only tests one intersection.

## Frame and exchange model

The four `socket_0…3` frames on the V20 are ordered AG, AD, BG, BD. In metres their centres are (−0.770, +0.285), (−0.770, −0.285), (+0.770, +0.285), (+0.770, −0.285). A and B label the ends. G and D label the sides. The neutral seat is 0.5341 m high. Each 0.172 m foot has a 70 mm insertion envelope. The contact disk and cone are simplified cylinders. The example uses the V20 station at 0.740 m only. Do not apply it to the lower warehouse platform.

The virtual bay accepts either end when all four projected centres are within 25 mm of their targets. The base drops to −50 mm, rises to +33.9 mm, checks seat signals and staggered latches, identifies the device, then lifts to +60 mm. At return the module is supported before the data and power grant are withdrawn. Each latch and contact can be failed separately. The tray follows the station until mounted and follows the deck thereafter. Its pose is published in `odom` via `upper_tray` and `upper_load`. After separation consumers must use the current presence flag because TF listeners cache older transforms. RViz receives `/upper/markers`. The console animates additional task details.

The bay and latches are a state model. Collision, contact force, wiring, retention, power negotiation, seating friction and load stability require separate verification. The two and three-seat studies need different mechanical contracts.

## Build an independent module

The [scale manifest](../examples/scale.json) and [Python node](../examples/scale.py) implement a small example with no imports from HALF. Launch the device first in a sourced terminal, then the simulator in another one, from the repository root.

```bash
python3 examples/scale.py
# In the second terminal
ros2 launch half_sim sim.launch.py web:=true emulator:=false upper:="$PWD/examples/scale.json"
```

In **Énergie → Charge et pente**, set the extra load to 34 kg at rest. In **UpperHALF** press **Démarrer**. The device returns 34 kg and requests 24 W. Stop the Python device. Verify that the simulation detects missing replies and isolates its supply. Restart it and acknowledge the trip. The built-in modules require the default emulator again.

A manifest declares a unique lowercase ID, revision 1, `half-v20-4-point`, `simulation-only`, dimensions in metres and exactly one capability. Unknown weight and centre of mass remain null. The tray is 1.65–2.20 m long, 0.68–1.10 m wide and at most 0.10 m thick. The load fits the tray, with height up to 1.50 m. The passive carry example has no electrical contract. Powered devices need `half.sim/1` and finite standby and active budgets. To inspect static geometry generate a URDF with `python3 -m half_description.model --profile v20 --module examples/scale.json`. The historical `upper:=cargo` launch starts already attached. Other device IDs or a manifest path request a pickup at launch.

## half.sim/1 message exchange

The base publishes `/upper/request` only after all four seats and locks. The device replies on `/upper/feedback`. Both are UTF-8 JSON in `std_msgs/msg/String`. This is a public simulation protocol. No supplier payload or hardware frame is encoded.

1. Copy the ID, revision, protocol, session, sequence, job and action from the request. The session changes during recovery. The mount ID persists until separation. Request fields also include the virtual range in metres, extra payload mass and the two energy balances.
2. Return the declared capability, a finite `draw_w`, a boolean `done` and a small `reading` object of at most 12 numeric or boolean values. During identify, request zero watts. During idle, stay within standby. During the capability, stay within the declared budget. A new job number starts a new operation.
3. At roughly 10 Hz the simulator checks for a newer response to a pending request. It ignores duplicates, old sessions, superseded jobs and expired requests. Identification expires after 2.5 s. A gap over 650 ms after a valid reply interrupts the service. Missing contact, lost lock, incompatible identity and excessive load also interrupt it.
4. Subscribe to `/upper/state` for individual contacts, locks, data status, power, job, readings, feedback age and faults. Correlate with `/half/power` using the shared sample number. Neither telemetry nor equipment messages grant new motion authority.

The local HTTP console accepts a restricted set of lab commands only. Keep the ROS domain separate from any hardware. The test scripts use simulation domains of their own.

## Read the exchange log

Open **Workshops → Log** during or after an exchange in the same simulation. In the ROS console use **Ateliers → Journal** or inspect `/half/timeline`. The last 48 transitions preserve individual states for AG, AD, BG, BD. Read the temperature field and power draw on the same row as the lock and data flags in the exported JSON. Trigger a simulated contact loss during cooling, look for the isolated state and verify that recovery alone leaves the job interrupted. [Timeline and replay formats](WORKSHOP.md) use separate version identifiers.
