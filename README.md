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
