#!/usr/bin/env bash
# Find the Looper Insight 9 in UVC mode, list its video streams, and preview one.
#   ./insight9_uvc.sh              list streams (waits for UVC mode if needed)
#   ./insight9_uvc.sh /dev/video2  live preview of that stream
# UVC mode is set with the slide switch on top of the camera (red = UVC). Needs firmware >= v2.0.1.
set -euo pipefail

VID=3652 PID=0b5c
WAIT=${WAIT:-30}   # seconds to wait for the camera to re-enumerate after the switch

fmts() { ffmpeg -hide_banner -f v4l2 -list_formats all -i "$1" 2>&1 | grep -E 'Raw|Compressed' | sed 's/^\[[^]]*\] */   /' || true; }

if [[ $# -ge 1 ]]; then
  case $(fmts "$1") in
    *gray16le*) vf="lut=c0='clip(val*16,0,65535)'," ;;  # depth is mm; x16 maps 0-4 m to black-white
    *Unsupported*) echo "$1 is the stereo grey stream (Y8I, left/right interleaved). ffmpeg/GStreamer can't read it;"
                   echo "use LooperRobotics/insight-view, or v4l-utils: v4l2-ctl -d $1 --stream-mmap --stream-to=grey.raw"; exit 1 ;;
    *) vf="" ;;
  esac
  # Colour is portrait 1088x1920, so cap the window height to fit the screen.
  # Camera repeats some frame timestamps; the xv window warns on every one, so hide only that line.
  exec ffmpeg -hide_banner -loglevel error -f v4l2 -i "$1" -vf "${vf}scale=-2:'min(ih,900)',format=yuv420p" -f xv "Insight 9 $1" 2> >(grep -v "non monotonically" >&2)
fi

usb_dev() {  # sysfs dir of the camera, e.g. /sys/bus/usb/devices/2-1
  for d in /sys/bus/usb/devices/*; do
    [[ -f $d/idVendor && $(<"$d/idVendor") == "$VID" && $(<"$d/idProduct") == "$PID" ]] && { echo "$d"; return; }
  done
}

cam_nodes() {  # capture nodes of this camera; UVC also adds metadata nodes, which list no formats
  local dev; dev=$(usb_dev) || true
  [[ -n $dev ]] || return 0
  dev=$(realpath "$dev")
  for v in /sys/class/video4linux/video*; do
    [[ -e $v ]] || continue
    [[ $(realpath "$v/device") == "$dev"/* && -n $(fmts "/dev/$(basename "$v")") ]] && echo "/dev/$(basename "$v")"
  done
  return 0  # else the last failed test leaks out and set -e kills the script
}

[[ -n $(usb_dev) ]] || { echo "Insight 9 ($VID:$PID) not found on USB. Check the cable (USB 3, 5 Gbps+)."; exit 1; }

nodes=$(cam_nodes)
if [[ -z $nodes ]]; then
  echo "Camera is in ROS mode (USB network only, no /dev/video)."
  echo "Slide the switch on top of the camera to UVC (red). Waiting up to ${WAIT}s..."
  for ((i = 0; i < WAIT; i++)); do
    sleep 1
    nodes=$(cam_nodes)
    [[ -n $nodes ]] && break
  done
  [[ -n $nodes ]] || { echo "No UVC stream appeared. Check the switch, and that firmware is v2.0.1 or newer."; exit 1; }
fi

for n in $nodes; do
  echo "== $n  ($(<"/sys/class/video4linux/$(basename "$n")/name"))"
  fmts "$n"
done
echo
echo "Preview one with: $0 <device>   e.g. $0 $(head -n1 <<<"$nodes")"
