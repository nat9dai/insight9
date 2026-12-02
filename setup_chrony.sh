#!/usr/bin/env bash
# Make this host the NTP server for the Insight 9 so its ROS timestamps match host time.
# Run once per host (needs sudo). Then check the camera's Time Sync page shows synced.
set -euo pipefail
sudo apt install -y chrony
# local stratum 10: keep serving time with no internet (e.g. in flight).
printf 'allow 169.254.10.0/24\nlocal stratum 10\n' | sudo tee /etc/chrony/conf.d/insight9.conf
sudo systemctl restart chrony
systemctl is-active chrony
