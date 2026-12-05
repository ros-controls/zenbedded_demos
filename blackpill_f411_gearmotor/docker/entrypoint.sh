#!/bin/sh
set -e

if [ ! -d /ws/.west ]; then
    west init -l /ws/blackpill_f411_gearmotor
    west update --narrow -o=--depth=1
fi

. /opt/ros/lyrical/setup.sh
exec "$@"
