#!/usr/bin/env python3
# Copyright 2026 ros-controls
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Stand-in for the Tier 2 diff-drive firmware, so the ROS side runs without a board.

Wire format (zenbedded Tier 2): raw key expressions, no ROS domain prefix and no attachment.
Payloads are the packed structs generated from ros/config/interface_schema.yaml:
float64 little endian, fields in schema order.
"""

import argparse
import json
import struct
import threading
import time

import zenoh

STATE = struct.Struct("<15d")
COMMAND = struct.Struct("<2d")
assert STATE.size == 120 and COMMAND.size == 16


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--endpoint", default="tcp/127.0.0.1:7449")
    parser.add_argument("--state-key", default="zenbedded/diffdrive/state")
    parser.add_argument("--command-key", default="zenbedded/diffdrive/cmd")
    parser.add_argument("--rate", type=float, default=100.0)
    parser.add_argument("--range", type=float, default=0.5, help="range in m, inf for no target")
    args = parser.parse_args()

    config = zenoh.Config()
    config.insert_json5("mode", '"client"')
    config.insert_json5("connect/endpoints", json.dumps([args.endpoint]))
    config.insert_json5("scouting/multicast/enabled", "false")

    command = [0.0, 0.0]
    lock = threading.Lock()

    def on_command(sample):
        payload = sample.payload.to_bytes()
        if len(payload) != COMMAND.size:
            print(f"dropping command of {len(payload)} bytes, expected {COMMAND.size}")
            return
        with lock:
            command[:] = COMMAND.unpack(payload)

    with zenoh.open(config) as session:
        session.declare_subscriber(args.command_key, on_command)
        pub = session.declare_publisher(args.state_key)
        position = [0.0, 0.0]
        period = 1.0 / args.rate
        next_tick = time.monotonic()
        last_print = 0.0
        while True:
            with lock:
                velocity = list(command)
            position = [p + v * period for p, v in zip(position, velocity)]
            imu = [0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
            pub.put(
                STATE.pack(
                    position[0], velocity[0], position[1], velocity[1], *imu, args.range
                )
            )
            if next_tick - last_print >= 1.0:
                print(f"cmd {velocity} pos {position}", flush=True)
                last_print = next_tick
            next_tick += period
            time.sleep(max(0.0, next_tick - time.monotonic()))


if __name__ == "__main__":
    main()
