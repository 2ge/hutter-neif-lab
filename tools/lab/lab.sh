#!/bin/bash
# lab.sh <comp9> <rundir> <screen_bytes> <cpus> <plan> <J> <memcap> -- fork-lab run in the run image
set -eu
H=${HUTTER_HOME:?set HUTTER_HOME to your checkout (needs exp/, data/enwik9)}
RUN=$(readlink -f "$2"); mkdir -p "$RUN/tmp"; cp -f "$(readlink -f "$5")" "$RUN/plan.txt"
exec docker run --rm --name "neiflab_$(basename "$RUN")" --cpuset-cpus="$4" --memory="$7" --memory-swap="$7" \
  --cap-add PERFMON --cap-add SYS_ADMIN --security-opt seccomp=unconfined --network none -e NEIF_CURVE="$RUN/curve.txt" -e NEIF_LAB="$RUN/plan.txt" -e NEIF_LAB_DIR="$RUN/lab" -e NEIF_LAB_J="$6" ${LAB_ENV:+-e "$LAB_ENV"} \
  -e HOST_UG="$(id -u):$(id -g)" -v "$H:$H" -v "$RUN/tmp:/tmp" -w "$H/exp" \
  neif-run:24.04 bash -c "bash $H/exp/bin/screen_run.sh $(readlink -f "$1") $RUN $3 $4; while pgrep -x 5 >/dev/null; do sleep 10; done"
