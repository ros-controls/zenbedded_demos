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

#include <zenbedded_transport/generated/interface_data.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <cmath>
#include <zenbedded_common/network.hpp>
#include <zenbedded_rcl/zenbedded_client.hpp>

#include "transport.hpp"

LOG_MODULE_REGISTER(transport, LOG_LEVEL_INF);

namespace
{
ZenbeddedClient<RawCodec<zenbedded_state_t>, RawCodec<zenbedded_command_t>> client;
}  // namespace

int transport_init(uint32_t publish_hz)
{
  char locator[32];
  zenbedded::common::get_usb_peer_locator(ZENBEDDED_DEFAULT_LOCATOR, locator, sizeof(locator));
  while (true)
  {
    LOG_INF("Connecting to Zenoh at %s", locator);
    int ret = client.init(publish_hz, locator);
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
  zenbedded_state_t state{};
  state.left_wheel_joint_position = s.left_position;
  state.left_wheel_joint_velocity = s.left_velocity;
  state.right_wheel_joint_position = s.right_position;
  state.right_wheel_joint_velocity = s.right_velocity;
  state.imu_orientation_w = 1.0;
  state.imu_angular_velocity_x = s.imu.angular_velocity[0];
  state.imu_angular_velocity_y = s.imu.angular_velocity[1];
  state.imu_angular_velocity_z = s.imu.angular_velocity[2];
  state.imu_linear_acceleration_x = s.imu.linear_acceleration[0];
  state.imu_linear_acceleration_y = s.imu.linear_acceleration[1];
  state.imu_linear_acceleration_z = s.imu.linear_acceleration[2];
  state.range_sensor_range = s.range;
  client.write_state(state);
}

bool transport_read_velocity_command(double & left, double & right)
{
  zenbedded_command_t cmd{};
  if (!client.read_command(cmd))
  {
    return false;
  }
  left = cmd.left_wheel_joint_velocity;
  right = cmd.right_wheel_joint_velocity;
  return true;
}

uint32_t transport_command_count() { return client.accepted_command_count(); }
