# Contribute to HALF

Pick one reproducible experiment. Open an [issue](https://github.com/dcarvalho-maker/half_ros2/issues/new) in English or French with the profile, ROS distribution, starting state, command, expected result and observed result. Use SI units. Attach a minimal trace or screenshot without personal data.

1. Fork the repository, create a branch and reproduce the behavior in simulation.
2. Keep changes in the package that owns the contract. For a passive tray start with [cargo.json](src/half_description/modules/cargo.json). For a powered device try the [external scale](docs/UPPERHALF.md#build-an-independent-module). A new motion planner should publish to the gated mission channel.
3. Add a test and run the [build and smoke checks](README.md#check-a-change). Include a command that another contributor can run.
4. Open a pull request. Identify assumptions and unresolved physical risks. State which checks actually ran.

A useful first pull request can test an A-end approach, add an UpperHALF profile with explicit unknowns, test loss of a group member or make a cue easier to understand without audio. See the [roadmap](docs/ROADMAP.md).

Respect operators and other contributors. Do not commit credentials, private models, personal imagery or unlicensed files. Contributions to the original code and simplified models use the project’s Apache 2.0 license. Keep third-party notices intact.
