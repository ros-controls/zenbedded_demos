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

#pragma once

#include <cstdint>
#include <vector>

namespace gearmotor
{

constexpr double kCountsPerOutputRev = 64.0 * 102.08;

// st,stm32-qdec wraps at the largest multiple of counts-per-revolution below the counter maximum.
constexpr uint32_t qdec_modulus(uint32_t counter_max, uint32_t counts_per_rev)
{
  return counter_max - counter_max % counts_per_rev;
}

class EncoderUnwrapper
{
public:
  explicit EncoderUnwrapper(uint32_t modulus);
  int64_t update(uint32_t raw);

private:
  int64_t modulus_;
  int64_t continuous_ = 0;
  uint32_t previous_ = 0;
  bool initialised_ = false;
};

double counts_to_rad(int64_t counts);

class VelocityEstimator
{
public:
  VelocityEstimator(uint32_t window_ticks, double tick_s);
  double update(int64_t counts);

private:
  std::vector<int64_t> samples_;
  double tick_s_;
  size_t next_ = 0;
  size_t filled_ = 0;
};

struct PidGains
{
  double kp, ki, kd;
};

class Pid
{
public:
  Pid(PidGains g, double dt_s);
  double update(double setpoint, double measured);
  void reset();

private:
  PidGains gains_;
  double dt_s_;
  double integral_ = 0.0;
  double previous_error_ = 0.0;
  bool has_previous_ = false;
};

class CommandWatchdog
{
public:
  explicit CommandWatchdog(uint32_t timeout_ticks);
  bool expired(uint32_t accepted_count);

private:
  uint32_t timeout_ticks_;
  uint32_t last_count_ = 0;
  uint32_t idle_ticks_;
  bool initialised_ = false;
};

double range_from_mm(int status, int32_t mm);

}  // namespace gearmotor
