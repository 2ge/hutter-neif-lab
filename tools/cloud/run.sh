#!/bin/bash
# run.sh <screen_bytes> <J> - runs ON the rented server. Expects /w/comp9 (lab build), /w/plan.txt, /w/enwik9.
# The parent codes <screen_bytes> of the stream (= baseline + exact curve); the plan forks the knob children.
# Everything lands in /w/out: curve.txt, lab/ (results.txt, lab.log, per-child curve/log), monitor.log, vmstat.log.
set -euo pipefail
N=$1; J=$2
R=/w/run; mkdir -p $R /w/out
cd $R
cp -f /w/comp9 ./comp9; ln -sf /w/enwik9 enwik9
sha256sum comp9 > /w/out/comp9.sha256
cp /w/plan.txt /w/out/plan.txt
# monitors: vmstat every 60 s; process table + memory every 5 min
(vmstat -t 60 > /w/out/vmstat.log 2>&1 &) || true
( while true; do { date -Is; free -m | sed -n 2p; ps -eo pid,ppid,stat,etimes,times,rss,comm --sort=-rss | head -12; df -h /w | tail -1; } >> /w/out/monitor.log; sleep 300; done ) &
MON=$!
date -Is > /w/out/start.txt
set +e
NEIF_SCREEN_BYTES=$N NEIF_CURVE=/w/out/curve.txt NEIF_LAB=/w/plan.txt NEIF_LAB_DIR=/w/out/lab NEIF_LAB_J=$J \
  ./comp9 > /w/out/log_parent.txt 2>&1
echo "parent rc=$? $(date -Is)" >> /w/out/start.txt
# children are waited for inside the parent (lab::Drain); make sure none is left
# wait for EVERY compressor on the box (main "5" and the waves/long runs, whose comm is "memfd:cmix")
while pgrep -x 5 >/dev/null || pgrep -f "^memfd:cmix" >/dev/null || pgrep -f "run_(wave|long).sh" >/dev/null; do sleep 30; done
kill $MON 2>/dev/null
date -Is > /w/out/DONE
