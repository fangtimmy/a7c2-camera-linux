#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
IMG="${A7C2_IMAGE:-$ROOT/build/a7root-3g-ext2.img}"
DEV="${1:-}"
if [ -z "$DEV" ] || [ ! -e "$DEV" ]; then
  echo "usage: A7C2_IMAGE=/path/to/image.img $0 /dev/diskN"
  exit 1
fi
if [ ! -f "$IMG" ]; then echo "image not found: $IMG"; exit 1; fi
INFO=$(diskutil info "$DEV")
echo "$INFO" | grep -q "Device Location:.*External" || { echo "not an external disk"; exit 1; }
echo "$INFO" | grep -q "Whole:.*Yes" || { echo "not a whole disk"; exit 1; }
echo "$INFO" | grep -E "Device / Media Name|Disk Size|Device Location|Whole|Protocol"
DISK_BYTES=$(echo "$INFO" | sed -n 's/.*(\([0-9][0-9]*\) Bytes).*/\1/p' | head -1)
IMG_BYTES=$(stat -f%z "$IMG")
if [ -n "$DISK_BYTES" ] && [ "$IMG_BYTES" -gt "$DISK_BYTES" ]; then
  echo "image ($IMG_BYTES) larger than disk ($DISK_BYTES)"; exit 1
fi
echo
echo "WARNING: this erases $DEV and writes $IMG"
read -r -p "Type ERASE to continue: " answer
[ "$answer" = "ERASE" ] || { echo "cancelled"; exit 1; }
diskutil unmountDisk "$DEV"
sudo dd if="$IMG" of="/dev/r${DEV#/dev/}" bs=4m
sync
echo "done; insert the card into the camera"
