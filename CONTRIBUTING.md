# Contribute to HALF

Start with a need you have seen in the field, an observation in the [browser simulator](https://www.halfplatform.com/ros2/lab?lang=en&model=v20) or a change you want to test. A drawing, a measurement or a clearer nonverbal cue can be useful before anyone writes code.

[Try a ten-minute character or engineering exercise](docs/CONTRIBUTIONS.md) · [Run a study](docs/WORKSHOP.md)

## From a conversation to a reproducible test

On [HALF’s Discord](https://discord.gg/JHdwrA8pCT), discuss ideas in the relevant channel and share experiments in `#essais`. On GitHub, [look for a related issue](https://github.com/dcarvalho-maker/half_ros2/issues) or [open one](https://github.com/dcarvalho-maker/half_ros2/issues/new) in English or French. Discord is optional. Summarize the experiment in the issue so others can reproduce it without access to the chat. Share the issue link back in the channel.

* **Question** — What job should the mule do, and who needs it?
* **Setup** — Give the profile, module and starting state. Include the simulator URL or the Git revision and ROS distribution.
* **Steps** — List the controls or commands in order.
* **Evidence** — Describe what you expected, what you observed and how to tell whether a change works. Use SI units. Distinguish a simulation from a physical measurement. Remove personal data from any trace or screenshot.

For example, can someone tell that HALF is waiting for a group member with the sound muted? Try `pack.wait` and `pack.reunited` from the [companion guide](docs/COMPANION.md#try-a-conversation). Ask what each signal means before explaining it. Report which cues were confused, without identifying anyone.

## Propose a change

1. Fork the repository, create a branch and reproduce the behavior in simulation.
2. Keep changes in the package that owns the contract. For a passive tray start with [cargo.json](src/half_description/modules/cargo.json). For a powered device try the [external scale](docs/UPPERHALF.md#build-an-independent-module). A new motion planner should publish to the gated mission channel.
3. Add a test and run the [build and smoke checks](README.md#check-a-change). Include a command that another contributor can run.
4. Open a pull request and link the issue. Identify assumptions and unresolved physical risks. State which checks actually ran. If the discussion started on Discord, share the pull request there so another contributor can repeat the test.

A useful first pull request can test an A-end approach, add an UpperHALF profile with explicit unknowns, test loss of a group member or make a cue easier to understand without audio. See the [roadmap](docs/ROADMAP.md).

Respect operators and other contributors. Do not commit credentials, private models, personal imagery or unlicensed files. Contributions to the original code and simplified models use the project’s Apache 2.0 license. Keep third-party notices intact.
