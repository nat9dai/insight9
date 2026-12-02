# Insight 9 camera: setup and test scripts

Looper Robotics Insight 9 (USB ID `3652:0b5c`), firmware 2.1.4, used for depth + VIO on a drone.

## Camera settings (stored in the camera, carry over to any host)

Set at http://169.254.10.1 → Settings → Camera / Time Sync.

- **Mode switch:** ROS (top slide switch; red = UVC).
- **Stereo:** `mono8 544x640 20fps`. 640x480 is a centre crop, upscaled 1.37x (narrower view). 30 fps gave no depth gain.
- **Colour:** `mjpg 640x480 30fps` (not used; kept small to save USB bandwidth). For full colour use `mjpg 1088x1920 30fps`. `1920x1080` is a crop, upscaled 1.76x.
- **Time Sync:** enabled. Needs an NTP server on the host (`setup_chrony.sh`).

The settings page sometimes shows stale "Current Image Format" values. Check the real format with `measure_latency.py`.

## Measured on the desktop (ROS mode, Humble, clocks synced)

| Stream | Rate | Size | Latency median / p95 |
|---|---|---|---|
| Depth `/camera/camera/depth/image_rect_raw` | 12.7 Hz | 544x640 mono16, mm | 165 / 197 ms |
| VIO `/camera/camera/vio_100hz` | 99.9 Hz | 6-DoF pose | 14 / 16 ms |
| IMU `/camera/camera/imu` | 400 Hz | | 11 / 13 ms |

Stereo field of view at 544x640: 83.5° wide x 92.8° tall. Mount the camera rotated 90° for a wider horizontal view, and add that rotation to the TF tree.

Depth latency is mostly on-camera stereo matching. Plan with each depth frame's timestamp and the VIO pose at that time, not the latest pose.

## Host setup (do again on the Jetson)

1. No VPN. Cisco Secure Client hijacked the camera's link and blocked ROS 2 discovery.
2. `./setup_chrony.sh`, then check Time Sync on the camera page.
3. Source ROS 2 and use the same `ROS_DOMAIN_ID` on every node (unset = 0).
4. Check:
   ```bash
   lsusb | grep -i looper              # camera on USB
   ip -br addr | grep enx              # 169.254.10.2 on the camera link
   ping -c2 169.254.10.1
   ros2 daemon stop; ros2 topic list   # stale daemon hides topics after camera reboots
   python3 measure_latency.py 10       # latency in ms, not billions = time sync works
   ```

## PX4 parameters (VIO only, no Vicon)

The pose reaches PX4 through `vicon_px4_bridge` (realflight_ws, branch `dev/nat_vio`, started by `scripts/prepare.sh`). It sends position, attitude and the camera's variances, but no velocity. It assumes the camera faces forward, level and upright on the drone. Checked against PX4 v1.16; reboot PX4 after changing.

| Parameter | Value | Why |
|---|---|---|
| `EKF2_EV_CTRL` | 11 | Fuse VIO horizontal + vertical position + yaw (no velocity is sent). |
| `EKF2_HGT_REF` | 3 (Vision) | Height from VIO. |
| `EKF2_GPS_CTRL` | 0 | No GPS indoors. |
| `EKF2_MAG_TYPE` | 5 (None) | Heading from VIO; the magnetometer is unreliable indoors. |
| `EKF2_BARO_CTRL` | 0 (optional) | Baro drifts indoors and in prop wash. |
| `EKF2_EV_DELAY` | 0 ms | The bridge sends the camera capture time and PX4 shifts it to its own clock, so there is no extra delay. Needs `UXRCE_DDS_SYNCT` = 1 (default). |
| `EKF2_EV_NOISE_MD` | 0 (default) | Use the camera's reported variances. |
| `EKF2_EVP_NOISE` | ~0.02 m (default 0.1) | Lower bound on position noise. At 0.1 the camera's ~12 mm is never used. Tune in flight. |
| `EKF2_EVA_NOISE` | ~0.05 rad (default 0.1) | Lower bound on attitude noise (camera reports ~0.3° = 0.006 rad). Tune in flight. |
| `EKF2_EV_POS_X/Y/Z` | measured, m | Camera position from the IMU, in body FRD (forward, right, down). |
| `EKF2_EV_QMIN` | 0 (default) | The bridge sends quality 0; anything higher rejects every sample. |

## Scripts

Run the Python ones with ROS sourced (`source /opt/ros/humble/setup.bash`) and the system Python.

- **`measure_latency.py [s]`:** rate, size and latency for colour, depth, grey, IMU and VIO.
- **`stereo_fov.py OUTDIR TAG`:** saves a grey and depth PNG, prints field of view from `camera_info`.
- **`depth_stats.py`:** depth encoding and value range in mm.
- **`grab_color.py OUTDIR`:** saves one colour JPEG per colour topic.
- **`insight9_uvc.sh [device]`:** UVC mode only. Lists `/dev/video*` streams, or previews one. Colour and depth work; stereo grey (`Y8I`) can't be read by ffmpeg.
- **`setup_chrony.sh`:** makes the host the camera's time server (sudo).

## Viewing depth

Depth is published as `mono16`, so `rqt_image_view` shows it almost black (its depth range controls only apply to `16UC1`). Use `rviz2` → Image display, which normalises the range.
