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
#include <inttypes.h>
#include <time.h>
#include <zephyr/device.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/pwm.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/net/sntp.h>
#include <cmath>
#include <cstring>
#include <zenbedded_common/network.hpp>
#include <zenbedded_rcl/codecs.hpp>
#include <zenbedded_rcl/zenbedded_client.hpp>

LOG_MODULE_REGISTER(example_1_tier1, LOG_LEVEL_INF);

using ServoClient = ZenbeddedClient<JointStateCodec, JointCommandCodec>;

static const struct pwm_dt_spec servo = PWM_DT_SPEC_GET(DT_NODELABEL(servo));
static constexpr uint32_t min_pulse = DT_PROP(DT_NODELABEL(servo), min_pulse);
static constexpr uint32_t max_pulse = DT_PROP(DT_NODELABEL(servo), max_pulse);
static constexpr double kPi = 3.14159265358979323846;

static uint32_t loop_freq = 100;  // Hz

static int set_servo_angle_rad(double angle_rad)
{
  if (angle_rad < 0.0)
  {
    angle_rad = 0.0;
  }
  if (angle_rad > kPi)
  {
    angle_rad = kPi;
  }
  const uint32_t pulse_ns =
    min_pulse + static_cast<uint32_t>(((max_pulse - min_pulse) * angle_rad) / kPi);
  return pwm_set_pulse_dt(&servo, pulse_ns);
}

static int extract_host_from_locator(const char * locator, char * out_host, size_t out_len)
{
  if (locator == nullptr || out_host == nullptr || out_len == 0)
  {
    return -EINVAL;
  }
  const char * start = locator;
  const char * slash = strchr(start, '/');
  if (slash != nullptr)
  {
    start = slash + 1;
  }
  const char * colon = strchr(start, ':');
  size_t host_len = (colon != nullptr) ? static_cast<size_t>(colon - start) : strlen(start);
  if (host_len >= out_len)
  {
    return -ENOSPC;
  }
  memcpy(out_host, start, host_len);
  out_host[host_len] = '\0';
  return 0;
}

static bool sync_time_from_ntp(const char * ntp_host)
{
  if (ntp_host == nullptr || ntp_host[0] == '\0')
  {
    LOG_WRN("No NTP host specified, skipping time synchronization");
    return false;
  }

  LOG_INF("Synchronizing time with NTP server '%s'...", ntp_host);
  sntp_time sntp_time;
  int rc = sntp_simple(ntp_host, 5000, &sntp_time);
  if (rc < 0)
  {
    LOG_ERR("NTP sync failed with server '%s': %d", ntp_host, rc);
    return false;
  }

  timespec ts{};
  ts.tv_sec = sntp_time.seconds;
  ts.tv_nsec = ((uint64_t)sntp_time.fraction * 1000000000ULL) >> 32;

  if (clock_settime(CLOCK_REALTIME, &ts) == 0)
  {
    LOG_INF("System time updated (Epoch: %" PRIi64 "s)", static_cast<int64_t>(ts.tv_sec));
    return true;
  }

  LOG_ERR("Failed to set CLOCK_REALTIME");
  return false;
}

int main(void)
{
  LOG_INF("Starting Example 1 Tier 1 (servo joint)");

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

  const char * joint_names[] = {"servo_joint"};
  JointStateCodec::InitParams state_params{
    .frame_id = "servo_joint",
    .joint_names = joint_names,
    .num_joints = 1,
  };

  JointCommandCodec::InitParams cmd_params{
    .frame_id = "servo_joint",
    .joint_names = joint_names,
    .num_joints = 1,
    .interface_name = "position",
  };

  int ret = -1;
  const char * selected_locator = ZENBEDDED_DEFAULT_LOCATOR;

#if defined(CONFIG_ZENBEDDED_COMMON_USB_CDC)
  char usb_loc[32];
  if (zenbedded::common::is_usbd_ready())
  {
    if (
      zenbedded::common::get_usb_peer_locator(
        ZENBEDDED_DEFAULT_LOCATOR, usb_loc, sizeof(usb_loc)) == 0)
    {
      LOG_INF("Attempting Zenoh connection over USB CDC ECM (%s)...", usb_loc);
      ret = client.init(loop_freq, state_params, cmd_params, usb_loc);
      if (ret == 0)
      {
        selected_locator = usb_loc;
      }
      else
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
    ret = client.init(loop_freq, state_params, cmd_params, ZENBEDDED_DEFAULT_LOCATOR);
    if (ret == 0)
    {
      selected_locator = ZENBEDDED_DEFAULT_LOCATOR;
    }
  }
#endif

  if (ret != 0)
  {
    ret = client.init(loop_freq, state_params, cmd_params, ZENBEDDED_DEFAULT_LOCATOR);
    if (ret == 0)
    {
      selected_locator = ZENBEDDED_DEFAULT_LOCATOR;
    }
  }

  if (ret != 0)
  {
    LOG_ERR("ZenbeddedClient.init failed with %d, aborting", ret);
    return ret;
  }

  char ntp_host[64];
  if (extract_host_from_locator(selected_locator, ntp_host, sizeof(ntp_host)) == 0)
  {
    sync_time_from_ntp(ntp_host);
  }

  int32_t cnt = 0;
  double target_rad = 0.0;
  JointCommandCodec::Value cmd{
    .stamp_sec = 0,
    .stamp_nanosec = 0,
    .values = &target_rad,
  };

  double pos = 0.0;
  JointStateCodec::Value state{
    .stamp_sec = 0,
    .stamp_nanosec = 0,
    .positions = &pos,
    .velocities = nullptr,
    .efforts = nullptr,
  };

  while (true)
  {
    if (client.read_command(cmd))
    {
      if (target_rad < 0.0)
      {
        target_rad = 0.0;
      }
      if (target_rad > kPi)
      {
        target_rad = kPi;
      }
    }

    set_servo_angle_rad(target_rad);
    pos = target_rad;

    timespec tv{};
    clock_gettime(CLOCK_REALTIME, &tv);
    state.stamp_sec = static_cast<int32_t>(tv.tv_sec);
    state.stamp_nanosec = static_cast<uint32_t>(tv.tv_nsec);

    if (++cnt == 500)
    {
      LOG_INF("pos: %.3f rad", pos);
      cnt = 0;
    }

    client.write_state(state);
    k_sleep(K_MSEC(1000 / loop_freq));
  }
}
