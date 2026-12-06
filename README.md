# neif-lab: two days of measured experiments on cmix-neif-2.0 (Hutter Prize, enwik9)

We tried to beat [cmix-neif-2.0](https://github.com/marwoelk/cmix-neif-2.0) (S = 93,388,956 B) by the 1 % the Hutter Prize asks for, using **CPU only**. We did not get there, and we are stopping. This repo holds everything we measured, so nobody has to pay to run these experiments again:

- **a fork lab**: it forks a running compressor at a checkpoint and A/B tests settings from that warm state, bit-exact (`patches/01`);
- **real-compression results** for 20+ variants, both the gains and the dead ends;
- **offline studies** of neif's semantic cache (SEMCACHE), with the warning that their numbers **do not transfer**;
- the mistakes that cost us time, so you can avoid them.

> TL;DR — On CPU, the cache and mixer knobs in neif-2.0 are close to exhausted. The changes that gain are: no BITLSTM reset (≈ −15 B/MB), 6 LSH probe flips (≈ −25 B/MB), HutterPrize2's ACT16 (≈ −90 B/MB) and cmix-neif-3.1's weight container (−35 KB). Stacked, that's roughly −120 KB on the whole file. The 1 % target needs about −934 KB. A gap that size can only come from a better transformer, which needs GPU training.

## Results at a glance

All numbers are archive bytes from real compression, compared with the unchanged run over the same window (negative = smaller = better). They come from the fork lab or from runs started at byte 0. Hardware: one Hetzner E5-1650 v3 server and a local x86-64-v3 box. The curves were byte-identical on both machines.

### Works (small)

| change | result | per MB | credit |
|---|---|---|---|
| **noreset**: don't zero the BITLSTM state at every sequence window | −51 / −46 / −65 B per 4 MB window at 20 / 30 / 40 MB; −932 B cumulative at 29 MB | ≈ −15 B/MB (plus ≈ −750 B in the first 13 MB) | first in [ex-girlfriend 2.0](https://github.com/rlanday/ex-girlfriend) (`BITL_SEQ=0`) |
| **more probe flips** in the SEMCACHE SimHash lookup (3 → 4/5/6) | at 20 MB over 2 MB: −24 / −43 / −56 B; 6 flips over 14→18 MB: −95 B | ≈ −25 B/MB for 6 flips | ex-girlfriend 2.0 uses 15 flips |
| 15 flips | −99 B over 14→18 MB (6 flips: −95 B) | | flips saturate at about 6 |
| noreset + flips | the gains add up (−842 B = −794 − 48 at 14 MB) | | |
| **ACT16** (port of HutterPrize2's 16-bit activations, `patches/08`) | −365 B at 18 MB (from 0; transformer active from ~13 MB) | **≈ −90 B/MB** | [HutterPrize2](https://github.com/DeanCooper777/HutterPrize2) |
| cmix-neif-3.1 weight container | −34,936 B in S (lossless, verified by us) | one-off | [cmix-neif-3.1](https://github.com/OleksandrDreval/cmix-neif-3.1) |

### Tested and dead

| idea | offline result | real compression |
|---|---|---|
| **N9: a learned LDA projection for the SEMCACHE key** (64-dim int8, next-byte classes), our own idea, novel among compressors as far as we know | kNN readout −0.08 to −0.14 bits/byte, better neighbours (top-1 0.4631 vs 0.4567), better through the real LSH index | **+122 B at 20 MB** (worse with every MB) |
| N9b: N9 with the similarity-class thresholds remapped to the new cosine distribution | — | +64 B at 17 MB |
| cache thresholds and temperature (lookup 990→995/999, store 950→970, T 20→15/30) | best offline T ≈ 0.045–0.065 | ±4 to +243 B per 4 MB at 20/30/40 MB: noise or worse. The mixer and SSE stages after the cache already rescale its confidence |
| 30 entries per LSH bucket instead of 15 | recall@32 0.275 → 0.404, readout −0.095 b/B | −15 B at 18 MB at +1 GB RAM (not worth it); with 8-byte slots and a 32-bit sketch (same RAM): **+125 B** |
| re-rank 256 candidates instead of 128 | −0.005 b/B (3 flips), −0.019 (6 flips) | +1 B at 18 MB |
| more tables, bigger buckets, rotation, per-dim balance, SOAR second insert | ≤ ±0.02 b/B, or worse | not built |
| separate LDA key per text region (markup vs prose) | 3.236 vs 3.143 b/B, so worse | not built |
| temperature per match class (s_max, margin, agreement) | −0.013 b/B | not built (temperature doesn't transfer, see above) |
| lossless re-coding of the int4 transformer weights with context models | per-column/row/neighbour/previous-layer contexts give 0; weights are ~iid at 3.18 bits/weight | — |
| template-family transform (N4), after excluding redirects and census | families ≤ 1 MB each | not built |

**The main lesson:** offline proxies for the cache (kNN readout bits/byte, recall@K) were wrong in sign twice (N9, kM). Only real compression decides, and from a warm state, because cache ideas only matter once the cache is full. The fork lab does exactly that.

### Checked from other public work

- **[cmix-neif-3.1](https://github.com/OleksandrDreval/cmix-neif-3.1)** claims −43,849 B. We decoded their new weight container ourselves (a Python port of their decoder, `tools/offline/neif31_*`). It is **lossless**: all 597 tensors are identical up to the order of interchangeable units, and it saves −34,936 B in S. Their other parts (+1.8 KB of code, −10.7 KB of payload from rounding-level noise) don't transfer. The full score is unverified: no full decode, and compression ran about 0.13 h over neif-2.0's time on the same CPU family.
- **NEIF_ACT16** from [HutterPrize2](https://github.com/DeanCooper777/HutterPrize2) (16-bit activations at three matmul sites): ported as `patches/08`. **We measured it in real compression: −365 B at 18 MB** vs the unchanged build. The per-MB gains are −74, +2, −97, −93 and −103 B once the transformer switches on (at about 13 MB). That's ≈ −90 B/MB, the best CPU change we found, and roughly −44 KB on the full file if it holds. Upstream estimated −66 KB. We didn't measure the time cost. The dot products stay exact integers, so it is Intel/AMD-safe, but PEXT is slow on Zen1/Zen2.

## What we would do with a GPU budget

1. Finish the transformer training that beehive stopped early. Their eval was still falling at epoch 930 of 2,000 (≈ −1.7 MB of CE before QAT). Rough cost ≈ 670 RTX 5090-hours.
2. ParetoQ-style 2–3-bit weights instead of 4-bit at the same size ([2502.02631](https://arxiv.org/abs/2502.02631)).
3. Rate-aware re-rounding of the weights ([CERWU](https://arxiv.org/abs/2505.18758)). neif already trains with a size term, so expect less than the paper reports.

Papers and repos we checked, with verdicts: `docs/related-work.md`.

## Repo layout

```
patches/   diffs against cmix-neif-2.0 (00 key dump, 01 fork lab + knobs, 02-08 variants)
tools/lab/       Docker build/run scripts, fork-lab plan files
tools/cloud/     the server-side batch scripts (main run, waves, long runs)
tools/offline/   SEMCACHE key/LSH studies on a dump of cache keys, weight-entropy sizing, neif-3.1 decoder port
results/server/  Hetzner curves (main 0->46 MB, waves, long runs) + fork_results.txt
results/local/   local curves (reference 22 MB, m30, m30s, p256, f15, ...)
results/offline/ logs of the offline studies
docs/            fork-lab.md, experiments.md (all numbers), lessons.md, related-work.md,
                 ideas.md (every idea we proposed, incl. untested), lab-notebook.md (full
                 chronological log of the project), summary.md
```

## How to use the fork lab

See `docs/fork-lab.md`. In short: apply `patches/01` to cmix-neif-2.0, build in the Docker image, and run with:

```
NEIF_CURVE=curve.txt NEIF_LAB=plan.txt NEIF_LAB_DIR=lab NEIF_LAB_J=3 ./comp9
```

plan.txt holds lines of `<at_bytes> <window_bytes> <name> <knobs>`, for example `20000000 4000000 noreset noreset`. Knobs: `noreset`, `semq`, `sems`, `semt`, `semflip` (= flips + 1).

A child costs about 8 GB RSS plus a 2.35 GB memfd copy. Plan your RAM before the checkpoint, not after.

## License and credits

GPL-3.0, like cmix-neif-2.0, which this builds on. Credits: cmix-neif-2.0 (marwoelk), [cmix-neif-beehive](https://github.com/galqiwi/cmix-neif-beehive), ex-girlfriend 2.0 (noreset, flips), HutterPrize2 (ACT16), cmix-neif-3.1 (container codec). The experiments, the fork lab and the N9 study are ours.
