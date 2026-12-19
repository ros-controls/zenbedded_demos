Tier 2: binary payloads
#######################

This sample exchanges raw Zenoh payloads using the generated
`interface layout <config/interface_schema.yaml>`_. On little-endian native_sim hosts:

* ``tier2/cmd``: two float64 values, left and right velocity (rad/s).
* ``tier2/state``: four float64 values, left position (rad), left velocity (rad/s),
  right position (rad), right velocity (rad/s).

Building and running
********************

Use the `workspace setup and router instructions <../README.md>`_. From the repository root:

.. code-block:: sh

   west build -b native_sim/native/64 -S zenbedded-native-sim -d build/tier2 zenbedded_demo_tier2
   build/tier2/zephyr/zephyr.exe

In a Python console with ``eclipse-zenoh==1.9.0``, connect to the same router:

.. code-block:: python

   import struct
   import zenoh

   config = zenoh.Config.from_json5('{mode: "client", connect: {endpoints: ["tcp/127.0.0.1:7447"]}}')
   session = zenoh.open(config)
   publisher = session.declare_publisher('tier2/cmd')

Once ``publisher.matching_status.matching`` is true, send a command:

.. code-block:: python

   publisher.put(struct.pack('<2d', 2.0, -1.0))

Send ``publisher.put(struct.pack('<2d', 0.0, 0.0))`` to stop, then call ``session.close()``.
The simulator logs positions once per second. Before the first command it prints::

   Position (rad): motor_left=0.00 motor_right=0.00