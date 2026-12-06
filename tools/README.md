# tools

- `lab/`: `build.sh`/`buildq.sh` build a patched tree in the Docker image (`Dockerfile.build`). `lab.sh <comp9> <rundir> <screen_bytes> <cpus> <plan> <J> <memcap>` runs a fork-lab job in the run image (`Dockerfile.run`); it needs `HUTTER_HOME` (with `exp/bin/screen_run.sh`, `data/enwik9`). `plan_*.txt` are the plans we used.
- `cloud/`: the scripts we ran on a rented server. `setup.sh` (disk + enwik9 sha check); `run.sh <N> <J>` (main run + forks; waits for every compressor before writing DONE); `run_wave.sh <name> <N> <J>` (another binary from 0 with its own forks); `run_long.sh <name> <knobs> <end>` (a knob run handed off at 1 MB; `BIN=` picks the binary). Server ordering and credential handling are not included.
- `offline/`: studies on a dump of SEMCACHE keys. Build the dump with `patches/00` and `NEIF_SEM_DUMP=<file>`.
  - `sim_keys.py`: key variants plus a kNN readout.
  - `fit_w.py`: fits the LDA64 int8 W and writes the header (`n9_w_full.h` is the one we used).
  - `lsh_recall.py`: emulates neif's LSH index; env `LSH_GEOM`, `LSH_FLIPS`, `LSH_VAR`, `LSH_SK`, `LSH_PRE`.
  - `sweep_tk.py`, `temp_class.py`, `smax_dist.py`, `b2_region.py`: the studies in docs/experiments.md.
  - `weights_sizing.py`: entropy of the int4 weights; needs `NEIF_SRC`.
  - `neif31_c5_decode.py`, `neif31_canon_cmp.py`: our Python port of cmix-neif-3.1's container decoder and the order-independent comparison.
