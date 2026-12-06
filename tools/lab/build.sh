#!/bin/bash
# build.sh <srcdir> : builds comp9 in the neif-build container, log in <srcdir>/../build.log
set -u
S=$(readlink -f "$1")
docker run --rm --user "$(id -u):$(id -g)" --network none -v "$S:/w" -w /w neif-build:24.04 bash build.sh > "$S/../build.log" 2>&1
echo "EXIT $?" >> "$S/../build.log"
