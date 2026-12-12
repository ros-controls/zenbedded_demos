// Copyright 2026 ros-controls
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

#include <time.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <cmath>
#include <zenbedded_common/network.hpp>
#include <zenbedded_rcl/codecs.hpp>
#include <zenbedded_rcl/zenbedded_client.hpp>

#include "transport.hpp"

LOG_MODULE_REGISTER(transport, LOG_LEVEL_INF);

namespace
{
ZenbeddedClient<JointStateCodec, JointCommandCodec> client;
const char * state_joints[] = {"left_wheel_joint", "right_wheel_joint", "range_joint"};
const char * command_joints[] = {"left_wheel_joint", "right_wheel_joint"};
}  // namespace

int transport_init(uint32_t publish_hz)
{
  JointStateCodec::InitParams state_params{
    .frame_id = "",
    .joint_names = state_joints,
    .num_joints = 3,
  };
  JointCommandCodec::InitParams cmd_params{
    .frame_id = "",
    .joint_names = command_joints,
    .num_joints = 2,
    .interface_name = "velocity",
  };
  char locator[32];
  zenbedded::common::get_usb_peer_locator(ZENBEDDED_DEFAULT_LOCATOR, locator, sizeof(locator));
  while (true)
  {
    LOG_INF("Connecting to Zenoh at %s", locator);
    int ret = client.init(publish_hz, state_params, cmd_params, locator);
    if (ret == 0)
    {
      return 0;
    }
    LOG_WRN("Zenoh connection failed: %d, retrying in 1 s", ret);
    k_sleep(K_SECONDS(1));
  }
}

void transport_write_state(const GearmotorState & s)
{
  timespec ts{};
  clock_gettime(CLOCK_REALTIME, &ts);
  const double positions[3] = {s.left_position, s.right_position, s.range};
  const double velocities[3] = {s.left_velocity, s.right_velocity, 0.0};
  client.write_state(JointStateCodec::Value{
    .stamp_sec = static_cast<int32_t>(ts.tv_sec),
    .stamp_nanosec = static_cast<uint32_t>(ts.tv_nsec),
    .positions = positions,
    .velocities = velocities,
    .efforts = nullptr,
  });
}

bool transport_read_velocity_command(double & left, double & right)
{
  double values[2] = {left, right};
  JointCommandCodec::Value cmd{.stamp_sec = 0, .stamp_nanosec = 0, .values = values};
  if (!client.read_command(cmd))
  {
    return false;
  }
  left = values[0];
  right = values[1];
  return true;
}

uint32_t transport_command_count() { return client.accepted_command_count(); }
