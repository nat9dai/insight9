#!/usr/bin/env python3
"""Save one colour JPEG from each colour topic and print rate and camera_info size.

Usage: python3 grab_color.py OUTDIR    -> OUTDIR/image_raw.jpg, OUTDIR/image_rect_raw.jpg
image_raw/compressed only has data when the colour format is NV12.
"""
import sys, time, rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CompressedImage, CameraInfo

out = sys.argv[1]
topics = ['/camera/camera/color/image_raw/compressed', '/camera/camera/color/image_rect_raw/compressed']
rclpy.init(); n = rclpy.create_node('insight9_grab')
got, stamps = {}, {t: [] for t in topics}
def cb(t):
    def f(m):
        stamps[t].append(time.time())
        if t not in got:
            got[t] = m
            open(f"{out}/{t.split('/')[-2]}.jpg", 'wb').write(bytes(m.data))
    return f
for t in topics: n.create_subscription(CompressedImage, t, cb(t), qos_profile_sensor_data)
info = {}
n.create_subscription(CameraInfo, '/camera/camera/color/camera_info', lambda m: info.setdefault('i', m), qos_profile_sensor_data)

end = time.time() + 8
while time.time() < end: rclpy.spin_once(n, timeout_sec=0.1)
for t in topics:
    s = stamps[t]; hz = (len(s) - 1) / (s[-1] - s[0]) if len(s) > 1 else 0
    m = got.get(t)
    print(t, 'frames', len(s), f'{hz:.1f} Hz', 'format', m.format if m else None, 'bytes', len(m.data) if m else 0)
if 'i' in info: print('camera_info', info['i'].width, 'x', info['i'].height)
