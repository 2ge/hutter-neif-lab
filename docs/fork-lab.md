# The fork lab

**Problem.** One neif-2.0 run takes 50+ hours. Testing a SEMCACHE idea from byte 0 means about 13 MB of transformer warm-up before the cache does anything. Cache ideas also pay more as the cache fills. Cold short windows therefore underestimate them, and full runs cost too much.

**Idea.** Run the compressor once. At checkpoints (for example 20, 30 and 40 MB), `fork()` one child per experiment. Each child changes its knobs, codes the next W bytes and reports its exact archive size. The parent keeps going untouched, and the result is a curve with A/B windows at several depths from one run.

## What the patch does (`patches/01-fork-lab-and-knobs.diff`)

- `runner.cpp`:
  - `NEIF_SCREEN_BYTES=N` codes only the first N bytes of the coder stream. The header still carries the full length, so every length-dependent part of the model behaves as in the full run.
  - `NEIF_CURVE=<file>` writes `<stream bytes> <archive bytes> <seconds>` every 1,000,000 stream bytes. The byte count comes from `Encoder::OutputSize()`, which is exact.
- `lab.h`, the fork driver:
  - When the stream position reaches `at`, it forks. Each child **isolates** itself: it gets private copies of every written file and every shared memory mapping, including the 14.7 GB sparse PPMd page file and the 2.35 GB memfd, so it can't disturb the parent.
  - The child sets knobs, codes `window` bytes and writes `lab/<at>_<name>/curve.txt` plus a line in `lab/results.txt` with bytes, seconds, rusage and VmHWM.
  - `NEIF_LAB_J` limits how many children are alive at once. `NEIF_LAB_HANDOFF` lets a child continue as a long run.
- `lab_knobs.h`: `noreset`, `semq`, `sems`, `semt`, `semflip`, plus spares, as an integer array `lab::K[]`. 0 means the default, so the parent's code path is unchanged.

## Validation we did

- A child named `base` with knobs `-` reproduced the parent's bytes exactly at 20 MB.
- The Hetzner main run (0→46 MB) was byte-identical to our local 22 MB reference for every MB up to 22. The servers had different CPUs (an Intel E5-1650 v3 and our local box), with the same build flags.
- Server and local runs of the same variant matched (m30s: +14 B at 14 MB on both).

## Costs and pitfalls

- **RAM:** a child is about 8.1 GB VmHWM plus a 2.35 GB memfd copy. At the 20 MB checkpoint with 9 children: parent 8.1 GB + 9 × 10.4 GB ≈ 102 GB.
- **Isolation time:** 2.4 to 5.5 s per child (copying the sparse page file).
- **Hyperthreads:** 6 cores with 12 threads ran about 2× slower per process when the threads were full. Use time only from runs that ran under the same load.
- The window must end before the parent's `NEIF_SCREEN_BYTES`. If the parent stops, the children die with it (we lost a wave to this).
- The processes appear as `memfd:cmix` (children, waves) or `5` (main), so a "wait until all done" loop must match both. A wrong wait loop cancelled our rented server early.
- Never rsync the children's `fd*_ppm.page` copies. They are sparse on the server and become 14.7 GB each once copied.
