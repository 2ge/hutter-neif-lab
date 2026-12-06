#!/bin/bash
# sequential builds, 5 GB cap, cpus 4-7: bin/buildq.sh <srcdir>...
cd "${HUTTER_HOME:?}/exp"
while docker ps --format '{{.Names}}' | grep -q '^neifbuild_'; do sleep 20; done
for d in "$@"; do
  S=$(readlink -f "$d"); n=$(basename "$(dirname "$S")")
  docker run --rm --name "neifbuild_$n" --memory=5g --memory-swap=5g --cpuset-cpus=4-7 --user "$(id -u):$(id -g)" \
    --network none -v "$S:/w" -w /w neif-build:24.04 bash build.sh > "$(dirname "$S")/build.log" 2>&1
  echo "$n rc=$? $(ls -la "$S/comp9" 2>&1 | awk '{print $5}') $(sha256sum "$S/comp9" 2>/dev/null | cut -c1-16)"
done
