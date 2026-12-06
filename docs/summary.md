# Summary (updated 2026-12-06 08:00 UTC, final)

**Goal:** beat cmix-neif-2.0 (S = 93,388,956 B) by ≥ 1% → **S < 92,455,066**, so we need about **−934 KB**. Rules: 1 core, ≤ 10 GB RAM, time limit, no GPU, identical decode.

**Verdict so far:** we built and validated the test machinery. The two cache changes that gain are real but small: about −40 B per MB together, roughly −40 KB on the full file. That is about 4% of what we need. Tuning neif's cache settings cannot reach the goal. The big levers are elsewhere: transformer quality, weight size, and buying time.

## Confirmed gains (measured on real compression)

| Change | Result | Per MB | Note |
|---|---|---|---|
| **noreset** (BITLSTM keeps its state) | −932 B at 29 MB (long run); −51 / −46 / −65 B per 4 MB at 20 / 30 / 40 MB | ≈ −15 B/MB, plus ~−750 B early | ex-girlfriend 2.0 did this first (credit it if used) |
| **more probe flips** in the cache lookup (3 → 6) | −56 B over 2 MB at 20 MB (server); −45 B in the first cache MB; −95 B over 14→18 MB (local) | ≈ −25 B/MB | ex-girlfriend 2.0 uses 15 flips. Time cost not measured yet |
| noreset + 6 flips | the gains add up (−842 = −794 + −48 at 14 MB) | | |
| **ACT16** (HutterPrize2 port) | −365 B at 18 MB from 0 (−74, +2, −97, −93, −103 per MB once the transformer is on) | **≈ −90 B/MB** | best CPU change |
| 15 flips | −99 B over 14→18 MB vs 6 flips −95 | | flips saturate at about 6 |

## Tested and dead

| Idea | Result |
|---|---|
| Cache threshold and temperature tuning (semq, sems, semt) | ±4 to +243 B per 4 MB at 20/30/40 MB: noise or worse |
| **N9: learned LDA key for the semantic cache** (our novel idea) | Offline −0.08 to −0.14 bits/byte, but in real compression **+122 B at 20 MB**. n9b (thresholds remapped) +64 B at 17 MB. Dead |
| 30 entries per hash bucket | m30 (+1 GB RAM) −15 B at 18 MB, too small for the RAM; m30s (same RAM) +125 B |
| Re-rank 256 candidates instead of 128 (kPre) | +1 B at 18 MB |
| Separate key per text region (B2), temperature per match class (A1), index tweaks (balance, rotation, SOAR) | Offline ≤ 0.02 bits/byte, or worse |
| Lossless re-coding of the transformer weights (C2) | Our simple context models gain 0 (≈ 3.18 bits per weight). neif-3.1's better codec does gain −17.5 KB on the container (−35 KB in S, since it counts twice), verified lossless by us |
| N4 template families | After excluding redirects and census: families ≤ 1 MB each, too small |
| speed1 build | Same output, −0.1% time (noise) |

**Lesson:** offline cache metrics (readout bits/byte) do not predict real compression. Only server or local runs decide.

## Running now
- **Local f15:** fork at 14 MB with **15 flips**, compared with 6 flips (−95 B) over 14→18 MB. Result about 04:00 UTC.
- **Server:** none. The Hetzner box was cancelled 2026-12-05 20:25 UTC (bug, fixed).

## What's left (ranked by potential)
1. **Transformer quality.** About 1% CE ≈ 700 KB, the only lever big enough on its own:
   - T1: finish beehive's undertrained run. GPU ≈ $460, needs approval.
   - T2: partial windows (GPU, smaller).
   - P4: ParetoQ 2–3-bit weights. GPU pilot ≤ $50, needs approval.
2. **Weights size:**
   - P1: rate-aware lossy re-rounding of the weights (offline, needs a quality check).
   - neif-3.1 container codec: **verified lossless**, −34.9 KB in S (the weights count twice). Their other parts (+1.8 KB code, −10.7 KB payload = rounding noise) don't transfer. Net ≈ −33 KB, stackable (GPL). Their full S (93,345,107) is still unverified: no full decode, and about 0.13 h over neif's time on the same CPU family.
3. **NEIF_ACT16** (16-bit activations, from HutterPrize2): −0.074% on 3 MB, about −66 KB estimated, +2–8% time. **Ported** (exp/act16). Integer-exact, so Intel/AMD-safe, but PEXT is slow on Zen1/2. Local test 0→14.5 MB queued.
4. **Buy time, then spend it on retrieval** (T3, D1 selective precision): only works if time is the binding limit.
5. **Flips sweep 6 → 15 and its time cost** (running), plus the long run with noreset + flips.
6. Smaller ideas: P6 cache sharpness that grows with fill, A2 neighbour-vote mixer inputs, E1 predicting full-file gains from short windows.

## Spend and infrastructure
- Cloud: **≈ $5.6 of $20** (RunPod pilot $0.27, Hetzner 19.3 h ≈ $5.3).
- Fork lab: forks a running compressor and A/B tests settings; bit-identical between Hetzner and local.
- This dashboard, and LEDGER.md (the full log).

## Our mistakes (logged; each one fixed)
- Synced sparse files → 233 GB of disk. Fixed: rsync excludes them.
- Long runs used the wrong binary, where flips are capped at 3.
- The flips wave ended its main process at 22 MB, before its 24 MB windows.
- The server was cancelled early: the batch script didn't wait for the wave and long-run processes.
- Server RAM nearly ran out at the 40 MB checkpoint.
