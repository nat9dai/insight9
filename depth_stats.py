#!/usr/bin/env python3
"""Print encoding, size and value range (mm) of one depth frame.

Usage: python3 depth_stats.py
"""
import sys, time, rclpy, numpy as np
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

rclpy.init(); n = rclpy.create_node('insight9_depth_stats'); got = []
n.create_subscription(Image, '/camera/camera/depth/image_rect_raw', got.append, qos_profile_sensor_data)
end = time.time() + 10
while not got and time.time() < end: rclpy.spin_once(n, timeout_sec=0.1)
if not got: sys.exit('no depth frame in 10 s')

m = got[0]; d = np.frombuffer(bytes(m.data), np.uint16).reshape(m.height, m.width); v = d[d > 0]
print(m.encoding, m.width, 'x', m.height, ' zero pixels %', round(100 * (d == 0).mean(), 1))
print('mm  min/median/p95/max', v.min(), int(np.median(v)), int(np.percentile(v, 95)), v.max())
