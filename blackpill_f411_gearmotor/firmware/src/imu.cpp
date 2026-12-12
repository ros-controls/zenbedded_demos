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


#include "imu.hpp"

#ifdef CONFIG_GEARMOTOR_IMU

#include <zephyr/device.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/sensor.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/spinlock.h>

#if !DT_HAS_ALIAS(imu0)
#error "CONFIG_GEARMOTOR_IMU needs an imu0 devicetree alias"
#endif

LOG_MODULE_REGISTER(imu, LOG_LEVEL_INF);

namespace
{
const struct device * const sensor = DEVICE_DT_GET(DT_ALIAS(imu0));

k_spinlock lock;
ImuSample latest{};

K_THREAD_STACK_DEFINE(imu_stack, 1536);
k_thread imu_thread;

bool read(sensor_channel chan, double (&out)[3])
{
  sensor_value v[3];
  if (sensor_channel_get(sensor, chan, v) != 0)
  {
    return false;
  }
  for (int i = 0; i < 3; ++i)
  {
    out[i] = sensor_value_to_double(&v[i]);
  }
  return true;
}

void imu_loop(void *, void *, void *)
{
  int64_t last_warn_ms = INT64_MIN / 2;
  while (true)
  {
    k_sleep(K_USEC(1000000 / CONFIG_GEARMOTOR_PUBLISH_HZ));
    ImuSample s{};
    if (sensor_sample_fetch(sensor) != 0 || !read(SENSOR_CHAN_GYRO_XYZ, s.angular_velocity) ||
        !read(SENSOR_CHAN_ACCEL_XYZ, s.linear_acceleration))
    {
      const int64_t now_ms = k_uptime_get();
      if (now_ms - last_warn_ms >= 1000)
      {
        LOG_WRN("IMU read failed");
        last_warn_ms = now_ms;
      }
      continue;
    }
    k_spinlock_key_t key = k_spin_lock(&lock);
    latest = s;
    k_spin_unlock(&lock, key);
  }
}
}  // namespace

void imu_start()
{
  if (!device_is_ready(sensor))
  {
    LOG_ERR("IMU not ready");
    return;
  }
  k_thread_create(
    &imu_thread, imu_stack, K_THREAD_STACK_SIZEOF(imu_stack), imu_loop, nullptr, nullptr, nullptr,
    K_LOWEST_APPLICATION_THREAD_PRIO, 0, K_NO_WAIT);
  k_thread_name_set(&imu_thread, "imu");
}

ImuSample imu_latest()
{
  k_spinlock_key_t key = k_spin_lock(&lock);
  const ImuSample s = latest;
  k_spin_unlock(&lock, key);
  return s;
}

#else

void imu_start() {}

ImuSample imu_latest() { return ImuSample{}; }

#endif
