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

#include "velocity_control.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace gearmotor
{

namespace
{
constexpr double kTwoPi = 6.283185307179586;
}

EncoderUnwrapper::EncoderUnwrapper(uint32_t modulus) : modulus_(modulus) {}

int64_t EncoderUnwrapper::update(uint32_t raw)
{
  if (!initialised_) {
    initialised_ = true;
    continuous_ = raw;
  } else {
    int64_t step = (static_cast<int64_t>(raw) - previous_) % modulus_;
    if (step < 0) {
      step += modulus_;
    }
    if (step >= modulus_ / 2) {
      step -= modulus_;
    }
    continuous_ += step;
  }
  previous_ = raw;
  return continuous_;
}

double counts_to_rad(int64_t counts) { return kTwoPi * static_cast<double>(counts) / kCountsPerOutputRev; }

VelocityEstimator::VelocityEstimator(uint32_t window_ticks, double tick_s)
: samples_(std::max<uint32_t>(window_ticks, 2), 0), tick_s_(tick_s)
{
}

double VelocityEstimator::update(int64_t counts)
{
  const size_t window = samples_.size();
  samples_[next_] = counts;
  next_ = (next_ + 1) % window;
  if (filled_ < window) {
    ++filled_;
  }
  if (filled_ < window) {
    return 0.0;
  }
  const int64_t oldest = samples_[next_];
  return counts_to_rad(counts - oldest) / ((window - 1) * tick_s_);
}

Pid::Pid(PidGains g, double dt_s) : gains_(g), dt_s_(dt_s) {}

double Pid::update(double setpoint, double measured)
{
  const double error = setpoint - measured;
  const double derivative = has_previous_ ? (error - previous_error_) / dt_s_ : 0.0;
  previous_error_ = error;
  has_previous_ = true;

  const double candidate = integral_ + gains_.ki * error * dt_s_;
  const double raw = gains_.kp * error + candidate + gains_.kd * derivative;
  if (std::abs(raw) <= 1.0) {
    integral_ = candidate;
  }
  return std::clamp(raw, -1.0, 1.0);
}

void Pid::reset()
{
  integral_ = 0.0;
  previous_error_ = 0.0;
  has_previous_ = false;
}

CommandWatchdog::CommandWatchdog(uint32_t timeout_ticks)
: timeout_ticks_(timeout_ticks), idle_ticks_(timeout_ticks)
{
}

bool CommandWatchdog::expired(uint32_t accepted_count)
{
  if (initialised_ && accepted_count != last_count_) {
    idle_ticks_ = 0;
    last_count_ = accepted_count;
    return false;
  }
  initialised_ = true;
  last_count_ = accepted_count;
  if (idle_ticks_ < timeout_ticks_) {
    ++idle_ticks_;
  }
  return idle_ticks_ >= timeout_ticks_;
}

double range_from_mm(int status, int32_t mm)
{
  if (status != 0 || mm < 0 || mm > 2000) {
    return std::numeric_limits<double>::quiet_NaN();
  }
  return mm / 1000.0;
}

}  // namespace gearmotor
