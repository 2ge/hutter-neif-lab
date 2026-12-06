#!/bin/bash
# run_wave.sh <name> <N> <J> - extra lab wave beside run.sh: binary /w/comp9_<name>, plan /w/plan_<name>.txt,
# dir /w/run_<name>, output /w/out/wave_<name> (curve.txt, lab/). oom_score_adj 500 (main batch 0, long runs 1000).
set -euo pipefail
NAME=$1; N=$2; J=$3
R=/w/run_$NAME; O=/w/out/wave_$NAME; mkdir -p $R $O
cd $R; cp -f /w/comp9_$NAME ./comp9; ln -sf /w/enwik9 enwik9
cp /w/plan_$NAME.txt $O/plan.txt; sha256sum comp9 > $O/comp9.sha256
date -Is > $O/start.txt
echo 500 > /proc/self/oom_score_adj
set +e
NEIF_SCREEN_BYTES=$N NEIF_CURVE=$O/curve.txt NEIF_LAB=$O/plan.txt NEIF_LAB_DIR=$O/lab NEIF_LAB_J=$J ./comp9 > $O/log_parent.txt 2>&1
echo "parent rc=$? $(date -Is)" >> $O/start.txt
