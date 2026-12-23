# Example 1: Servo Joint

## Wiring (ESP32-S3 DevKitC)

| Servo | ESP32-S3 |
| --- | --- |
| Signal (orange/yellow) | GPIO4 |
| VCC (red) | 5V (external recommended) |
| GND (brown/black) | GND (common) |

![Pinout](doc/pinout.jpg)

## Build firmware

Tier 1 uses typed ROS 2 `JointCommand`/`JointState` messages; Tier 2 uses the packed `ros2_control` interface schema. The `cdc-ecm` and `wifi` snippets select the Zenoh transport and can be used with either tier. Both firmware apps try USB CDC ECM first when it is enabled, then Wi-Fi.

Tier 1 build with USB CDC ECM:
```bash
west build -b esp32s3_devkitc/esp32s3/procpu zenbedded_demos/example_1/example_1_tier1 -p always -S cdc-ecm
west flash
```

Tier 2 build with Wi-Fi:
```bash
west build -b esp32s3_devkitc/esp32s3/procpu zenbedded_demos/example_1/example_1_tier2 -p always -S wifi
west flash
```

For Wi-Fi builds, set credentials in the Zephyr shell:
```text
wifi cred add -s "<SSID>" -k 1 -p "<PASS>"
wifi cred auto_connect
```
Set `CONFIG_ZENBEDDED_ZENOH_LOCATOR="<HOST_IP>:7447"` in the firmware `prj.conf` and `zenoh_endpoint` to `tcp/<HOST_IP>:7447` in `example_1_ros/urdf/example_1.urdf`, where `<HOST_IP>` is the host running the Zenoh router.

## Host

Start the Zenoh router:
```bash
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
ros2 run rmw_zenoh_cpp rmw_zenohd
```

Build and source the workspace:
```bash
cd <ros2_ws>
colcon build --packages-select zenbedded_example_1 zenbedded_hardware_interface
source install/setup.bash
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
```

Both launches sweep between 0 and pi radians by default.

Tier 1 publishes `JointCommand` directly and plots command/state:
```bash
ros2 launch zenbedded_example_1 example_1_tier1.launch.xml
```

Tier 2 uses `ros2_control`, `zenbedded_hardware_interface`, and a JTC action client:
```bash
ros2 launch zenbedded_example_1 example_1_tier2.launch.xml
```

Disable automatic sweeping with `use_sweep:=false` for manual commands. Run each launch in one terminal, then the command below in a second terminal.

Manual Tier 1 command (radians):
```bash
ros2 launch zenbedded_example_1 example_1_tier1.launch.xml use_sweep:=false
```
```bash
ros2 topic pub -1 /zenbedded/example_1/cmd control_msgs/msg/JointCommand "{header: {frame_id: 'servo_joint'}, joint_names: ['servo_joint'], interface_name: 'position', values: [1.57]}"
```

Manual Tier 2 command (radians, via JTC):
```bash
ros2 launch zenbedded_example_1 example_1_tier2.launch.xml use_sweep:=false
```
```bash
ros2 action send_goal /servo_position_controller/follow_joint_trajectory control_msgs/action/FollowJointTrajectory "{trajectory: {joint_names: ['servo_joint'], points: [{positions: [1.57], time_from_start: {sec: 1}}]}}"
```
