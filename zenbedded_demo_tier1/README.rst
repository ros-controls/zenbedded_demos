Tier 1: ROS 2 joint messages
############################

This sample publishes ``sensor_msgs/msg/JointState`` on ``/joint_states`` and receives
``control_msgs/msg/JointCommand`` on ``/joint_commands``. Positions are in radians,
velocities in rad/s and timestamps use simulator uptime. Efforts remain zero.

Building and running
********************

Use the `workspace setup and router instructions <../README.md>`_. From the repository root:

.. code-block:: sh

   west build -b native_sim/native/64 -S zenbedded-native-sim -d build/tier1 zenbedded_demo_tier1
   build/tier1/zephyr/zephyr.exe

In a ROS 2 terminal, use the joint order, frame and interface below to match the CDR layout:

.. code-block:: sh

   export RMW_IMPLEMENTATION=rmw_zenoh_cpp ROS_DOMAIN_ID=0
   ros2 topic pub --once /joint_commands control_msgs/msg/JointCommand \
     '{header: {frame_id: base_link}, joint_names: [motor_left, motor_right], interface_name: velocity, values: [2.0, -1.0]}'

Repeat with ``values: [0.0, 0.0]`` to stop. The simulator logs positions once per second.
Before the first command it prints::

   Position (rad): motor_left=0.00 motor_right=0.00