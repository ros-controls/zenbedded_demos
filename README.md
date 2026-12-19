# Zenbedded demos

Two independent Zephyr applications simulate the same pair of motors at 100 Hz:

- [Tier 1: ROS 2 joint messages](zenbedded_demo_tier1/README.rst) uses CDR.
- [Tier 2: binary payloads](zenbedded_demo_tier2/README.rst) uses a generated packed layout.

## Build on Linux

Use a fresh west workspace, a Python virtual environment, the
[Zephyr host tools and SDK](https://docs.zephyrproject.org/4.4.0/develop/getting_started/index.html),
and a native C++ compiler. ROS 2 is not required to build the applications.
From the parent of this checkout, outside any existing west workspace:

```sh
pip install west
west init -l zenbedded_demos
west update
west zephyr-export
pip install -r external/zephyr/scripts/requirements.txt
cd zenbedded_demos
west build -b native_sim/native/64 -S zenbedded-native-sim -d build/tier1 zenbedded_demo_tier1
west build -b native_sim/native/64 -S zenbedded-native-sim -d build/tier2 zenbedded_demo_tier2
```

The shared snippet uses host sockets instead of a TAP interface. Both applications connect
to a Zenoh router at `tcp/127.0.0.1:7447`. Start one in a separate ROS 2 terminal:

```sh
source /opt/ros/jazzy/setup.bash
ros2 run rmw_zenoh_cpp rmw_zenohd
```

Run `build/tier1/zephyr/zephyr.exe` or `build/tier2/zephyr/zephyr.exe` from this directory.
See the individual guides for command examples. Both motors hold the last requested velocity
until another command arrives. Stop the simulation with Ctrl+C.

## End-to-end tests

Use ROS 2 with `rmw_zenoh_cpp`, `rclpy`, `sensor_msgs` and a version of `control_msgs`
providing `JointCommand`. Use a Python environment compatible with the ROS installation.
The tests start their own routers on separate loopback ports.

```sh
source /opt/ros/jazzy/setup.bash
pip install eclipse-zenoh==1.9.0
west twister -p native_sim/native/64 -T zenbedded_demo_tier1 -T zenbedded_demo_tier2
```

Twister enables the snippet automatically. Each test checks the initial state, commands
opposite velocities, checks relative displacement and verifies that a zero command stops motion.