#include <zephyr/kernel.h>
#include <zephyr/sys/printk.h>

#include <zenbedded_rcl/codecs.hpp>
#include <zenbedded_rcl/zenbedded_client.hpp>

int main()
{
  ZenbeddedClient<JointStateCodec, JointCommandCodec> client;
  const char * joints[] = {"motor_left", "motor_right"};
  const JointStateCodec::InitParams state_params{"base_link", joints, 2};
  const JointCommandCodec::InitParams command_params{"base_link", joints, 2, "velocity"};
  if (client.init(100, state_params, command_params) != 0)
  {
    printk("Failed to initialize ZenbeddedClient\n");
    return -1;
  }

  double positions[2]{};
  double velocities[2]{};
  double efforts[2]{};
  JointStateCodec::Value state{0, 0, positions, velocities, efforts};
  JointCommandCodec::Value command{0, 0, velocities};
  int64_t previous = k_uptime_get();
  int64_t last_log = previous;

  while (true)
  {
    const int64_t now = k_uptime_get();
    const double elapsed = (now - previous) / 1000.0;
    previous = now;
    positions[0] += velocities[0] * elapsed;
    positions[1] += velocities[1] * elapsed;
    client.read_command(command);
    state.stamp_sec = now / 1000;
    state.stamp_nanosec = (now % 1000) * 1000000;
    client.write_state(state);

    if (now - last_log >= 1000)
    {
      printk("Position (rad): motor_left=%.2f motor_right=%.2f\n", positions[0], positions[1]);
      last_log = now;
    }
    k_sleep(K_MSEC(10));
  }
}