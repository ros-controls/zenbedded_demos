#!/bin/sh
set -e

manifest=/ws/blackpill_f411_gearmotor/west.yml
marker=/ws/.west-updated

if [ ! -d /ws/.west ]; then
    west init -l /ws/blackpill_f411_gearmotor
fi

current="$(cksum < "$manifest")"
if [ ! -f "$marker" ] || [ "$(cat "$marker")" != "$current" ]; then
    west update --narrow -o=--depth=1
    printf '%s\n' "$current" > "$marker"
fi

for repo in topic_based_hardware_interfaces ros2_control_cmake; do
    if [ ! -d "/ws/colcon/src/$repo" ]; then
        git clone --depth=1 "https://github.com/ros-controls/$repo.git" "/ws/colcon/src/$repo"
    fi
done

if ! dpkg -s ros-lyrical-xacro >/dev/null 2>&1; then
    apt-get update -qq
    apt-get install -y -qq ros-lyrical-xacro
fi

. /opt/ros/lyrical/setup.sh
exec "$@"
