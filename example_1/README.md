# Example 1: Servo Joint

## Build firmware 
```bash
# Tier 1 (USB CDC ECM)
west build -b esp32s3_devkitc/esp32s3/procpu zenbedded_demos/example_1/example_1_tier1 -p always -S cdc-ecm
# Tier 2 (Wi-Fi)
west build -b esp32s3_devkitc/esp32s3/procpu zenbedded_demos/example_1/example_1_tier2 -p always -S wifi 
west flash
```

For Wi-Fi builds, set credentials in the Zephyr shell:
```text
wifi cred add -s "<SSID>" -k 1 -p "<PASS>"
wifi cred auto_connect
```
Set `CONFIG_ZENBEDDED_ZENOH_LOCATOR="<HOST_IP>:7447"` in `prj.conf` for Wi-Fi (default `127.0.0.1:7447`).

## Host

```bash
# Zenoh router
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
ros2 run rmw_zenoh_cpp rmw_zenohd
```

```bash
cd <ros2_ws>
colcon build --packages-select zenbedded_example_1 zenbedded_hardware_interface
source install/setup.bash
export RMW_IMPLEMENTATION=rmw_zenoh_cpp

# Tier 1: commander node publishes JointCommand, plots state/cmd
ros2 launch zenbedded_example_1 example_1.launch.py tier:=1

# Tier 2: ros2_control + zenbedded_hardware_interface
ros2 launch zenbedded_example_1 example_1.launch.py tier:=2
```

Manual command (Tier 1, radians):
```bash
ros2 topic pub -1 /zenbedded/example_1/cmd control_msgs/msg/JointCommand "{header: {frame_id: 'servo_joint'}, joint_names: ['servo_joint'], interface_name: 'position', values: [1.57]}"
```
