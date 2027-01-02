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
WHEELS = ["left_wheel_joint", "right_wheel_joint"]
IMU = [
    f"{group}.{axis}"
    for group, axes in (
        ("orientation", "xyzw"),
        ("angular_velocity", "xyz"),
        ("linear_acceleration", "xyz"),
    )
    for axis in axes
]


def render(*args):
    out = subprocess.run(
        ["xacro", str(XACRO), *args], check=True, capture_output=True, text=True
    ).stdout
    return ET.fromstring(out)


def hardware(*args):
    hw = render(*args).find("ros2_control/hardware")
    return hw.findtext("plugin"), {p.get("name"): p.text for p in hw.findall("param")}


def names(element, kind):
    return [i.get("name") for i in element.findall(kind)]


def components(*args):
    rc = render(*args).find("ros2_control")
    return (
        {j.get("name"): j for j in rc.findall("joint")},
        {s.get("name"): s for s in rc.findall("sensor")},
    )


def test_tier2_plugin():
    plugin, params = hardware("tier:=2")
    assert plugin == "zenbedded_hardware_interface/ZenbeddedHardware"
    assert params["zenoh_endpoint"] == "tcp/127.0.0.1:7447"
    assert params["state_topic"] == "zenbedded/diffdrive/state"
    assert params["command_topic"] == "zenbedded/diffdrive/cmd"
    assert params["schema_path"].endswith("config/interface_schema.yaml")


def test_zenoh_endpoint_arg():
    _, params = hardware("zenoh_endpoint:=tcp/127.0.0.1:7449")
    assert params["zenoh_endpoint"] == "tcp/127.0.0.1:7449"


def test_tier1_plugin():
    plugin, params = hardware("tier:=1")
    assert plugin == "joint_command_topic_hardware_interface/JointCommandTopicSystem"
    assert params["joint_states_topic"] == "/zenbedded/gearmotor/joint_states"
    assert params["joint_commands_topic"] == "/zenbedded/gearmotor/joint_commands"
    assert params["trigger_joint_command_threshold"] == "-1"


def test_mock_plugin():
    for tier in (1, 2):
        plugin, params = hardware("mock:=true", f"tier:={tier}")
        assert plugin == "mock_components/GenericSystem"
        assert params["calculate_dynamics"] == "true"


def test_wheels_all_variants():
    for args in (["tier:=1"], ["tier:=2"], ["mock:=true"]):
        joints, _ = components(*args)
        for wheel in WHEELS:
            assert names(joints[wheel], "state_interface") == ["position", "velocity"]
            assert names(joints[wheel], "command_interface") == ["velocity"]


def test_sensors_match_schema():
    for args in (["tier:=2"], ["mock:=true"]):
        joints, sensors = components(*args)
        assert set(joints) == set(WHEELS)
        assert names(sensors["imu"], "state_interface") == IMU
        assert names(sensors["range_sensor"], "state_interface") == ["range"]


def test_tier1_range_joint_no_imu():
    joints, sensors = components("tier:=1")
    assert sensors == {}
    assert names(joints["range_joint"], "state_interface") == ["position"]


def test_mock_initial_values():
    _, sensors = components("mock:=true")
    imu = {i.get("name"): i.findtext("param") for i in sensors["imu"].findall("state_interface")}
    assert imu["orientation.w"] == "1.0"
    assert sensors["range_sensor"].find("state_interface").findtext("param") == "1.0"


def test_frames():
    joints = {j.get("name"): j for j in render().findall("joint")}
    assert joints["left_wheel_joint"].get("type") == "continuous"
    assert joints["right_wheel_joint"].get("type") == "continuous"
    assert joints["imu_joint"].find("child").get("link") == "imu_link"
    assert joints["range_joint"].find("child").get("link") == "range_link"
