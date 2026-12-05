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

import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

XACRO = Path(__file__).resolve().parents[1] / "urdf" / "gearmotor.urdf.xacro"


def render(tier):
    out = subprocess.run(
        ["xacro", str(XACRO), f"tier:={tier}"], check=True, capture_output=True, text=True
    ).stdout
    return ET.fromstring(out).find("ros2_control")


def hardware(tier):
    hw = render(tier).find("hardware")
    return hw.findtext("plugin"), {p.get("name"): p.text for p in hw.findall("param")}


def test_tier2_plugin():
    plugin, params = hardware(2)
    assert plugin == "zenbedded_hardware_interface/ZenbeddedHardware"
    assert params["zenoh_endpoint"] == "tcp/127.0.0.1:7447"
    assert params["state_topic"] == "zenbedded/gearmotor/state"
    assert params["command_topic"] == "zenbedded/gearmotor/cmd"
    assert params["schema_path"].endswith("config/interface_schema.yaml")


def test_tier1_plugin():
    plugin, params = hardware(1)
    assert plugin == "joint_command_topic_hardware_interface/JointCommandTopicSystem"
    assert params["joint_states_topic"] == "/zenbedded/gearmotor/joint_states"
    assert params["joint_commands_topic"] == "/zenbedded/gearmotor/joint_commands"
    assert params["trigger_joint_command_threshold"] == "-1"


def test_interfaces_both_tiers():
    for tier in (1, 2):
        joints = {j.get("name"): j for j in render(tier).findall("joint")}

        def names(joint, kind):
            return [i.get("name") for i in joints[joint].findall(kind)]

        assert names("motor_joint", "state_interface") == ["position", "velocity"]
        assert names("motor_joint", "command_interface") == ["velocity"]
        assert names("range_joint", "state_interface") == ["position"]
        assert names("range_joint", "command_interface") == []
