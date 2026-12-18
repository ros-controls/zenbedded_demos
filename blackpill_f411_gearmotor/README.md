# Black Pill F411 diff drive with zenbedded

A two-wheel robot on an STM32F411 Black Pill. It runs two geared DC motors with encoders, a VL53L0X range sensor and a GY-87 IMU board (MPU6050 used, compass not yet).
ros2_control talks to it through zenbedded Tier 2 over USB (CDC-NCM) and Zenoh.

The ROS host is a laptop for bench tests, or a Raspberry Pi Zero 2 W on the robot.

| Part | Where |
|---|---|
| Wiring | `docs/wiring/WIRING.md`, diagram `docs/wiring/breadboard.png`, stripboard `docs/wiring/stripboard.png` |
| Firmware | `firmware/` (Zephyr, built in the dev container from `compose.yaml`) |
| ROS package | `ros/` (controller_manager, diff_drive_controller, imu and range broadcasters) |
| Laptop as host | `LAPTOP_TEST.md` |
| Pi as host | `pi/README.md` |
| Fake MCU for tests without hardware | `tools/fake_mcu.py` |

## Interfaces

All values are float64, defined in `ros/config/interface_schema.yaml`.

- State: left and right wheel position and velocity, IMU orientation, angular velocity and linear acceleration, range.
- Command: left and right wheel velocity.
- Topics: `zenbedded/diffdrive/state` and `zenbedded/diffdrive/cmd`.

## Firmware builds

| Host | Build |
|---|---|
| Pi | `-DEXTRA_CONF_FILE=tier2.conf`. The Black Pill connects to `192.0.2.1:7447`. |
| Laptop | `-DEXTRA_CONF_FILE="tier2.conf;laptop.conf"`. Port 7449, because 7447 is often taken on a dev machine. |

The IMU is the MPU6050 on a GY-87, at 0x68 on I2C1. It is on by default. Build with `-DCONFIG_GEARMOTOR_IMU=n` to drop it. If it is missing at boot, the firmware sends zeros. See `docs/wiring/WIRING.md` for the compass.

## Status

- Firmware builds, unit tests pass. It has not run on the board yet.
- The ROS side runs on the laptop with mock hardware and with the fake MCU.
- The firmware needs the zenbedded branch `tier2-dotted-field-names` for the IMU field names. `west.yml` still pins `68f2ff5`, so `west update` breaks the build until that branch is merged and the pin moves.
- Start the board before the ROS launch. Until the first state arrives, the wheel positions are NaN and diff_drive_controller stays inactive.
- On bring-up, check wheel directions with `CONFIG_GEARMOTOR_MOTOR_ENABLE=n` first. The right-side invert settings and the PID gains are guesses.
