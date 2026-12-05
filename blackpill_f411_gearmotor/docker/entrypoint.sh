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

. /opt/ros/lyrical/setup.sh
exec "$@"
