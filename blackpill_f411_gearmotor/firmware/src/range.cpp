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

#include "range.hpp"

#include <cmath>
#include <limits>
#include <zephyr/device.h>
#include <zephyr/drivers/sensor.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/spinlock.h>

#include "velocity_control.hpp"

LOG_MODULE_REGISTER(range, LOG_LEVEL_INF);

namespace
{
const struct device * const sensor = DEVICE_DT_GET(DT_NODELABEL(vl53l0x));

// A spinlock instead of std::atomic<double>: 64-bit atomics are not lock-free on Cortex-M4.
k_spinlock lock;
double latest_m = std::numeric_limits<double>::quiet_NaN();

K_THREAD_STACK_DEFINE(range_stack, 1536);
k_thread range_thread;

void store(double m)
{
  k_spinlock_key_t key = k_spin_lock(&lock);
  latest_m = m;
  k_spin_unlock(&lock, key);
}

void range_loop(void *, void *, void *)
{
  int64_t last_warn_ms = INT64_MIN / 2;
  while (true)
  {
    int rc = sensor_sample_fetch(sensor);
    sensor_value distance{};
    if (rc == 0)
    {
      rc = sensor_channel_get(sensor, SENSOR_CHAN_DISTANCE, &distance);
    }
    const int32_t mm = distance.val1 * 1000 + distance.val2 / 1000;
    const double m = gearmotor::range_from_mm(rc, mm);
    store(m);
    if (std::isnan(m))
    {
      const int64_t now_ms = k_uptime_get();
      if (now_ms - last_warn_ms >= 1000)
      {
        LOG_WRN("No valid range: rc %d, %d mm", rc, mm);
        last_warn_ms = now_ms;
      }
      // Keeps a failing sensor from spinning this thread.
      k_sleep(K_MSEC(10));
    }
  }
}
}  // namespace

void range_start()
{
  if (!device_is_ready(sensor))
  {
    LOG_ERR("VL53L0X not ready");
    return;
  }
  k_thread_create(
    &range_thread, range_stack, K_THREAD_STACK_SIZEOF(range_stack), range_loop, nullptr, nullptr,
    nullptr, K_LOWEST_APPLICATION_THREAD_PRIO, 0, K_NO_WAIT);
  k_thread_name_set(&range_thread, "range");
}

double range_latest_m()
{
  k_spinlock_key_t key = k_spin_lock(&lock);
  const double m = latest_m;
  k_spin_unlock(&lock, key);
  return m;
}
