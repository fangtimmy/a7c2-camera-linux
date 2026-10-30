#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HERE="$ROOT/scripts/chroot"
IMAGE="$ROOT/build/a7root-3g-ext2.img"
MKE2FS="${MKE2FS:-mke2fs}"

mkdir -p "$ROOT/build"
cd "$HERE"

docker build --platform linux/arm64 -t a7c2-chroot .
docker rm -f a7c2-rootfs-export 2>/dev/null || true
docker create --platform linux/arm64 --name a7c2-rootfs-export a7c2-chroot
rm -rf "$HERE/rootfs" "$HERE/rootfs.tar"
docker export a7c2-rootfs-export -o "$HERE/rootfs.tar"
docker rm a7c2-rootfs-export >/dev/null
mkdir -p "$HERE/rootfs"
tar -xpf "$HERE/rootfs.tar" -C "$HERE/rootfs" \
  --exclude='./dev/*' --exclude='./proc/*' --exclude='./sys/*' \
  --exclude='./run/*' --exclude='./tmp/*'
mkdir -p "$HERE/rootfs/dev" "$HERE/rootfs/proc" "$HERE/rootfs/sys" \
         "$HERE/rootfs/run" "$HERE/rootfs/tmp"
chmod 1777 "$HERE/rootfs/tmp"
rm -f "$IMAGE"
"$MKE2FS" -q -t ext2 -O ^64bit,^extent,^metadata_csum \
  -L A7ROOT -d "$HERE/rootfs" "$IMAGE" 3G
rm -rf "$HERE/rootfs" "$HERE/rootfs.tar"
echo "image: $IMAGE"
