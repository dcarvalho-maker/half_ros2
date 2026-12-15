# Drive and energy lab

The same clock advances the simulated wheel positions and energy ledger. This makes it possible to compare two missions with different payloads or UpperHALF devices. Results are hypothetical. There is no connection to a motor, charger or battery.

![Power distribution during a simulated cold run](energy.jpg)

## Run a comparison

Start with the [installation](../README.md) and a fresh simulation, then open the **Énergie** tab. In a second sourced terminal inspect the power state.

```bash
ros2 launch half_sim sim.launch.py profile:=v20 web:=true packs:=4 pack_wh:=1000
```

```bash
ros2 topic echo --once /half/power
ros2 topic echo --once /battery_state
ros2 topic echo --once /diagnostics
```

1. Observe the 42 W base overhead with no motion. Engage the cold box at the bay using **UpperHALF → Accoupler**. Check four valid seats, identification and 8 W standby.
2. Select **Activer le froid**. At the beginning of a fresh trial, the device requests 180 W. Total idle demand reaches 222 W. After the simulated box reaches 4 °C its draw falls to 36 W. These are illustrative loads.
3. Hold **B** on the energy tab. Compare the four shaft speeds, torque, input power and the power used by the payload. Release to stop. Repeat in direction A. Signed shaft speed and torque should reverse while energy drawn continues to increase.
4. Stop the job. At rest open **Charge et pente** and add a trial payload and uphill resistance. Compare the same run. Resetting the pose moves the coordinate origin for the test. It does not refill the batteries or clear a fault.
5. The automatic cold run reports incremental distance, battery Wh and the portion drawn by the box in `/upper/state` under `cycle`. A reported range is a constant-demand extrapolation for the present speed only.

## Inputs and provenance

The [editable scenario](../src/half_sim/config/energy.json) is installed in the package share directory. Supply an absolute path via `energy_config:=/path/to/energy.json` for another experiment. Keep the keys and units. Write down any changes with the results.

| Input | Default | Evidence and scope |
|---|---|---|
| MIC motor study | 2 kW per shaft over a 900 s reference window, 3 kW peak | Working inputs from design discussions. Confirm measurement point, curves, sustained and peak durations with the supplier. No indefinite continuous rating is assumed. |
| Transmission | 20 motor turns per wheel turn | Earlier reduction study. Test with measured ratio and losses. |
| Pack family | 1,000 or 1,300 Wh nominal per cartridge, one to eight of the same kind | Rounded study values for energy accounting. No pack discharge rating is inferred. |
| Installed group | Four by default on the V20, two on the V33 | A visual slot count such as the 14 faces on the V20 does not define active packs. Other profiles use up to four by default. Capacity in the virtual bank is independent of physical space. |
| Reference chassis | 110 kg before module and extra payload | Single example for comparisons. Other profiles need their own measured values. Unknown module mass remains unknown and is excluded from the estimate. |
| Trial electronics | 50.4 V constant, 42 W base, 35 W per steering joint in motion, 110 W lift overhead, 500 W module port | Synthetic assumptions. No actual pinout, bus voltage, contact rating or converter is specified. |
| Virtual trips | Above 3 kW, above 2 kW for over 5 s, at least 2 kW for over 900 s, or 85 °C | Scenario rules only. The 5 s duration, cooling, thermal mass, loss factors, temperatures and reserve thresholds are uncalibrated. |
| Charge | Initially 80%, warning at 15%, reserve at 5% | Illustrative operating policy. At reserve the simulated power bus stops supplying loads. |

## Calculation

The live driving model is kinematic. To compare descent, brake delay, holding, rollback and a full battery, open the [independent 4-wheel ramp study](WORKSHOP.md#ramp--one-fixed-downhill-direction). It uses its own assumptions and a fixed downhill direction. Results are separate from this energy ledger. The [energy model](../src/half_sim/half_sim/energy.py) calculates a steady resistance against travel, including on the way back. There is no gravity vector on the map. Define `g = grade_pct / 100` and `M = base_kg + known module kg + payload_kg`.

```text
resistance_N  = M × 9.81 × (rolling_coefficient + g) / sqrt(1 + g²)
shaft_rad_s   = wheel_rad_s × reduction
shaft_Nm      = sign(shaft_rad_s) × resistance_N × radius_m / (driven_count × reduction × gear_efficiency)
shaft_W       = abs(shaft_Nm × shaft_rad_s)
traction_W    = sum(shaft_W) / motor_efficiency
lift_W        = lift overhead while moving + upward speed × known lifted payload mass × 9.81
demand_W      = traction_W + steering_W + lift_W + electronics_W + upper_W
pack_Wh_used  = integral(pack_W × dt_s / 3600)
temperature_C += (loss_W − cooling_W_per_K × (temperature_C − ambient_C)) × dt_s / thermal_capacity_J_per_K
```

Four-wheel trials share resistance equally between four drives. The tricycle model assumes one driven B wheel. The free A pair still contributes joint feedback. Individual wheels rolling during steering can draw power even without body travel. Thermal state represents an illustrative motor lump. Battery temperature, motor current limits, acceleration, tyre slip, regenerative braking, internal resistance, controller saturation, enforced braking and structural dynamics require further data.

Work is settled on accepted movement. A rejected step rolls back motion and clears command authority. The model still counts accepted stationary demand. Power and distance update at the simulator step, with a 100 ms maximum integration interval. A stalled process does not charge a missed wall-clock interval against the user. Message expiry uses monotonic time.

## Battery and module ledgers

The bank contains equalized virtual energy. A stationary hot exchange removes one cartridge at mean charge, inserts a same-family cartridge at the requested charge and redistributes Wh instantly. A single cartridge cannot be exchanged hot. A disconnected group may be reconfigured offline. The `added_wh` ledger records net changes, including swaps and fault injections. Check `remaining_wh + spent_wh = initial_wh + added_wh`.

**Reserve module** supplies part of the virtual demand from an independent 800 Wh reservoir and accounts for 90% transfer efficiency. **Relay module** feeds an independent 1,000 Wh virtual receiver with the same example efficiency. Disconnecting and reconnecting does not refresh these stores. These examples do not parallel different pack families. Overload, timeouts and loss of contacts isolate the module. Neither a real pack swap sequence nor proprietary BMS synchronization is implemented.

The [ROS BatteryState definition](https://github.com/ros2/common_interfaces/blob/jazzy/sensor_msgs/msg/BatteryState.msg) uses a fraction for charge percentage and negative current for discharge. The example uses its virtual constant voltage to convert Wh to Ah. Temperature remains unknown. See [systems](SYSTEMS.md) for link failures and [the command reference](UPPERHALF.md) for tests.
