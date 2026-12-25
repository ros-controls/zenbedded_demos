// Copyright 2026 Open Source Robotics Foundation, Inc.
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

#include <errno.h>
#include <zenbedded_transport/generated/interface_data.h>
#include <zephyr/device.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/pwm.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <cmath>
#include <zenbedded_common/network.hpp>
#include <zenbedded_rcl/zenbedded_client.hpp>

LOG_MODULE_REGISTER(example_1_tier2, LOG_LEVEL_INF);

using ServoClient = ZenbeddedClient<RawCodec<zenbedded_state_t>, RawCodec<zenbedded_command_t>>;

static const struct pwm_dt_spec servo = PWM_DT_SPEC_GET(DT_NODELABEL(servo));
static constexpr uint32_t min_pulse = DT_PROP(DT_NODELABEL(servo), min_pulse);
static constexpr uint32_t max_pulse = DT_PROP(DT_NODELABEL(servo), max_pulse);
static constexpr double kPi = 3.14159265358979323846;

static uint32_t loop_freq = 100;  // Hz

static double clamp_angle(double angle_rad)
{
  if (angle_rad < 0.0)
  {
    return 0.0;
  }
  if (angle_rad > kPi)
  {
    return kPi;
  }
  return angle_rad;
}

static int set_servo_angle_rad(double angle_rad)
{
  angle_rad = clamp_angle(angle_rad);
  const uint32_t pulse_ns =
    min_pulse + static_cast<uint32_t>(((max_pulse - min_pulse) * angle_rad) / kPi);
  return pwm_set_pulse_dt(&servo, pulse_ns);
}

int main(void)
{
  LOG_INF("Starting Example 1 Tier 2 (servo joint)");

  if (!pwm_is_ready_dt(&servo))
  {
    LOG_ERR("Servo PWM device not ready");
    return -ENODEV;
  }

  if (int net_err = zenbedded::common::init_network(); net_err != 0)
  {
    LOG_ERR("Failed to initialize network interface: %d", net_err);
    return net_err;
  }

  static ServoClient client;
  int ret = -1;

#if defined(CONFIG_ZENBEDDED_COMMON_USB_CDC)
  if (zenbedded::common::is_usbd_ready())
  {
    char usb_loc[32];
    if (
      zenbedded::common::get_usb_peer_locator(
        ZENBEDDED_DEFAULT_LOCATOR, usb_loc, sizeof(usb_loc)) == 0)
    {
      LOG_INF("Attempting Zenoh connection over USB CDC ECM (%s)...", usb_loc);
      ret = client.init(loop_freq, usb_loc);
      if (ret != 0)
      {
        LOG_WRN("Failed to connect via USB CDC ECM (%s): %d", usb_loc, ret);
      }
    }
  }
#endif

#if defined(CONFIG_ZENBEDDED_COMMON_WIFI)
  if (ret != 0 && zenbedded::common::is_wifi_ready())
  {
    LOG_INF("Attempting Zenoh connection over Wi-Fi (%s)...", ZENBEDDED_DEFAULT_LOCATOR);
    ret = client.init(loop_freq, ZENBEDDED_DEFAULT_LOCATOR);
  }
#endif

  if (ret != 0)
  {
    ret = client.init(loop_freq, ZENBEDDED_DEFAULT_LOCATOR);
  }

  if (ret != 0)
  {
    LOG_ERR("ZenbeddedClient.init failed with %d, aborting", ret);
    return ret;
  }

  int32_t cnt = 0;
  zenbedded_state_t state{};
  zenbedded_command_t cmd{};

  while (true)
  {
    client.read_command(cmd);

    const double target_rad = clamp_angle(cmd.servo_joint_position);
    set_servo_angle_rad(target_rad);
    state.servo_joint_position = target_rad;

    if (++cnt == 500)
    {
      LOG_INF("pos: %.3f rad", state.servo_joint_position);
      cnt = 0;
    }

    client.write_state(state);
    k_sleep(K_MSEC(1000 / loop_freq));
  }
}
