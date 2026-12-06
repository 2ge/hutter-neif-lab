# All experiments in detail

Base: cmix-neif-2.0 source (sha of the weights container 729694cb…), built in Docker (clang 18, `-march=x86-64-v3`, PGO profile of the release). "Main" means the unchanged build. All deltas are archive bytes in the same stream window; negative = better. Raw curves are in `results/`.

## 1. Server batch (Hetzner E5-1650 v3, 6C/12T, 128 GB, 2026-12-05)

Main run 0→46 MB = 7,577,879 B (curve `results/server/main_curve.txt`), byte-identical to our local reference for 0–22 MB.

### Fork checkpoints, 4 MB windows (`fork_results.txt`)

| knob | 20→24 MB | 30→34 MB | 40→44 MB |
|---|---|---|---|
| main bytes in window | 555,486 | 670,509 | 701,542 |
| noreset | −51 | −46 | −65 |
| sems = 970 (store more) | −36 | −4 | −6 |
| semq = 995 | −16 | +14 | +25 |
| semq = 999 | −16 | +22 | +40 |
| semt = 15 | +74 | +30 | +61 |
| semt = 30 | +127 | +243 | (killed, RAM) |
| semflip = 2 (1 flip) | +268 | — | (killed) |
| semflip = 1 (0 flips) | +889 | — | (killed) |

### Flips wave (build with the flip cap at 6), forks at 20 MB

| flips | Δ at 21 MB | Δ at 22 MB |
|---|---|---|
| 4 | −12 | −24 |
| 5 | −19 | −43 |
| 6 | −25 | −56 |

The parent stopped at 22 MB because of our screen-length bug, so the 24 MB points are missing.

### Long runs from 1 MB (cumulative Δ vs main)

| run | result |
|---|---|
| noreset | −762 @13, −905 @27, −932 @29 MB (stopped there; flat since about 20 MB) |
| sems = 970 | −63 to −83 from 22 MB on, −69 @29 MB |
| noreset + sems 970 + semq 995 | −794 @14, −801 @16 MB |
| 6 flips (correct build, rerun) | −45 @14 MB (first cache MB), then server cancelled |
| noreset + 6 flips | −842 @14 MB |

### N9 waves (from 0 MB)

| build | 14 MB | 15 | 16 | 17 | 18 | 19 | 20 |
|---|---|---|---|---|---|---|---|
| n9 (learned LDA key) | −22 | 0 | +36 | +68 | +78 | +98 | +122 |
| n9b (n9 + remapped similarity classes 840/947) | −24 | +1 | +31 | +64 | | | |

m30s on the server: +14 @14, +35 @15 MB, identical to the local run.

## 2. Local runs (x86-64-v3 desktop, one core each)

| build | what | result vs reference |
|---|---|---|
| m30 | 30 slots per bucket (16-byte slots, +1 GB) | +7 @16, −2 @17, **−15 @18 MB** |
| m30s | 30 slots, 8-byte slots, 32-bit sketch (same RAM) | +14, +35, +58, +89, **+125 @18 MB** |
| p256 | re-rank 256 candidates (kPre) | −3, +5, +9, …, **+1 @18 MB** |
| p256 child, 6 flips from 14 MB | | **−95 B vs its parent over 14→18 MB** |
| f15 child, 15 flips from 14 MB | flip cap raised to 15 | **−99 B vs its parent over 14→18 MB** (6 flips: −95) |
| act16 (from 0 MB) | HutterPrize2's 16-bit activations (patch 08) | 0 B up to 13 MB (transformer off), then −74 @14, −72 @15, −169 @16, −262 @17, **−365 @18 MB** |

## 3. Offline studies (dump of 13–35.5 MB of SEMCACHE keys and next bytes)

Metric: kNN readout bits/byte of the cache alone. Lower is better, **and it does not predict real compression** (see lessons.md).

| study | result |
|---|---|
| key variants (database 25–29 MB, queries 29–31 MB) | base 3.2353; raw 192 dims 3.2101; LDA64 int4 3.2052; LDA64 int8 3.1771; int8 W fitted on 13–25 MB 3.1510; PCA128 3.2554; LDA 32/48/96, whitened and concatenated: all worse than LDA64 |
| late window (queries 34–35.5 MB) | base 3.1990, LDA64 int4 3.1562, LDA64 int8 3.1143 |
| temperature × K sweep | LDA wins every cell; best offline T 0.03–0.065 (neif uses 0.020) |
| emulated LSH index (16 tables × 18 bits, 15 slots) | recall@32: 0.275 at 3 flips, 0.302 at 4, 0.339 at 6 (base key); readout 3.5717 / 3.5384 / 3.5109, vs exact kNN 3.2353 |
| index geometry | 24 tables 0.349; 16-bit buckets 0.192; 30 slots 0.404 (readout −0.094) |
| neif's sketch + kPre cut in the emulator | costs 0.018 b/B at kPre 128; 256 helps by 0.005 (3 flips) / 0.019 (6 flips) |
| s_max distribution | LDA cosines are higher (median 0.956 vs 0.935), which motivated n9b |
| temperature per match class | −0.013 b/B |
| LDA per text region | worse (3.236 vs 3.143) |
| weights entropy | int4 rows: 9,227,344 values, order-0 adaptive 3.184 bits/weight; per column 3.296, per row 3.289, left neighbour 3.192, previous layer 3.192 |
