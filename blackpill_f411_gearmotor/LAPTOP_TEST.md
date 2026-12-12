# Laptop test

How to run the diff-drive ROS stack on a laptop.
Everything runs inside the dev container (`docker compose run --rm dev bash`, or `docker exec` into a running one).

Port 7447 may already be taken on the laptop. These steps use a Zenoh router on port 7449.

## Set up the shell

Build the package:

```sh
. /opt/ros/lyrical/setup.sh
colcon build --build-base /ws/colcon/build --install-base /ws/colcon/install \
  --base-paths /ws/blackpill_f411_gearmotor/ros /ws/modules/lib/zenbedded/zenbedded_hardware_interface /ws/colcon/src \
  --packages-up-to zenbedded_blackpill_gearmotor
```

Use this environment in every ROS shell:

```sh
. /opt/ros/lyrical/setup.sh
. /ws/colcon/install/setup.sh
export RMW_IMPLEMENTATION=rmw_zenoh_cpp ROS_DOMAIN_ID=77
export ZENOH_CONFIG_OVERRIDE='connect/endpoints=["tcp/127.0.0.1:7449"];scouting/multicast/enabled=false'
```

## Start the router

```sh
ZENOH_CONFIG_OVERRIDE='listen/endpoints=["tcp/0.0.0.0:7449"];scouting/multicast/enabled=false' \
  ros2 run rmw_zenoh_cpp rmw_zenohd
```

Keep it running for all tests below.

## Mock hardware

No board and no fake MCU. `mock_components/GenericSystem` integrates the wheel commands. The IMU reads orientation w=1 and z acceleration 9.81. The range reads 1.0 m.

```sh
ros2 launch zenbedded_blackpill_gearmotor gearmotor.launch.py mock:=true
```

Check it:

```sh
ros2 control list_controllers
ros2 topic pub -r 10 /diff_drive_controller/cmd_vel geometry_msgs/msg/TwistStamped \
  "{header: {frame_id: base_link}, twist: {linear: {x: 0.1}}}"
ros2 topic echo /diff_drive_controller/odom --field pose.pose.position
ros2 topic echo /imu_sensor_broadcaster/imu
ros2 topic echo /range_sensor_broadcaster/range
```

All three controllers should be `active` and odom x should grow by 0.1 m/s.

## Tier 2 with the fake MCU

`tools/fake_mcu.py` acts like the Tier 2 firmware. It reads wheel velocity commands, integrates them into positions, and sends the state at 100 Hz. The IMU is zero with orientation w=1. The range is 0.5 m.

```sh
python3 /ws/blackpill_f411_gearmotor/tools/fake_mcu.py
ros2 launch zenbedded_blackpill_gearmotor gearmotor.launch.py zenoh_endpoint:=tcp/127.0.0.1:7449
```

Use the same checks as for mock hardware.

Start the fake MCU or the board before the launch.
Without it the hardware still activates, but all state interfaces read NaN until the first state arrives.
diff_drive_controller then fails on the NaN wheel positions and stays inactive.
Re-activate it once state flows: `ros2 control set_controller_state diff_drive_controller active`.
If the fake MCU stops for more than 200 ms (`state_timeout_ms`), the hardware goes to error and the controller manager deactivates the controllers.

## Tier 2 with the real board

Not tried yet.

1. Build the firmware with the laptop locator, so the board connects to port 7449:

   ```sh
   west build -p always -b blackpill_f411ce -d build/tier2_laptop blackpill_f411_gearmotor/firmware \
     -- -DEXTRA_CONF_FILE="tier2.conf;laptop.conf"
   west flash -d build/tier2_laptop -r openocd
   ```

2. Plug in the board's USB. The board runs a DHCP server and gives the laptop `192.0.2.1`. NetworkManager picks it up on the new `enx…` interface if the connection uses DHCP (`ipv4.method auto`). Check with `nmcli device show <interface>`.
3. Start the router as above. It listens on all addresses, so the board reaches it at `192.0.2.1:7449`.
4. Launch with `zenoh_endpoint:=tcp/127.0.0.1:7449`, the same as for the fake MCU.

Lift the wheels off the ground for the first run.
