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

#include "imu.hpp"

struct GearmotorState
{
  double left_position;
  double left_velocity;
  double right_position;
  double right_velocity;
  ImuSample imu;
  double range;
};

int transport_init(uint32_t publish_hz);
void transport_write_state(const GearmotorState & s);
bool transport_read_velocity_command(double & left, double & right);
uint32_t transport_command_count();
