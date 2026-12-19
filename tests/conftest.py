import json
import os
import re
import subprocess
import time
from pathlib import Path

import pytest
from ament_index_python.packages import get_package_prefix


@pytest.fixture(autouse=True)
def router(tmp_path, monkeypatch, device_object):
    executable = Path(get_package_prefix('rmw_zenoh_cpp')) / 'lib/rmw_zenoh_cpp/rmw_zenohd'
    config = tmp_path / 'router.json5'
    config.write_text(json.dumps({
        'mode': 'router',
        'listen': {'endpoints': ['tcp/127.0.0.1:0']},
        'scouting': {'multicast': {'enabled': False}, 'gossip': {'enabled': False}},
    }))
    log = tmp_path / 'router.log'
    with log.open('w') as output, subprocess.Popen(
        [executable], stdout=output, stderr=subprocess.STDOUT,
        env={**os.environ, 'ZENOH_ROUTER_CONFIG_URI': str(config)},
    ) as process:
        try:
            deadline = time.monotonic() + 10
            while process.poll() is None and time.monotonic() < deadline:
                match = re.search(r'Zenoh can be reached at: tcp/127\.0\.0\.1:(\d+)', log.read_text())
                if match:
                    break
                time.sleep(0.05)
            else:
                pytest.fail(f'Router did not start: {log.read_text()}')

            port = match.group(1)
            session = tmp_path / 'session.json5'
            session.write_text(json.dumps({
                'mode': 'client', 'connect': {'endpoints': [f'tcp/127.0.0.1:{port}']},
            }))
            monkeypatch.setenv('ZENOH_SESSION_CONFIG_URI', str(session))
            monkeypatch.setenv('RMW_IMPLEMENTATION', 'rmw_zenoh_cpp')
            monkeypatch.setenv('ROS_DOMAIN_ID', '0')
            monkeypatch.setitem(device_object.process_kwargs['env'], 'ZENBEDDED_ZENOH_PORT', port)
            yield str(session)
        finally:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()