import time

import pytest


def check_motion(send, receive):
    def wait_for(velocities, command=False):
        deadline = time.monotonic() + 10
        latest = None
        while time.monotonic() < deadline:
            if command:
                send(velocities)
            latest = receive()
            if latest is not None and latest[1] == velocities:
                return latest[0]
        pytest.fail(f'Expected velocities {velocities}, last state: {latest}')

    stopped = (0.0, 0.0)
    moving = (2.0, -1.0)
    assert wait_for(stopped) == (0.0, 0.0)
    start = wait_for(moving, command=True)
    for _ in range(10):
        position = wait_for(moving)
    assert position[0] > start[0]
    assert position[1] < start[1]
    assert position[0] == pytest.approx(-2 * position[1])
    final = wait_for(stopped, command=True)
    for _ in range(10):
        assert wait_for(stopped) == pytest.approx(final)