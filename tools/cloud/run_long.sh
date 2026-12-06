#!/bin/bash
# run_long.sh <name> <knobs> <end_bytes> - long A/B on the rented box beside run.sh: own dir /w/run_<name>,
# parent codes to 1 MB, forks ONE child with <knobs> for the window 1 MB -> <end_bytes>, then exits (HANDOFF).
# Compare child curve (/w/out/long_<name>/lab/1000000_<name>/curve.txt) with run.sh's parent curve (/w/out/curve.txt).
# oom_score_adj 1000: if RAM runs out, the kernel kills this run first, never the main batch.
set -euo pipefail
NAME=$1; KN=$2; END=$3
R=/w/run_$NAME; O=/w/out/long_$NAME; mkdir -p $R $O
cd $R; cp -f ${BIN:-/w/comp9} ./comp9; ln -sf /w/enwik9 enwik9
echo "1000000 $((END-1000000)) $NAME $KN" > $O/plan.txt
date -Is > $O/start.txt
echo 1000 > /proc/self/oom_score_adj
set +e
NEIF_SCREEN_BYTES=$END NEIF_CURVE=$O/curve_parent.txt NEIF_LAB=$O/plan.txt NEIF_LAB_DIR=$O/lab NEIF_LAB_J=1 NEIF_LAB_HANDOFF=1 \
  ./comp9 > $O/log_parent.txt 2>&1
echo "parent rc=$? $(date -Is)" >> $O/start.txt
