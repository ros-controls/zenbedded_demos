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

#include <cmath>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zenbedded_common/network.hpp>

#include "range.hpp"
#include "transport.hpp"

LOG_MODULE_REGISTER(main, LOG_LEVEL_INF);

int main()
{
  if (int err = zenbedded::common::init_network(); err != 0)
  {
    LOG_ERR("Network init failed: %d", err);
  }
  range_start();
  transport_init(CONFIG_GEARMOTOR_PUBLISH_HZ);

  k_timer tick;
  k_timer_init(&tick, nullptr, nullptr);
  k_timer_start(&tick, K_USEC(1000000 / CONFIG_GEARMOTOR_CONTROL_HZ),
                K_USEC(1000000 / CONFIG_GEARMOTOR_CONTROL_HZ));

  constexpr uint32_t log_every = CONFIG_GEARMOTOR_CONTROL_HZ / 2;
  uint32_t count = 0;
  double command = 0.0;
  while (true)
  {
    k_timer_status_sync(&tick);
    transport_read_velocity_command(command);
    const double range = range_latest_m();
    transport_write_state(GearmotorState{0.0, 0.0, range});
    if (++count >= log_every)
    {
      LOG_INF("range %.3f m", range);
      count = 0;
    }
  }
  return 0;
}
