# UpperHALF · module developer contract 0.1

HALF supplies mobility. UpperHALF supplies the job. A partner can build a passive rack, a mail carrier, a tool cart, an instrument package or a cabin on a compatible interface. Reusing the module across different bases is an objective. Every pairing needs explicit compatibility.

## Run the first module

```bash
ros2 launch half_sim sim.launch.py profile:=v20 upper:=cargo web:=true
```

Copy [cargo.json](../src/half_description/modules/cargo.json) and change the module id and dimensions. Pass `upper:=/absolute/path/to/my_module.json` to the same launch. The example creates `upper_tray` and `upper_load` frames. A V20 module on a tricycle is rejected. Test your own file with `python3 -m half_description.model --profile v20 --module my_module.json > my_module.urdf`.

The loader checks the interface revision, simulation marker and geometric bounds. Only the tray and load envelopes affect the model. The remaining fields record intent. Use `null` when mass, centre of mass, power or data protocol are unknown. Supply a position vector in metres relative to `upper_tray` for a measured centre of mass. Never interpret missing data as zero. The demo limits tray length to 1.65–2.20 m and width to .68–1.10 m, with a positive thickness up to .10 m. These are software bounds for this example.

## What connects

| Interface | Model today | Next evidence |
|---|---|---|
| Feet | `deck → upper_mount → socket_0…3` at (−.770, +.285), (−.770, −.285), (+.770, +.285), (+.770, −.285) m | Measure repeatability and accumulated tolerance. Verify individual seating. |
| Support | Seat plane .5341 m at neutral, foot .172 m, tray underside .7061 m. The cylindrical 70 mm insertion envelope represents a recessed cone and contact disk. | Verify load path, lift under load, retention, deflection, lateral clearance and extraction. |
| Energy | Metadata only | Define voltage range, available current, isolation, mating sequence, protective devices, heat and shutdown with the electrical team. |
| Data | Metadata only | Specify identity, revision, capabilities, state freshness, compatibility, diagnostics and failure semantics. The ROS 2 graph is the development interface. MQTT is a possible fleet gateway. |
| Load | Visual envelope | Measure mass, centre of gravity, dynamic envelope and stability in every direction. |

## Proposed exchange cycle

A station supports the tray edges while HALF moves under the tray. In the V20 study the station surface is .740 m, about 34 mm above the neutral underside. The compact hall study uses .5626 m. Do not mix the two stations. The large V20 tyres and the example station must be checked together. No station collision or retention physics are simulated.

1. Reserve the bay, identify the module, verify a compatible base and plan a clear approach from the chosen end.
2. Approach low, align every socket, stop and request transfer. The base must not infer that a lock is closed from deck height alone.
3. Raise to seating, verify each contact, confirm retention and only then authorize data and power where needed.
4. Read the load and capability envelope, check stability constraints, request travel authority, transport and monitor.
5. Park over the supports, verify load transfer, disable energy, release, lower, verify separation and retreat. On disagreement hold the state and request an operator.

Future interface proposal: an interruptible dock action with phase feedback and a module state containing identity, presence, individual lock feedback, readiness, fault and timestamp. Include tests for wrong version, partial engagement, unexpected load, missing heartbeat, blocked withdrawal and cancellation at every phase. This release attaches geometry at launch only.
