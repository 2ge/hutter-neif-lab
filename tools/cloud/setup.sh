#!/bin/bash
# setup.sh - runs ON the rented server (Hetzner rescue system, as root).
# Formats the first unused SSD/NVMe, mounts it on /w, fetches enwik9 and checks it, records the machine.
set -euo pipefail
exec > >(tee -a /root/setup.log) 2>&1
echo "== setup $(date -Is)"
SHA=159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc
if ! mountpoint -q /w; then
  # largest non-removable disk without partitions in use
  DEV=$(lsblk -dnbo NAME,SIZE,TYPE,ROTA | awk '$3=="disk"' | sort -k4,4n -k2,2nr | head -1 | awk '{print "/dev/"$1}')
  echo "disk: $DEV"; lsblk -o NAME,SIZE,ROTA,MODEL
  wipefs -a "$DEV"
  mkfs.ext4 -q -F -L hutter "$DEV"
  mkdir -p /w; mount -o noatime "$DEV" /w
fi
mkdir -p /w/out
{
  echo "date $(date -Is)"; uname -a; lscpu; free -g; lsblk -o NAME,SIZE,ROTA,MODEL
  grep -m1 -o 'avx2' /proc/cpuinfo || echo "NO AVX2"
  cat /sys/kernel/mm/transparent_hugepage/enabled
  nproc
} > /w/out/sysinfo.txt
cd /w
if [ ! -f enwik9 ]; then
  curl -sSfL -o enwik9.zip https://mattmahoney.net/dc/enwik9.zip
  if command -v unzip >/dev/null; then unzip -q enwik9.zip
  else python3 -c 'import zipfile; zipfile.ZipFile("enwik9.zip").extractall(".")'; fi
  rm enwik9.zip
fi
echo "$SHA  enwik9" | sha256sum -c -
command -v vmstat >/dev/null || echo "no vmstat"
echo "== setup OK $(date -Is)"
