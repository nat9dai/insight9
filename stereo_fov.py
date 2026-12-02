#!/usr/bin/env python3
"""Save one grey and one depth frame and print the stereo field of view.

Usage: python3 stereo_fov.py OUTDIR TAG    -> OUTDIR/TAG_grey.png, OUTDIR/TAG_depth.png
FOV comes from /camera/camera/infra1/camera_info. Depth PNG maps 0-4 m to black-white.
Needs ffmpeg on PATH to write the PNGs.
"""
import sys, time, math, subprocess, rclpy, numpy as np
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image, CameraInfo

out, tag = sys.argv[1], sys.argv[2]; P = '/camera/camera/'
rclpy.init(); n = rclpy.create_node('insight9_fov'); got = {}
for k, t, typ in [('grey', 'infra1/image_rect_raw', Image), ('depth', 'depth/image_rect_raw', Image),
                  ('info', 'infra1/camera_info', CameraInfo)]:
    n.create_subscription(typ, P + t, lambda m, k=k: got.setdefault(k, m), qos_profile_sensor_data)
end = time.time() + 15
while len(got) < 3 and time.time() < end: rclpy.spin_once(n, timeout_sec=0.1)
if len(got) < 3: sys.exit(f'no data on: {sorted({"grey", "depth", "info"} - set(got))}')

def png(name, arr):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{arr.shape[1]}x{arr.shape[0]}',
                    '-i', '-', '-frames:v', '1', '-update', '1', f'{out}/{tag}_{name}.png'], input=arr.tobytes(), check=True)

g = got['grey']; png('grey', np.frombuffer(bytes(g.data), np.uint8).reshape(g.height, g.width))
d = got['depth']; dd = np.frombuffer(bytes(d.data), np.uint16).reshape(d.height, d.width)  # mm
png('depth', np.clip(dd / 4000 * 255, 0, 255).astype(np.uint8))  # fixed 0-4 m scale so runs compare
i = got['info']; fx, fy = i.k[0], i.k[4]
print(f'{tag}: grey {g.width}x{g.height}  depth {d.width}x{d.height}  fx {fx:.1f} fy {fy:.1f}')
print(f'  HFOV {math.degrees(2 * math.atan(i.width / 2 / fx)):.1f} deg  VFOV {math.degrees(2 * math.atan(i.height / 2 / fy)):.1f} deg')
v = dd[dd > 0]; print(f'  depth valid {100 * v.size / dd.size:.1f}%  median {int(np.median(v))} mm')
