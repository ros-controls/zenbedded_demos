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

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/pwm.h>
#include <zephyr/drivers/sensor.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zenbedded_common/network.hpp>

#include "imu.hpp"
#include "range.hpp"
#include "transport.hpp"
#include "velocity_control.hpp"

LOG_MODULE_REGISTER(main, LOG_LEVEL_INF);

namespace
{
constexpr double kTickS = 1.0 / CONFIG_GEARMOTOR_CONTROL_HZ;
constexpr uint32_t kWindowTicks =
  CONFIG_GEARMOTOR_VELOCITY_WINDOW_MS * CONFIG_GEARMOTOR_CONTROL_HZ / 1000;
constexpr gearmotor::PidGains kGains{
  CONFIG_GEARMOTOR_PID_KP_MILLI / 1000.0, CONFIG_GEARMOTOR_PID_KI_MILLI / 1000.0,
  CONFIG_GEARMOTOR_PID_KD_MILLI / 1000.0};

#define USER_NODE DT_PATH(zephyr_user)
#define QDEC_CPR(label) DT_PROP(DT_NODELABEL(label), st_counts_per_revolution)

constexpr uint32_t kLeftModulus = gearmotor::qdec_modulus(UINT16_MAX, QDEC_CPR(qdec_left));
// TIM2 is a 32-bit timer.
constexpr uint32_t kRightModulus = gearmotor::qdec_modulus(UINT32_MAX, QDEC_CPR(qdec_right));

struct Wheel
{
  const device * qdec;
  pwm_dt_spec pwm;
  gpio_dt_spec dir;
  bool encoder_invert;
  bool motor_invert;
  gearmotor::EncoderUnwrapper unwrapper;
  gearmotor::VelocityEstimator estimator{kWindowTicks, kTickS};
  gearmotor::Pid pid{kGains, kTickS};
  double position = 0.0;
  double velocity = 0.0;
};

bool wheel_init(const Wheel & w)
{
  return device_is_ready(w.qdec) && pwm_is_ready_dt(&w.pwm) && gpio_is_ready_dt(&w.dir) &&
         gpio_pin_configure_dt(&w.dir, GPIO_OUTPUT_INACTIVE) == 0;
}

void motor_set(const Wheel & w, double duty)
{
  duty = std::clamp(w.motor_invert ? -duty : duty, -1.0, 1.0);
  // MD10C: DIR low drives output A high, which is forward.
  gpio_pin_set_dt(&w.dir, duty < 0.0);
  pwm_set_pulse_dt(&w.pwm, static_cast<uint32_t>(std::abs(duty) * w.pwm.period));
}

void wheel_update(Wheel & w, double setpoint, bool drive)
{
  sensor_value raw{};
  sensor_sample_fetch_chan(w.qdec, SENSOR_CHAN_ENCODER_COUNT);
  sensor_channel_get(w.qdec, SENSOR_CHAN_ENCODER_COUNT, &raw);
  int64_t counts = w.unwrapper.update(static_cast<uint32_t>(raw.val1));
  if (w.encoder_invert)
  {
    counts = -counts;
  }
  w.position = gearmotor::counts_to_rad(counts);
  w.velocity = w.estimator.update(counts);
  if (!drive)
  {
    w.pid.reset();
    motor_set(w, 0.0);
    return;
  }
  motor_set(w, w.pid.update(setpoint, w.velocity));
}
}  // namespace

int main()
{
  if (int err = zenbedded::common::init_network(); err != 0)
  {
    LOG_ERR("Network init failed: %d", err);
  }

  Wheel left{
    .qdec = DEVICE_DT_GET(DT_NODELABEL(qdec_left)),
    .pwm = PWM_DT_SPEC_GET_BY_NAME(USER_NODE, left),
    .dir = GPIO_DT_SPEC_GET_BY_IDX(USER_NODE, dir_gpios, 0),
    .encoder_invert = IS_ENABLED(CONFIG_GEARMOTOR_ENCODER_INVERT),
    .motor_invert = false,
    .unwrapper = gearmotor::EncoderUnwrapper(kLeftModulus),
  };
  Wheel right{
    .qdec = DEVICE_DT_GET(DT_NODELABEL(qdec_right)),
    .pwm = PWM_DT_SPEC_GET_BY_NAME(USER_NODE, right),
    .dir = GPIO_DT_SPEC_GET_BY_IDX(USER_NODE, dir_gpios, 1),
    .encoder_invert = IS_ENABLED(CONFIG_GEARMOTOR_RIGHT_ENCODER_INVERT),
    .motor_invert = IS_ENABLED(CONFIG_GEARMOTOR_RIGHT_MOTOR_INVERT),
    .unwrapper = gearmotor::EncoderUnwrapper(kRightModulus),
  };
  const bool wheels_ok = wheel_init(left) && wheel_init(right);
  if (!wheels_ok)
  {
    LOG_ERR("Encoder, PWM or DIR not ready, motors disabled");
  }

  range_start();
  imu_start();
  transport_init(CONFIG_GEARMOTOR_PUBLISH_HZ);

  k_timer tick;
  k_timer_init(&tick, nullptr, nullptr);
  k_timer_start(&tick, K_USEC(1000000 / CONFIG_GEARMOTOR_CONTROL_HZ),
                K_USEC(1000000 / CONFIG_GEARMOTOR_CONTROL_HZ));

  gearmotor::CommandWatchdog watchdog(
    CONFIG_GEARMOTOR_CMD_TIMEOUT_MS * CONFIG_GEARMOTOR_CONTROL_HZ / 1000);
  constexpr uint32_t log_every = CONFIG_GEARMOTOR_CONTROL_HZ / 2;
  uint32_t count = 0;
  double left_cmd = 0.0;
  double right_cmd = 0.0;
  while (true)
  {
    k_timer_status_sync(&tick);
    transport_read_velocity_command(left_cmd, right_cmd);
    const bool expired = watchdog.expired(transport_command_count());
    const bool drive = wheels_ok && IS_ENABLED(CONFIG_GEARMOTOR_MOTOR_ENABLE) && !expired;
    if (wheels_ok)
    {
      wheel_update(left, left_cmd, drive);
      wheel_update(right, right_cmd, drive && IS_ENABLED(CONFIG_GEARMOTOR_RIGHT_MOTOR_ENABLE));
    }
    const double range = range_latest_m();
    transport_write_state(GearmotorState{
      left.position, left.velocity, right.position, right.velocity, imu_latest(), range});
    if (++count >= log_every)
    {
      LOG_INF("range %.3f m, left %.2f rad/s, right %.2f rad/s", range, left.velocity,
              right.velocity);
      count = 0;
    }
  }
  return 0;
}
