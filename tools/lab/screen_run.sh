#!/bin/bash
# screen_run.sh <comp9> <rundir> <screen_bytes> <cpu> [decode]
# Encoder screen on the first <screen_bytes> of neif's coder stream, pinned to <cpu>.
# Writes <rundir>/metrics.txt (payload size, times, instructions if perf, peak tree RSS).
# With "decode": also runs archive9 (self-extractor) and compares the decoded prefix.
set -eu
trap '[ -n "${HOST_UG:-}" ] && chown -R "$HOST_UG" "$RUN" 2>/dev/null || true' EXIT
COMP=$(readlink -f "$1"); RUN=$2; N=$3; CPU=$4; DEC=${5:-}
ENWIK9=${ENWIK9:-$HUTTER_HOME/data/enwik9}
mkdir -p "$RUN"; cd "$RUN"; RUN=$(pwd -P)
cp -f "$COMP" ./comp9; ln -sf "$ENWIK9" enwik9
desc() { local p; for p in $(pgrep -P "$1"); do echo "$p"; desc "$p"; done; }
sample() { # peak RSS (KiB) summed over the whole process tree of $1
  local root=$1 peak=0 cur pids
  while kill -0 "$root" 2>/dev/null; do
    pids="$root $(desc "$root")"
    cur=$(for p in $pids; do awk '/^VmRSS/{print $2}' /proc/$p/status 2>/dev/null; done | awk '{s+=$1} END{print s+0}')
    if [ "$cur" -gt "$peak" ]; then peak=$cur; echo "$peak" > .peak_rss; fi
    sleep 2
  done
}
run() { # label cmd...
  local label=$1; shift
  local t0=$(date +%s.%N)
  ( NEIF_SCREEN_BYTES=$N exec taskset -c "$CPU" /usr/lib/linux-tools/6.8.0-151-generic/perf stat -x, -o "perf_$label.txt" -e instructions:u -- /usr/bin/time -v -o "time_$label.txt" "$@" ) > "log_$label.txt" 2>&1 &
  local pid=$!; echo 0 > .peak_rss; sample $pid & local sp=$!
  wait $pid; local rc=$?; wait $sp || true
  local t1=$(date +%s.%N)
  echo "$label rc=$rc wall_s=$(echo "$t1-$t0"|bc) user_s=$(grep 'User time' time_$label.txt|awk '{print $NF}') maxrss_single_kib=$(grep 'Maximum resident' time_$label.txt|awk '{print $NF}') peak_tree_rss_kib=$(cat .peak_rss) instr_u=$(grep instructions perf_$label.txt|cut -d, -f1)" >> metrics.txt
  return $rc
}
: > metrics.txt
echo "screen_bytes=$N comp9_sha256=$(sha256sum comp9|cut -c1-16) cpu=$CPU date=$(date -Is)" >> metrics.txt
run enc ./comp9
echo "payload: $(grep -a -o "[0-9]* bytes -> [0-9]* bytes" log_enc.txt | tail -1)" >> metrics.txt
ls -la >> metrics.txt
if [ "$DEC" = decode ]; then
  mkdir -p dec; cp archive9 dec/; cd dec
  run dec ./archive9 || true; cat metrics.txt >> ../metrics.txt; rm -f ppm.page
  cd "$RUN"
  head -c "$N" archive9.stream > .stream_prefix 2>/dev/null || true
  if cmp -s .stream_prefix dec/.screen_decoded; then echo "roundtrip OK" >> metrics.txt; else echo "roundtrip FAIL" >> metrics.txt; fi
fi
