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

#include <zephyr/ztest.h>

#include "velocity_control.hpp"

using namespace gearmotor;

constexpr double kTwoPi = 6.283185307179586;

ZTEST(velocity_control, test_unwrap_forward_across_wrap)
{
  EncoderUnwrapper u(65472);
  zassert_equal(u.update(65470), 65470);
  zassert_equal(u.update(2), 65474);
}

ZTEST(velocity_control, test_unwrap_backward_across_wrap)
{
  EncoderUnwrapper u(65472);
  zassert_equal(u.update(1), 1);
  zassert_equal(u.update(65471), -1);
}

ZTEST(velocity_control, test_qdec_modulus)
{
  zassert_equal(qdec_modulus(UINT16_MAX, 64), 65472u);
  zassert_equal(qdec_modulus(UINT32_MAX, 64), 4294967232u);
}

ZTEST(velocity_control, test_unwrap_32bit_backward_across_wrap)
{
  EncoderUnwrapper u(qdec_modulus(UINT32_MAX, 64));
  zassert_equal(u.update(1), 1);
  zassert_equal(u.update(4294967231u), -1);
  zassert_equal(u.update(5), 5);
}

ZTEST(velocity_control, test_counts_to_rad)
{
  zassert_within(counts_to_rad(6533), kTwoPi * 6533 / 6533.12, 1e-3);
}

ZTEST(velocity_control, test_velocity_constant_speed)
{
  VelocityEstimator v(20, 0.001);
  double out = 0;
  for (int i = 0; i < 40; ++i) {
    out = v.update(5 * i);
  }
  zassert_within(out, 5 * kTwoPi / 6533.12 / 0.001, 1e-6);
}

ZTEST(velocity_control, test_velocity_zero_before_window_full)
{
  VelocityEstimator v(20, 0.001);
  for (int i = 0; i < 19; ++i) {
    zassert_equal(v.update(5 * i), 0.0);
  }
}

ZTEST(velocity_control, test_pid_clamps_and_no_windup)
{
  Pid pid({1.0, 10.0, 0.0}, 0.001);
  for (int i = 0; i < 1000; ++i) {
    zassert_equal(pid.update(20.0, 0.0), 1.0);
  }
  double out = 1.0;
  for (int i = 0; i < 5 && out > 0.0; ++i) {
    out = pid.update(0.0, 0.0);
  }
  zassert_true(out <= 0.0);
}

ZTEST(velocity_control, test_pid_recovers_promptly_after_integral_saturation)
{
  Pid pid({0.1, 10.0, 0.0}, 0.001);
  double out = 0.0;
  for (int i = 0; i < 2000; ++i) {
    out = pid.update(5.0, 0.0);
    if (i >= 100) {
      zassert_equal(out, 1.0, "tick %d", i);
    }
  }
  out = 1.0;
  for (int i = 0; i < 50 && out > 0.0; ++i) {
    out = pid.update(0.0, 5.0);
  }
  zassert_true(out <= 0.0, "output %f", out);
}

ZTEST(velocity_control, test_pid_sign)
{
  Pid pid({1.0, 0.0, 0.0}, 0.001);
  zassert_true(pid.update(0.5, 0.0) > 0.0);
}

ZTEST(velocity_control, test_watchdog_expires_without_commands)
{
  CommandWatchdog w(100);
  for (int i = 0; i < 300; ++i) {
    zassert_true(w.expired(0));
  }
}

ZTEST(velocity_control, test_watchdog_stays_alive_with_commands)
{
  CommandWatchdog w(100);
  uint32_t count = 0;
  w.expired(count);
  for (int i = 1; i <= 1000; ++i) {
    if (i % 50 == 0) {
      ++count;
    }
    if (i > 50) {
      zassert_false(w.expired(count));
    } else {
      w.expired(count);
    }
  }
}

ZTEST(velocity_control, test_watchdog_expires_after_100_ticks_of_silence)
{
  CommandWatchdog w(100);
  w.expired(1);
  zassert_false(w.expired(2));
  for (int i = 1; i <= 99; ++i) {
    zassert_false(w.expired(2), "call %d", i);
  }
  zassert_true(w.expired(2));
}

ZTEST(velocity_control, test_range_conversion)
{
  zassert_within(range_from_mm(0, 345), 0.345, 1e-9);
  zassert_true(std::isinf(range_from_mm(0, 8190)) && range_from_mm(0, 8190) > 0);
  zassert_true(std::isinf(range_from_mm(-5, 100)) && range_from_mm(-5, 100) > 0);
  zassert_true(std::isinf(range_from_mm(0, -1)) && range_from_mm(0, -1) > 0);
}

ZTEST_SUITE(velocity_control, NULL, NULL, NULL, NULL, NULL);
