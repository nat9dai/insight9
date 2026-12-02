#!/usr/bin/env python3
"""Print rate, resolution and latency of the Insight 9 ROS topics.

Usage: python3 measure_latency.py [seconds]   (default 10)
Latency = host receive time - header.stamp. Only meaningful when the camera's
Time Sync page shows synced (chrony on this host); otherwise it prints huge numbers.
"""
import sys, time, statistics as st, rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image, CompressedImage, Imu
from rosidl_runtime_py.utilities import get_message

P = '/camera/camera/'
topics = {'color/image_rect_raw/compressed': CompressedImage, 'depth/image_rect_raw': Image,
          'infra1/image_rect_raw': Image, 'imu': Imu}
duration = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0

rclpy.init(); n = rclpy.create_node('insight9_measure')
time.sleep(1)  # let discovery fill in the topic list before looking up the VIO type
for t, typ in n.get_topic_names_and_types():
    if t == P + 'vio_100hz': topics['vio_100hz'] = get_message(typ[0])

rec = {t: [] for t in topics}; res = {}
def cb(t):
    def f(m):
        now = time.time(); s = m.header.stamp
        rec[t].append((now, now - (s.sec + s.nanosec * 1e-9)))
        if hasattr(m, 'width'): res[t] = f'{m.width}x{m.height} {m.encoding}'
        elif hasattr(m, 'format'): res[t] = f'{m.format} {len(m.data) // 1024} KB'
    return f
for t, typ in topics.items(): n.create_subscription(typ, P + t, cb(t), qos_profile_sensor_data)

end = time.time() + duration
while time.time() < end: rclpy.spin_once(n, timeout_sec=0.01)

for t, r in rec.items():
    if len(r) < 2: print(f'{t:34s} no data'); continue
    hz = (len(r) - 1) / (r[-1][0] - r[0][0]); ages = sorted(a * 1000 for _, a in r)
    print(f'{t:34s} {hz:6.1f} Hz  latency med {st.median(ages):8.1f} ms  p95 {ages[int(.95 * len(ages))]:8.1f}  {res.get(t, "")}')
