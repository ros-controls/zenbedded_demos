import queue
import struct

import zenoh

from motors import check_motion


def test_tier2(router, dut):
    states = queue.Queue()
    with zenoh.open(zenoh.Config.from_file(router)) as session:
        publisher = session.declare_publisher('tier2/cmd')

        def send(velocities):
            publisher.put(struct.pack('<2d', *velocities))

        def receive():
            try:
                sample = states.get(timeout=0.1)
            except queue.Empty:
                return None
            left, left_speed, right, right_speed = struct.unpack('<4d', bytes(sample.payload))
            return (left, right), (left_speed, right_speed)

        with session.declare_subscriber('tier2/state', states.put):
            check_motion(send, receive)