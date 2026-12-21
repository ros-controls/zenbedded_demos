# Raspberry Pi Zero 2 W as the ROS host

The Pi runs ROS 2 Lyrical, the Zenoh router and ros2_control headless. The Black Pill connects to it over USB.
Ubuntu Server 26.04.1, arm64. Set up on 2026-12-12 on a Pi called `cinder`.

Status: the Pi is set up. It has not been connected to the Black Pill yet.
The ROS package and the zenbedded hardware plugin are not built for arm64 yet.

## Files

| File | Goes to |
|---|---|
| `user-data`, `network-config` | `system-boot` partition of the SD card, before first boot. Fill in the placeholders. |
| `60-blackpill-usb.yaml` | `/etc/netplan/`, mode 600 |
| `zenohd.service` | `/etc/systemd/system/` |

## SD card

1. Write `ubuntu-26.04.1-preinstalled-server-arm64+raspi.img.xz` to the card.
2. Copy `user-data` and `network-config` to the `system-boot` partition.
3. Boot. The Pi Zero 2 W only does 2.4 GHz Wi-Fi. It shows up as `<hostname>.local`.

## Trim memory

The Pi has 512 MB. These changes take `MemTotal` from 404 MB to 451 MB. Idle use is about 145 MB, with about 305 MB available.

Packages:

```sh
sudo apt purge -y unattended-upgrades snapd packagekit
sudo systemctl disable --now apt-daily.timer apt-daily-upgrade.timer
```

- `unattended-upgrades` used about 120 MB and triggered reboots. Update by hand.
- Purging `packagekit` also removes the `ubuntu-server` and `ubuntu-server-raspi` metapackages. Check the list before any `apt autoremove`.

`/boot/firmware/config.txt`:

- Comment out `dtoverlay=vc4-kms-v3d` under `[all]`.
- Under `[pi02]`, replace `dtoverlay=vc4-kms-v3d,cma-128` with `gpu_mem=16`.
- Set `camera_auto_detect=0` and `display_auto_detect=0`.
- Add `dtoverlay=dwc2,dr_mode=host` under `[all]`, for the Black Pill link.

`/boot/firmware/current/cmdline.txt`: append `cma=0`.

There is no HDMI, camera or video codec after this. `VCHI service` errors in `dmesg` are expected.

## ROS 2 Lyrical

Install the ROS apt source with the `ros2-apt-source` package, then:

```sh
sudo apt install -y --no-install-recommends \
  ros-lyrical-rmw-zenoh-cpp ros-lyrical-controller-manager \
  ros-lyrical-diff-drive-controller ros-lyrical-imu-sensor-broadcaster \
  ros-lyrical-range-sensor-broadcaster ros-lyrical-robot-state-publisher \
  ros-lyrical-ros2launch ros-lyrical-ros2controlcli ros-lyrical-xacro
echo 'RMW_IMPLEMENTATION=rmw_zenoh_cpp' | sudo tee -a /etc/environment
echo '[ -f /opt/ros/lyrical/setup.bash ] && . /opt/ros/lyrical/setup.bash' | sudo tee /etc/profile.d/ros.sh
```

- This is 172 `ros-lyrical-*` packages, about 1 GB.
- Fast DDS comes in as a hard dependency of the message packages. It never loads, because of `RMW_IMPLEMENTATION`.
- For `ssh <host> '<cmd>'` use `bash -lc '<cmd>'`, so the ROS environment loads.
- The `ros2` CLI takes about 7 s per call. Use `--no-daemon`.

Install `zenohd.service` and enable it with `sudo systemctl enable --now zenohd`. It runs `rmw_zenohd` directly, without the `ros2 run` wrapper, which saves about 34 MB.
The router listens on port 7447.

## Black Pill link

- The Pi's USB port is forced to host mode, so any USB-C to micro-USB data cable works. Use the inner USB port, not PWR.
- `60-blackpill-usb.yaml` gives the `cdc_ncm` interface the static address `192.0.2.1/24`. The Black Pill is `192.0.2.2`.
- The default firmware build connects to `192.0.2.1:7447`, which is the router on the Pi. Don't add `laptop.conf`.
- The Pi ignores the Black Pill's DHCP lease, so the USB link can't take the Wi-Fi default route.

When the board is plugged in, check:

```sh
lsusb | grep 2fe3
ip -br addr
ping -c 3 192.0.2.2
journalctl -u zenohd -f
```

## Memory budget

Measured on the laptop as PSS, which is a rough guide for the Pi:

| Process | PSS |
|---|---|
| ros2_control_node | 29–31 MB |
| robot_state_publisher | 13–14 MB |
| rmw_zenohd | 5–6 MB |
| `ros2 launch` Python | about 43 MB |

Start the binaries directly if memory gets tight.

## Gotchas

- cloud-init can write `/etc/default/zramswap` before `zram-tools` is installed. dpkg then stops at a conffile prompt. `user-data` here sets `defer: true` to avoid it. The original card needed `sudo dpkg --force-confold --configure -a`.
- On first boot the clock can be behind, which makes apt fail. Wait for time sync.
- After a kernel update, Ubuntu first boots the new kernel from a trial folder that ignores the edited `current/cmdline.txt`, then reboots again. Check `cat /proc/cmdline` for `cma=0` afterwards.
- SSH drops connections (`kex_exchange_identification: Connection closed`) while the Pi is rebooting or busy. Wait instead of retrying in a loop.
- Bluetooth: `hci0` exists (BT 4.2 / BLE), but `bluez` is not installed.
