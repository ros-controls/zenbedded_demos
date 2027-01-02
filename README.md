# zenbedded_demos

Demo applications for [Zenbedded](https://github.com/ros-controls/zenbedded), showing Zephyr-based microcontrollers as first-class `ros2_control` hardware communicating over Zenoh.

## Demos

- [Example 1: Servo Joint](example_1/doc/userdoc.rst) — ESP32-S3 hobby servo demo with Tier 1 (`JointCommand`) and Tier 2 (`ros2_control` + JointTrajectoryController) position sweep.

## Workspace

This repository is a Zephyr workspace manifest repo. Use it with `west`:

```bash
mkdir -p ~/zenbedded_ws && cd ~/zenbedded_ws
west init -m https://github.com/ros-controls/zenbedded_demos
west update
```

See the demo docs for firmware build/flash and host launch instructions.

ROS 2 Distro | Branch | Build status | Documentation
:----------: | :----: | :----------: | :-----------:
**Rolling** | [`master`](https://github.com/ros-controls/zenbedded_demos/tree/master) | [![Rolling Binary Build](https://github.com/ros-controls/zenbedded_demos/actions/workflows/rolling-binary-build.yml/badge.svg?branch=master)](https://github.com/ros-controls/zenbedded_demos/actions/workflows/rolling-binary-build.yml?branch=master) | [Documentation](https://control.ros.org/rolling/doc/zenbedded_demos/doc/index.html)
**Lyrical** | [`master`](https://github.com/ros-controls/zenbedded_demos/tree/master) | [![Lyrical Binary Build](https://github.com/ros-controls/zenbedded_demos/actions/workflows/lyrical-binary-build.yml/badge.svg?branch=master)](https://github.com/ros-controls/zenbedded_demos/actions/workflows/lyrical-binary-build.yml?branch=master) <br> [![Pre-Commit - Lyrical](https://github.com/ros-controls/zenbedded_demos/actions/workflows/lyrical-pre-commit.yml/badge.svg?branch=master)](https://github.com/ros-controls/zenbedded_demos/actions/workflows/lyrical-pre-commit.yml?branch=master) | [Documentation](https://control.ros.org/lyrical/doc/zenbedded_demos/doc/index.html)
