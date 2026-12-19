#include <zephyr/kernel.h>
#include <zephyr/sys/printk.h>

#include <zenbedded_rcl/codecs.hpp>
#include <zenbedded_rcl/zenbedded_client.hpp>
#include <zenbedded_transport/generated/interface_data.h>

int main()
{
  ZenbeddedClient<RawCodec<zenbedded_state_t>, RawCodec<zenbedded_command_t>> client;
  if (client.init(100) != 0)
  {
    printk("Failed to initialize ZenbeddedClient\n");
    return -1;
  }

  zenbedded_state_t state{};
  zenbedded_command_t command{};
  int64_t previous = k_uptime_get();
  int64_t last_log = previous;

  while (true)
  {
    const int64_t now = k_uptime_get();
    const double elapsed = (now - previous) / 1000.0;
    previous = now;
    state.motor_left_position += state.motor_left_velocity * elapsed;
    state.motor_right_position += state.motor_right_velocity * elapsed;
    if (client.read_command(command))
    {
      state.motor_left_velocity = command.motor_left_velocity;
      state.motor_right_velocity = command.motor_right_velocity;
    }
    client.write_state(state);

    if (now - last_log >= 1000)
    {
      printk("Position (rad): motor_left=%.2f motor_right=%.2f\n",
             state.motor_left_position, state.motor_right_position);
      last_log = now;
    }
    k_sleep(K_MSEC(10));
  }
}