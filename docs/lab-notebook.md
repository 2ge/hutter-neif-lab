# LEDGER — every experiment, idea check and decision (read this FIRST, append, never delete)

Purpose: stop going in circles. Each entry: date, what, why, how (paths/commands), result with numbers, verdict, next.
Verdicts: ✅ worked · ❌ failed/no gain · ⏳ running · 🅿 parked · ⚠ lesson (tooling/process).
Raw run rows also go in RESULTS.md; ideas and reasoning in ideas.md; plan in TODO.md.

## Standing facts (update when they change)
- Target: S < 92,454,000 (1% under pending cmix-neif-2.0 = 93,388,956). Payout ≈ 500k€ × (L−S)/L → 1% ≈ €5k.
- Rules we must meet: 1 core, ≤10 GB RAM, ≤70000/T h (neif: T=1284 → 54.52 h; it uses 49.18 h, so ~5 h headroom), S = comp9 + archive (code/weights count twice), Intel↔AMD identical decode, AVX2 only (no AVX-512).
- Host budget (user, 2026-12-04): **26 GB RAM total** for hutter. Each screen run is docker-capped at 11 GB, plus ≤4–5 GB for a build or analysis. Host: 64 GB, 10 cores, no GPU. aidev2 is unusable (no AVX2).
- Money (user, 2026-12-04): CPU-first. GPU only staged: a pilot (~$20–40), then a full run (≤~$200), each **gated on a measured gain and approved by the user**.
- neif code: C++17 (~57.5k lines, ~1.25k lines of AVX2 intrinsics), C packer, Python/PyTorch training. Build: PGO+LTO, symbol ordering, own CM packer. Language change / asm = no real gain (memory-bound; intrinsics already there).

## 2026-12-03 / 04 (before the VM restart)
- ✅ Built cmix-neif-2.0 with clang 18.1.3 in Docker (`neif-build:24.04`); comp9 byte-identical (sha 976bf2d3…7f82).
- ✅ Screen harness `exp/screen` (NEIF_SCREEN_BYTES=N codes the first N bytes of the 501,062,281 B coder stream). 2 MB round trip OK: payload 723,855 B.
- ⚠ The screen limit leaked into nested `-D` sub-runs. Fixed (gated to the main stream).
- ❌ base100_r1 was killed at 21% by the VM restart (32→64 GB). Old pace: 2.3–2.8 %/h (~40 h per 100 MB), IPC 0.89, AnonHugePages 0.
- Idea novelty checks: kNN cache over states, fast weights, MDL weights and derived dictionary were already done by pending entries. N6 is partly done too (see 2026-12-04).

## 2026-12-04 (after the restart)
- ✅ **Huge pages now work** (2.2 of 4.4 GB anon are THP) → pace ~15 %/h on the first 5% (1→5% in 16 min). If it holds: ~7 h per 100 MB instead of 40 h. Not yet confirmed in the text region.
- ⏳ `runs/n9dump100`: baseline payload + SEMCACHE key dump (build exp/n9dump; the dump is write-only, so payload = baseline). CPU 9, cap 11 GB. Real mem ~9.7 GB (anon 6.95 + shmem 2.75), file cache 4 GB.
  - `semdump.bin` was NOT created by 7%. The env var reaches the process (checked /proc/*/environ). Likely cause: the transformer/SEMCACHE is gated off in the metadata/census region at the start of the stream. Check at ≥10%; if still missing, the dump is broken.
- ⏳ `runs/a100`: experiment a = BITLSTM no-reset (adopted from ex-girlfriend, claimed −1.2 KB/50 MB). CPU 8, cap 11 GB.
- ❌→fixed: the symbols build `exp/symmap` was killed at the 4 GB cap in the `cmix_aux -c` helper step (needs ~4.3 GB). The map was already written: `exp/symmap/src/.build/cmix.unpacked.map`. Executable bytes are identical to the running comp9 (checked) → address→function mapping valid. Tool: `exp/symmap/map_ips.py <map> <ips>`.
- ✅ Profile #1 (60 s, n9dump100 at ~6%, **census/metadata region**, transformer ~0.14%): ContextMap3::mix 16.9%, Predictor::Predict 11.0%, Mixer1::p1 7.0%, FXCM::Perceive 6.5%, Predictor::Perceive 5.7%, kernel 4.8%, PPMd PrepareByte 4.7%, DirectStateMap::set 4.3%, ContextMap3::set 4.2%, modelPrediction 3.8%, ContextMap4::mix 3.6%, FXCM::PredictHalf 3.0%, bit_head::Adjust 2.6%, EKMC6 get 3.7%. **Not representative of the text: redo it in the text region.**
- ✅ Instruction-level ContextMap3::mix: the stall is a dependent chain: `*cp[i]` bucket miss (708 samples) → `ts[s]` (625) → `st1[p1]` (472); `upd()` ts load (632). Contexts are processed serially, so misses barely overlap.
- ⏳ **speed1** (`exp/speed1`): a prefetch pass over all cp[i]/runp[i] at the top of ContextMap3::mix and ContextMap4::mix. Prefetch only → must be bit-identical. Built with a 5 GB cap. Test plan: 30 MB A/B vs screen baseline after the 100 MB runs end; archive must match byte for byte, compare wall/instr/cycles. Risk: the PGO profile no longer matches the edited functions.
- 🅿 Speed candidates not yet tried: (a) prefetch the "pending bit history" writes at bpos 0 (`(c>>6)`, `(c>>3)` buckets; reordering can change bits on rare collisions → needs a size check); (b) Mixer1::p1, Predictor::Predict, DirectStateMap::set per-instruction analysis; (c) redo the profile in the text region.
- ⏳ **N4 measure** (`exp/n4/families.py`, line shape with digits→#, a shape in ≥50 articles = template line): 243,425 pages, 5.71 M shapes, 3,744 template shapes; 158.2 MB of bytes in template lines; 133,041 template-dominated articles (≥30%) = 175.7 MB. Top families so far: 13,044 art 5.31 MB (redirect-like stubs: AaA, AsWeMayThink…), 6,827 art 2.95 MB, 912 art 2.84 MB (US places: Lake View AR, Etna CA = rambot/census). Needs to exclude census and redirects to see what's left. Output: exp/n4/out.txt.
- ✅ GPU price check (RunPod read, 08:3x UTC): no 8-GPU community stock at all. RTX 5090 $0.69 comm / $1.39 secure, 8× and 1× secure: NONE. H100 SXM $2.69/$4.39, 8× secure LOW in EU-FR-1, US-NE-1. neif dev used ~2,000 GPU-h (RTX 5090). Chain stages (s): b1 26,669 (4 cards), b2 21,822, b3 62,190, qat 43,832 (8 cards) → ~315 card-h per full chain. One N1 fine-tune ≈ 150 5090-h ≈ $100 community.
- ✅ Correction: neif-2.0 already does bits-back on the **permutation** of interchangeable neurons (README §4.3). N6 now = the continuous symmetries only; N5 + N6 are worth ≤30–100 KB.
- ⚠ Tooling lessons: `pkill -f name` matched my own shell (exit 144) → kill by exact pid. A `^[0-9]{2}` regex matched "967MiB" as GiB. pgrep on "comp9" catches its own grep. Use `docker top <c>` for container pids.
- ✅ **Coder-stream layout** (from neif doc/stream_layout.svg, 0.635 MB/px): metadata block 0–3.1 MB; census metadata block 3.1–11.8 MB; dictionary/contributor/census pseudo articles ~13–15 MB; redirect block ~16–19 MB; **articles from ~19 MB** (275 MB of articles, then calendar, census pages 21.7 MB, image pages, Wikipedia namespace, disambiguation). **Transformer + SEMCACHE run only from ~13 MB.** So a screen under ~15 MB measures metadata only; text effects need ≥30 MB.
- ✅ Fixed cost per screen run ≈ 6–7 min (article order + hints ~45 s, dictionary ~2 min, preprocessing ~4 min) before coding starts.
- 🅿 Test ladder (decided 2026-12-04, on the user's question about small tests):
  - T0 bit-identical speed changes: 2 MB round trip plus an identical-archive check; timing on 30 MB.
  - T1 smoke 5 MB (only for metadata-region ideas or crash checks).
  - T2 screen 30 MB (~11 MB of articles): first verdict for text ideas.
  - T3 100 MB confirm.
  - T4 full run only for release candidates.
  - Two runs in parallel within the 26 GB.
  - Todo: cache the preprocessing output so it isn't redone each run (−6 min per run).
- ⚠ User question (2026-12-04): "a smaller Wikipedia-like test set?" → No: neif is hard-wired to enwik9 (zone switches by stream position, e.g. `x.blpos<451531986`, transformer on at ~13 MB; weights/dictionary/census/metadata trained on or shaped by enwik9). The prefix of the real coder stream is the right small set.
- ⏳ **Curve logging** (`exp/patches/curve.patch`, runner.cpp): `NEIF_CURVE=<file>` writes "stream_bytes archive_bytes seconds" every 1 MB of the main stream (ftell(os), exact to a few bytes). Lets us stop runs at any time and compare variants at **equal stream positions**, and kill losers early (early stopping instead of separate T2/T3 runs). Applied to exp/screen/src and exp/speed1/src; rebuild queued with `bin/buildq.sh` (log exp/buildq.out).
- ⏳ Speed logger for runs without the curve: `exp/bin/speedlog.sh <container> <out>` writes "unix_time input_pos" every 60 s from /proc fdinfo (input granularity 256 KB; the output fd moves in 1 MB jumps, too coarse for size). Running for n9dump100 → runs/n9dump100.speed and a100 → runs/a100.speed.
- 🅿 Plan: once a slot is free, run a baseline with the curve to 100 MB once = the permanent reference curve (n9dump100/a100 have no curve; their final 100 MB numbers stay comparable to each other).
- ✅ speed1 build (without curve) OK under a 5 GB cap: comp9 4,042,704 B. **PGO hash-mismatch warnings are identical to the baseline's (54, the same set)** → the prefetch edit did not cost PGO coverage. (The baseline itself has 54 stale-profile warnings, e.g. Predictor::SemInit, Dictionary; a possible small speed item: refresh the PGO profile.)
- ⏳ semdump.bin is still absent at 10% (=10 MB < 13 MB, where SEMCACHE starts): consistent with the gating hypothesis; recheck at 16%. Pace in the census block ≈ 8 MB/h (slower than 15 MB/h at the start).
- ✅ **SEMCACHE dump works**: semdump.bin appeared at 13% (13 MB) of n9dump100, exactly where SEMCACHE turns on. The gating hypothesis is confirmed. 3.35 MB at first sight (199 B per record); watch disk use.
- ⏳ Idea list extended (ideas.md §6): N10 multi-byte transformer, N11a–e speed, N12 mixer, N14 transformer re-sizing (neif admits it never swept this), N21 SSE contexts, N23 structure-aware mixer contexts, N24 in-article templates, N25 numbers in prose, N26 spend freed time. Novelty check running (agent over ltcb/github); verdicts go here when it is done.
- ✅ **Graveyard collected** → `refs/graveyard.md` (47 failed/neutral/traded experiments from competitors with path:line, plus 10 open opportunities the authors named). **Grep it before testing any idea.** Effect on our list:
  - ⬇ N12 better mixer: a mixer's regret is bounded at ~1 byte (makimono); 23 layer-0 mixers each ≤0.008% (Neel49). Only a narrow chance remains.
  - ⬇ N5/N6 weight-coding tricks: "every attack on encoding a fixed weight set failed, within ~1% of order-0" (makimono); order-1/neighbour contexts didn't help. N5/N6 → ≤ tens of KB, last in line.
  - ⬇ N25 numbers in prose: year/ISBN/DOI flags hurt (fractal_zip, weak stack; weak evidence).
  - ⬆ N14 transformer re-sizing: the authors explicitly never tried it. Neel49's data point: 8 layers +4.4% loss for −1.3 MB weights per copy (−2.6 MB of S) → the exchange rate per model size is worth measuring.
  - ⬆ New from the authors' list: **SEMCACHE as a transformer input** (neif-2.0 README:1193); an article order with linking pages before targets (= N8, needs a retrain); lower-case link context (neif-1.0 README:1291).
  - ⚠ Window >2048: 2560 ≈ −12 KB more than 2048 for +5.5% time → N26 is real but small.
  - ⚠ Prefetch in the transformer kernels: neutral or slower (beehive, Neel49). Our speed1 targets the CM tables (other code), but keep expectations low until measured.
  - 💡 **A pruned 1.3 GB PPMd beat a 14 GB one by −0.30% (Neel49).** neif uses a 14 GB sparse page PPMd → check whether a smaller PPMd frees RAM/time with no loss (new idea N27).
- ✅ **Novelty check done** (details at the end of refs/graveyard.md). Dropped: N21 (done), N25 (done), N12 (partly done + low value). Narrowed: N11e → only transformer/PPMd confidence skipping is open. Still open: **N10** (no CM entry runs a transformer coarser than 1 byte/step: new), **N14** (never done for neif-2.0), N23 (region labels), N24 (cite/infobox field models), N27, N28, plus earlier N1, N3, N4, N8, N9.
- ✅ **CPU check (09:45 UTC):** KVM guest with no cpufreq interface. Busy loop on a free core: 3.51 GHz (IPC 2.97); AVX2-FMA loop: 3.37 GHz (IPC 1.46) → **no thermal/power throttling, and no AVX2 clock penalty**. Steal 0–1% (vmstat). Cores 8/9 carry only our coders (meilisearch 0.2%). The coder is 98.7% user / 0.2% sys.
  - ❓ Unexplained: the coder shows only 2.47 GHz of user cycles per task-clock (IPC 0.96). Candidates: hypervisor time not shown as steal (VM exits / EPT), or a host SMT sibling. It doesn't matter for A/B comparisons (same conditions), but it does for absolute time-limit estimates → measure on a judge-like machine before any submission.
  - ⚠ The 2 parallel runs share the 16 MB L3 and the memory bandwidth → each is slower than it would be alone. For speed A/B, run both variants concurrently (symmetric) or alone, never mixed.
- ❌ **Correction of the pace estimate:** "~7 h per 100 MB" was wrong. It came from the metadata region. Since SEMCACHE/transformer turned on (13 MB), n9dump100 runs at **~2.4 MB/h** (13.1 → 14.7 MB in 40 min) → a 100 MB screen ≈ 35–40 h. Re-plan the test ladder: T2 = 30 MB ≈ 8–10 h. Recheck the pace in the articles region (>19 MB).
- ⚠ Disk: a 145 MB/s write burst came from other projects (<other-project> hub, journald), not from us; comp9 writes ~0.1 MB/s. semdump.bin = 199 MB at 14.7 MB of stream.
- 🅿 **Cutting the 40 h waits (user asked again, 2026-12-04; we had discussed it before, so keep this entry as the answer):**
  1. **Parallel cloud CPU** (RunPod read 2026-12-04): cpu3m Memory-Optimized $0.055/vCPU/h, 8 GB per vCPU, stock HIGH in 15 DCs. cpu5m $0.065, EU-RO-1/EUR-IS-1. One run needs ~11 GB → 2 vCPU = 16 GB = **$0.11/h per run** → a 30 MB test (~10 h) ≈ $1.1, a 100 MB confirm (~40 h) ≈ $4.4; **10 tests in parallel ≈ $1.1/h**. Unknown: the CPU model and speed (vCPUs may be SMT threads); AVX2 is needed. Pilot first. **Needs user approval (money).**
  2. **Curves + early stopping** (built): judge most ideas at 20–30 MB, cut losers early.
  3. **Snapshot at the start of the articles** (todo): one binary with all variant knobs read from env at a fixed stream position; run to ~19 MB once, then fork/CRIU and resume per variant → saves ~3–4 h per test. Only works for runtime knobs, not separate builds.
  4. **Speed tricks** (speed1 …) make every test faster.
- ✅ **Novelty check 2** (refs/graveyard.md end): N4 (non-census families) open; N9 open (no learned projection anywhere); **N27 ❌ refuted** (Neel49's own full run: a smaller PPMd costs +0.94% ≈ 877 KB; earlier note was wrong); **speed1 = not novel** (makimono, Neel49 have the same cp[i] prefetch pass, unmeasured; credit if adopted); extra speed leads: DirectStateMap/StationaryMap have no prefetch; makimono's mixer row prefetch measured −2.16% cycles; N11e for the transformer/PPMd is open.
- 💸 **Cloud pilot STARTED 2026-12-04 09:59 UTC**: RunPod pod `0s30zuz5au1g5w` "hutter-pilot", cpu3m 4 vCPU / 32 GB, 40 GB disk, EU-RO-1, image runpod/base:2.1.1-ubuntu2404 (official CPU template), **$0.22/h**. The first create (no DC pinned) got 400 "no instances" despite HIGH stock; it worked with dataCenterIds [EU-RO-1, EUR-IS-1, EU-CZ-1]. **Guard: auto `runpodctl remove pod` after 4 h** (log cloud/guard.log). Goal: CPU model/speed, 2 MB smoke payload identical (723,855 B), base vs speed1 timing side by side.
- 💸 **Budget rule (user, 10:00 UTC): $10 total cloud spend allowed; above that, ask first.** Running total: pilot pod $0.22/h from 09:59 UTC (guard: delete at ~14:00 UTC).
- 💸❌ **RunPod pilot ended 10:12 UTC** (pod 0s30zuz5au1g5w deleted, list-pods empty, guard gone). Cost ≈ 13 min × $0.22/h ≈ **$0.05**. **Running total: ≈ $0.05 of $10.**
  - The CPU was AMD EPYC 9654 (Zen 4, 3.7 GHz max); 4 vCPU = 2 cores + SMT (cpus 61/157, 92/188); enwik9 fetched by https (sha256 159b8535… matches).
  - **Blocker:** comp9 is SIGKILLed right after its self-extractor `mmap(0x10000000, …, PROT_READ|PROT_WRITE|PROT_EXEC, MAP_FIXED…)`: RunPod's container seccomp kills W+X mappings. The unpacked image alone fails with E164 ("self-extraction: cannot open …"), since it needs its packed blocks. → **RunPod is unusable for neif unless we build an unpacked/no-RWX screen variant.**
  - ⚠ Lessons: mattmahoney.net http redirects (use https + curl -L); RunPod CPU ids are not 0..n-1 (read Cpus_allowed_list); **`pkill -f` killed my own shell AGAIN (exit 144). Rule: never pkill -f; find the exact pid with `ps -eo pid,args | grep '[x]yz'` and kill that pid.**
- 🅿 **Hetzner auction (via <other-project>'s Robot creds, same account):** bills hourly, no setup fee (<other-project>/BENCHMARKS.md:93, rented 2026-11-01, cancelled the next day). 2026-12-04 snapshot, per run (1 core + 11 GB):
  - i7-8700 6C/128 GB, €0.2035/h → 6 runs ≈ **€0.034/run-h**
  - E5-1650v3 6C/128 GB, €0.197/h → ≈ €0.033/run-h
  - i7-6700 4C/64 GB, €0.136/h → ≈ €0.034/run-h
  - RunPod cpu3m ≈ $0.11/run-h → **Hetzner ≈ 3× cheaper**, with full root (no seccomp). Caveat: 6 runs on one desktop CPU share L3 and memory bandwidth.
- 📌 **User decision 2026-12-04 ~10:20 UTC:** Hetzner rental approved **only when the tests are ready, mature and record all debug data**. Until then: design the batch so that **one rental covers as many tests as possible**. (Budget rule unchanged: ≤$10 total without asking.)
- ❌ **a100 stopped by me** (2026-12-04 ~10:25 UTC) to free RAM for the fork lab's local validation. It had no curve, and its value was small (claimed −1.2 KB/50 MB). It returns as a knob in the lab. Its partial log remains in runs/a100.
- ⏳ **Fork lab (design)**, replacing the cold windows: the baseline process codes the stream; at checkpoints (plan file `NEIF_LAB`) it forks children; each child isolates its fds (read-only → reopen + lseek; written → private copy, sparse-aware) and its MAP_SHARED memfd (the PPMd heap, 2 VMAs incl. a mirror → new memfd copy + MAP_FIXED remap), sets knobs, codes a window W and writes result + curve + debug (utime, faults, VmHWM) → `_exit`. A "base" child must reproduce the parent's bytes exactly (built-in validity check). Process facts: 1 thread; shared maps only /memfd:ppmd_page; fds: 5 memfd:cmix, 6 .dict.ta, 7 archive9.cmix.temp (ro), 8 archive9 (wo), 9 ppm.page, 10 memfd ppmd, 12 /tmp deleted (rw).
- ✅ **Fork lab built** (`exp/lab/src`, comp9 4,046,175 B, sha d19b445e…): `lab.h` (fork at checkpoints, isolate fds + MAP_SHARED memfd, results/curve/log/lab.log per child), `lab_knobs.h` (knob table, all 0 in the parent), hook in ScreenCurve() + Drain() after the loop. Runner: `exp/bin/lab.sh`. Batch plan: `exp/lab/BATCH.md`.
- ⏳ **lab_v1 validation** (local, cpus 4-6, cap 15 GB): 5 MB screen; at 2 MB fork `base` + `base2` (no knobs), window 2 MB. Pass = both children's tell1 == parent's curve at 4 MB, and the parent's own payload == the plain screen build at 5 MB.
- ⏳ **Pending-entry delta table** (user asked 2026-12-04: do we know what each pending entry changed?): background agent writes `refs/pending_deltas.md` (per entry: each change, gain in bytes, measured/claimed, path:line; zmix 1.0 source search, since it is NOT on disk; fresh check of the prize page for submissions after 30 Oct; "patterns" section). Then: derive similar-but-different ideas → ideas.md.
- ✅ noreset knob wired in lab/src bit_head.cpp (lab::K[kNoReset]; parent path unchanged when 0). Not rebuilt yet (waiting on lab_v1 validation). Note: neif's mixer LR etc. are build-time constants (fx_mixer_lr.h, kA per mille) that they already tuned → low value as knobs.
- ✅ **refs/pending_deltas.md written** (agent, every number path:line + measured/claimed tag). Key facts:
  - **Target corrected: S < 0.99 × 93,388,956 = 92,455,066** (our 92,454,000 was a rounded margin; keep the margin).
  - 3 Dec 2026, Mahoney (Hutter-Prize group): **cmix-neif 2.0 passed tests, open for public comment** at 93,388,956. neif-1.0 and zmix are also eligible, tests pending. **zmix decompress was 88.6 h on his i7 (over the limit?)**; Bowery is retesting on Ryzen. ideas.md wrongly said neif-1.0 was withdrawn; the LTCB says 1.0 and 2.0 are both valid, only the "pre" versions were withdrawn. Fixed below.
  - The biggest levers are all **transformer training** (more epochs in lexth11c −1.08 MB; beehive's recipe −1.21 MB; ~98% of CE gain reaches S). **Beehive stopped phase-1 training at epoch 930/2000 with eval still falling (1.2688 → 1.2443 bits/token by ep 1300) ≈ 1.7 MB of unused transformer loss** → the strongest single lead, but it costs GPU (gate: user approval, budget).
  - Transforms are the only items that save bytes AND hours (census −273 KB, −4.4 h).
  - Open directions named by the authors: re-size the transformer (N14), SEMCACHE → transformer input (N28), a 2048 window on the deepest layer only, delete the CM slots left over from zmix (speed), lower-case/long-title link context (neif-1.0).
- ❌→🔧 **lab_v1 validation FAILED (13:00 UTC), 2 bugs found and fixed:**
  1. **Children ran ~2 h at 100% user CPU without advancing** (input fd stuck at 2,097,152; no page faults; perf: ContextMap3::mix / cm_compact; mapped by byte-signature matching against symmap's cmix.unpacked). Cause: neif's PPMd pager sizes its frame pool from **/proc/self/statm** (models/ppmd_page.cpp:116, dyn_pruefe ~line 225). The child's fd pointed at `/proc/<parent>/statm` (opened by path at isolation), so the child steered on the parent's RSS. Fix: lab.h reopens `/proc/<other pid>/X` as `/proc/self/X`. (Whether this alone explains the endless loop gets verified by lab_v2.)
  2. **The archive size in the curve only moves per 1 MiB**: the Encoder buffers 1 MiB (coder/encoder.h out_[1 MiB]); ftell(os) stays at 5 B until 4 MB of stream. → **curve and lab now use Encoder::OutputSize()** (exact; total_out_ + out_n_). ⚠ The earlier `screen`/`speed1` builds' curves have 1 MiB granularity: fine for 100 MB totals, useless for windows.
  - Also learned: **PPMd memory is a 14 GB page file `ppm.page` + a RAM frame pool (memfd ppmd_page, 1 GiB at 2 MB)**, and the pool size depends on RSS. Bits must not depend on the pool (it's a cache), only speed. At deep checkpoints ppm.page holds GBs → each child copies it (disk + time). Check at 20 MB+.
  - Parent run itself: 5 MB coded in 1411 s; metadata region 1 MB per ~4–5 min.
- ⏳ **lab_v2** (build f8b6fc64, 4,046,094 B; statm + OutputSize fixes, noreset knob compiled in): 5 MB screen, fork at 2 MB: `base` (-) and `noreset`. Pass = base's tell1 == the parent's curve at 4 MB exactly, and both children end within ~2× the parent's pace. (noreset may be a no-op at 2 MB if BITLSTM is not active there.)
- 📌 User went to sleep (2026-12-04 ~13:30 UTC). Night plan: finish lab_v2, then a 20 MB checkpoint test (child RAM/disk cost), more knobs verified locally, rent Hetzner ONLY if every maturity check passes (≤$10, guard, results synced home every 30 min), otherwise wait for the user. Write similar-but-different ideas from refs/pending_deltas.md into ideas.md.
- ✅ ideas.md §7: T1–T6 similar-but-different ideas from the pending-entry table. T1 (finish beehive's under-training) is the biggest (≈1.7 MB CE left) but ≈670 GPU-h ≈ $460 and needs a bf16 checkpoint that is not on disk → user decision.
- ❌→🔧 **lab_v2 (13:40–16:30 UTC): children hung again**, even with the statm fix. Map (labsym = the same source rebuilt keeping .build; deterministic build): 74.6% `ppmd_page::xl_ruf0`, 25.1% `PPMD::ppmd_Model::ppmd_PrepareByte`, ~150 distinct IPs, no faults → PPMd walking a corrupt context chain. ppm.page had no data yet (0 extents in both), so the page file was not it. **Root cause: a race. The parent went on coding (writing the shared PPMd pool memfd, moving the shared fd offsets) while the child was still copying them.** Fix: a pipe; the parent blocks until the child writes "isolated" (logged with its wait time). Also added a bisect switch NEIF_LAB_NOISO (fork without isolation; the parent waits for the child to end).
  - ✅ The curve is now exact: 376,993 B at 1 MB, 723,849 at 2 MB, 957,462 at 3 MB, 1,150,076 at 4 MB, 1,259,273 at 5 MB (OutputSize). Plain smoke payload at 2 MB = 723,855 B (incl. the flush) → consistent.
  - Lesson: a fork that copies shared state must freeze the parent until the copy is done. I had designed "isolate in the child" without thinking about the parent running concurrently.
- ⏳ **lab_v3** (build 774bbf4d, 4,046,461 B; race fix): same plan as v2 (fork at 2 MB: base, noreset; 2 MB window). Pass = base tell1 == parent curve at 4 MB (1,150,076 in v2) and a sane child pace.
- ✅ Knobs added in lab/src (not built yet): semq / sems / semt = SEMCACHE lookup threshold (990), store threshold (950), temperature (20), all ×1000 (semantic_cache.h:52-82; predictor.cpp:935-936, 1179, 1254). 0 = default. Idea T3 (spend time on retrieval). Also: the child deletes its fd copies at the end (NEIF_LAB_KEEP keeps them).
- ❌→🔧 **lab_v3 (16:35–16:56 UTC): OOM-killed by the 15 GB cgroup cap right after the fork** (dmesg: memcg OOM, anon-rss 7.09 GB + shmem 1.05 GB per child). Isolation itself worked: the parent waited 2.36 s / 1.22 s, and the parent curve was identical to v2 (376,993 / 723,849 → deterministic). **Fact: a child costs about a full process (~8 GB at 2 MB, more later)**, because it writes into almost all the model-table pages (copy-on-write). v2 survived only because its children were stuck.
  - Hetzner sizing: parent + J children ≈ (1+J) × ~10 GB → 128 GB fits J=5 (6 cores).
  - Local validation within 26 GB (n9dump100 holds 11): **NEIF_LAB_HANDOFF** = the parent _exits after the fork, so one child inherits the memory; compare the child with the reference curve (v2/v3: 957,462 @3 MB, 1,150,076 @4 MB). lab.sh: extra env via LAB_ENV, and the container waits while any comp9 is alive.
- 🔧 lab_v4 (17:27): the handoff child was killed when the container ended: neif runs under the comm name "5" (execveat of memfd fd 5), so `pgrep -x comp9` found nothing. lab.sh now waits with `pgrep -x 5`. Rerun.
- ✅✅ **lab_v4 PASSED (18:07 UTC): a forked child is bit-exact.** Handoff at 2 MB, base child, window 2 MB: child curve 3 MB = 957,462 and 4 MB = 1,150,076 = exactly the reference (v2/v3 parent). bytes=426,227 in the window; 634 s (parent pace 653 s for the same 2 MB) → no slowdown; isolation 1.53 s; VmHWM 7.30 GB; minflt 1.16 M.
- ✅ **n9dump100 stopped by me at 35.5% (18:10 UTC)** to free 11 GB for deep-checkpoint lab validation. semdump.bin kept: 2,741,747,712 B = 13,777,647 records (199 B each), stream 13 → 35.5 MB; enough for the offline N9 study (learned projection vs SEMCACHE's random ±1). No 100 MB baseline total from it; the reference curve to 100 MB will come from the Hetzner parent (exact OutputSize curve). Speed loggers stopped too.
- ⏳ **Deep validation started 18:12 UTC** (build 4b1032e3): `ref22` = lab binary without jobs, 22 MB, exact curve, cpu 4, cap 12 GB; `lab_v5` = handoff at 20 MB, `base` child, window 2 MB, cpus 5-6, cap 14 GB. Pass = lab_v5 child curve at 21/22 MB == ref22 curve. Also measures at depth: isolation time, ppm.page data copied, child VmHWM. ETA ≈ 23:30 UTC (prefix ≈ 1 h to 13 MB + 7 MB at ~2.4 MB/h).
- ✅ **cloud/hz.js** (Robot client; creds from <other-project>/.env, never printed; every call logged to cloud/hz.log): keys, products, order (default test=true; --real orders) with addon[]=primary_ipv4 (no reason needed for market orders), status, cancel (now), cancelstatus, server. Robot API facts (doc read by an agent): market order 20/day limit; delivered dist = "Rescue system"; IPv4 needs the primary_ipv4 addon (€1.70/month); cancel = POST /server/{n}/cancellation cancellation_date=now; the doc says nothing about how hourly billing ends at cancel.
- Robot read-only (18:30 UTC): our key ikigai-box (MD5 83:b4:5f:…:92:26) is NOT in Robot (only <other-project>'s "proc" key) → POST /key at order time. Cheapest fitting offers: **E5-1650v3 6C/256 GB + SSD €0.1346/h (id <server>, NBG1)**; Ryzen 5 3600 6C/64 GB €0.141/h (faster per core, but 64 GB ≈ parent + 4 children); i7-6700 4C/64 GB €0.136/h.
- ✅ **Hetzner tooling ready (no spend):** `cloud/hz_batch.sh <product> <comp9> <plan> <N> <J> <max_h>` = key upload → real order with IPv4 → wait "ready" → **money guard cancels at max_h regardless** → SSH → `remote/setup.sh` (format the SSD, enwik9 via https + full sha256 159b8535…44bc, sysinfo) → `remote/run.sh` (parent + forks; curve, lab/, vmstat, monitor every 5 min) → rsync home every 30 min → cancel when DONE is synced. **Dry-run order OK** (test=true, tx <tx>, status "cancelled" = test only, nothing bought; used <other-project>'s existing key "proc" for the test only). Product <server> = E5-1650v3, 256 GB, 2×4 TB HDD + 960 GB DC SSD, NBG1.
  - Lab rule found while writing it: a child's window must end ≤ the parent's NEIF_SCREEN_BYTES (the child inherits the loop bound).
- 📝 **Draft first Hetzner batch `exp/lab/plan_hz1.txt`** (only if lab_v5 passes): E5-1650v3 6C/12T 256 GB, €0.1346/h. Parent 0 → 60 MB = baseline with exact curve (the knob reference: window bytes vs parent curve[at+4 MB] − curve[at]). Checkpoints 20/30/40/50 MB × {noreset, semq=995, semq=999, sems=970, semt=15, semt=30}, 4 MB windows (caches pay more as they fill: ex-gf), plus one `base` at 20 MB (depth validation on the remote machine). **J=7** so the parent never blocks on free slots (8 processes on 12 threads; timing of children not measured, only bytes); RAM ≈ 8 × 12 GB ≈ 96 GB. ETA ≈ 22–25 h → ≈ €3.5; **guard max 30 h (≈ €4.1)**. Running total would be ≈ $4.5 of $10.
  - Honest expectation: these knobs are tuning of what neif already tuned → likely KB-level. The batch's main value: (1) the 60 MB reference curve, (2) proof the lab works at depth remotely, (3) the first knob deltas with exact bytes.
- ✅ Knob **semflip** added in lab/src (not built; the build waits for the RAM budget after ref22/lab_v5): v = flips + 1 (0 = default kFlip 3); unused probes re-read the own bucket `h` (dedup skips the repeats) → fewer distinct buckets, same memory layout. K=0 → identical bix → parent path unchanged. Purpose: measure bytes lost vs time saved per probe (time is the currency: SEMCACHE ≈145 KB/h). (Caught my own slip: first wrote bucket 0 instead of h; fixed before any build.)
  - Extra cross-check planned: the Hetzner parent curve 0→22 MB must equal the local ref22 curve (Intel ↔ Intel, different build with the same coding path).

## 2026-12-04 23:45 UTC — lab_v5 deep validation: PASS
- ref22 (lab 4b1032e3, no jobs) curve: 20MB 3,367,409 / 21MB 3,512,502 / 22MB 3,628,528 (18,112 s).
- lab_v5 handoff at 20 MB, base child, 2 MB window: child curve 21MB 3,512,502, 22MB 3,628,528 = ref22 EXACT. bytes=261,119.
- Depth costs: isolation 5.45 s (ppm.page 14.68 GB sparse copy + ppmd memfd 2.35 GB), child VmHWM 8.07 GB, window 2 MB at 20 MB = 2781 s (~2.6 MB/h).
- => fork lab bit-exact at depth. Note each child holds a 2.35 GB memfd copy (RAM) on top of COW.

## 2026-12-05 ~00:10 UTC — Hetzner batch hz1 prep
- Product <server> (E5-1650v3 256GB €0.1346/h) gone. Chosen: <server> E5-1650V3 128GB DC SSD FSN1 €0.1971/h (x86-64-v3 build: AVX2/FMA ok on Haswell; host 4215R has AVX-512 but build uses -march=x86-64-v3).
- RAM sizing J=9: parent 8.1 GB + 9 x (8.07 VmHWM + 2.35 memfd copy) <= ~102 GB < 128 GB.
- Plan trimmed: 50 MB checkpoint dropped -> 23 jobs at 20/30/40 MB, parent N=46 MB, guard 24 h. Worst cost €0.1971*24 = €4.73 (+19% VAT if charged = €5.63 ~ $6.1). Budget total then ~$6.2 of $10.
- semflip verified: K=0 path identical (fl<=kFlip always); unused probes re-read own bucket, entry dedup (predictor.cpp ~1074) prevents double counting.
- hz_batch hardened: guard does final rsync before cancel; cancel retried 10x/5 min (guard + DONE path); sync loop exits when guard fired; setup.sh unzip fallback to python zipfile.
- Known residual risk: guard lives on this host; host reboot during batch => no auto-cancel (check `cloud/batch_*/server` after any reboot).

## 2026-12-05 00:25 UTC — lab build 44d71f77 (semflip) + remote run.sh smoke: PASS
- lab/src rebuilt: comp9 4,046,712 B sha 44d71f77f4e62e17 (prev 4b1032e3 backed up as exp/lab/comp9_4b1032e3.bak).
- Local docker smoke of cloud/remote/run.sh (N=2.6 MB, J=2, base + semflip_2 at 2 MB, 0.5 MB windows): parent curve 1MB 376,993 / 2MB 723,849 = reference; both children isolated (1.44/1.56 s), finished exit 0, results.txt ok, DONE written, monitor/vmstat ok. semflip_2 = base bytes (122,852) as expected (SEMCACHE inactive <13 MB).
- All maturity checks passed -> ordering Hetzner <server> per user's conditional OK. Args: plan_hz1 (23 jobs), N=46 MB, J=9, guard 24 h.

## 2026-12-05 00:40 UTC — Hetzner order live
- tx <tx> -> server <server>, <ip>, FSN1-DC8, ready 00:27:51 UTC; guard pid 1294782 (cancel at ~00:28 UTC 12-06).
- LESSON: market server delivered "ready" but rescue NOT active (GET /boot/<n>/rescue active=false), SSH refused. Fix: `hz.js rescue <sn> <fp>` (POST /boot/rescue os=linux + key, POST /reset type=hw). hz.js now redacts "password" in all responses/logs.
- TODO hz_batch: call rescue automatically after READY.

## 2026-12-05 00:58 UTC — Hetzner attempt 1 FAILED (no SSH), cancelled
- Server <server> never opened port 22: rescue activated + hw reset 00:33, re-activated + power reset 00:49; pinged, then port 22 refused / silent until script deadline. Script cancelled 00:57:52; Robot: cancelled=true, server now 404. Guard killed (pid 1294782 + sleep).
- Not a key problem (TCP refused, not auth). Likely boot/hardware issue of that box.
- Cost ~35 min x €0.1971 = ~€0.12 (≤ €0.20 if hour rounded). Total spend ≈ $0.05 + $0.22 = ~$0.27.
- hz_batch.sh patched: auto `hz.js rescue` after READY, 45 min SSH wait with one power reset at 20 min, cancel retries, guard killed on failure.
- 00:59 attempt 2: product <server> E5-1650V3 128GB DC SSD FSN1-DC1 €0.1987/h, same plan/N/J, guard 24 h (worst €4.77, +VAT €5.67).

## 2026-12-05 01:15 UTC — local jobs (rule: always keep local tests running)
- L1 N9 offline key study: `exp/n9dump/sim_keys.py` stats 13-25 MB, db 25-29 MB, queries 29-31 MB, nq 20000; cpu 7, cap 16 GB -> exp/n9dump/study_1.log. (Fixed: load kept int8, f32 only per subset; whole dump f32 = 9.9 GB OOM; stats window must be >=13 MB, dump starts there.)
- L2 N4 families excl. redirects + census pages (N4_EXCL=1): `exp/n4/families.py` cpu 6, cap 6 GB -> exp/n4/out_excl.txt.
- Queue next: speed1 A/B (prefetch), N9 variants, local lab handoff tests of ideas not in hz1.
- Hetzner attempt 2: server <server> <ip> ready 01:07:43, auto rescue+hw reset ok, guard pid 1319414.

## 2026-12-05 01:55 UTC — SSH root cause + local results
- ROOT CAUSE of "no SSH" on both Hetzner servers: THIS HOST blocks outbound tcp/22+2222 for uid <n> (iptables OUTPUT REJECT, deliberate). Not Hetzner. Server 1 cancelled needlessly. User added: `iptables -I OUTPUT 1 -p tcp -d <ip> --dport 22 -m owner --uid-owner 1001 -j ACCEPT` (remove after batch with -D). LESSON: before any cloud order, test outbound SSH (nc -zv <ip> 22) and ask user for an exception.
- 2nd mistake: Robot reset type "power" = power button -> shut the running server off. Use "hw". hz_batch fixed. hw reset sent 01:48.
- hz_batch.sh for server 2 killed at 01:42 (would have cancelled); guard 1319414 still armed. Continue with cloud/hz_continue.sh.
- L1 N9 study (db 25-29 MB, q 29-31 MB, 20k queries, kNN readout over K=32): base pm1 128 int8/int4 top1 0.4446 3.2353 bits/byte; pm1 128 float 0.4469 3.2318; raw 192 no proj 0.4543 3.2101 (−0.025 b/B vs base). Crashed on f64 variant (4.3 GB matrix) -> cast f32, restarted.

## 2026-12-05 01:56 UTC — Hetzner batch hz1 RUNNING (server <server>, <ip>)
- Server was "shut off" (my earlier type=power reset); type=hw does NOT power on a shut-off box -> type=power turned it on 01:53; rescue SSH ok 01:54:53.
- setup OK 01:55:38 (sda Intel SSDSC2KB240G7 ext4 /w, enwik9 sha ok), comp9 sha 44d71f77 identical both sides; run.sh started 01:55:39, comp9 running.
- Box: E5-1650 v3 3.5 GHz, avx2+fma, 125 GB, THP madvise.
- Sync: cloud/hz_continue.sh rsyncs /w/out -> cloud/batch_20261205T0059/out every 30 min; cancels after DONE. Guard pid 1319414 cancels at ~01:07 UTC 12-06.
- Expect first checkpoint 20 MB ~06:30-07:30 UTC. Check: parent curve 1..22 MB must equal ref22 / lab_v5 local curve.
- After batch: user removes iptables exception (-D same rule).

## 2026-12-05 02:05 UTC — budget $20; server filled with long A/Bs
- User: cap raised to $20; keep server longer but ALWAYS busy.
- Added on server (cloud/remote/run_long.sh, no rebuild): fork at 1 MB, one child, window to 46 MB, HANDOFF, oom_score_adj 1000:
  - noreset_long (knobs noreset), sems970_long (sems=970). Compare child curve vs main parent curve (/w/out/curve.txt) per MB -> cumulative effect over 45 MB.
- run.sh's final `pgrep -x 5` waits for these too -> DONE only when all finish.
- Guard replaced: pid 1357801 cancels 2026-12-06 17:07 UTC (40 h; worst €7.95, +VAT €9.46 ≈ $10.3; total ≈ $11).
- RAM watch: main batch peak ~102 GB (VmHWM-based, conservative) + 2 x 8 GB long = ~118 of 125 GB; long runs die first if short.
- NEXT wave (ready before checkpoints finish): plan_hz2 = combos of the best 20 MB knobs + finer sweep around winners; N9 raw-192 key (needs code).

## 2026-12-05 02:25 UTC — status
- hz1 remote: main curve 1..5 MB = local reference EXACT (376,993 / 723,849 / 957,462 / 1,150,076 / 1,259,273). Remote pace 2 MB in 284 s vs local ref22 467 s (E5 box ~1.6x faster than our docker/4215R).
- noreset_long early: 2 MB 723,832 (−17 B), 3 MB 957,438 (−24 B) vs main. Tiny so far (BITLSTM role small in metadata). sems970_long = main (SEMCACHE off <13 MB), as expected.
- ✅ **N4 (excl. redirects + census) DONE**: 823.5 MB remain; template-line bytes 49.4 MB; template-dominated articles 28,153 = 24.8 MB. Largest families ≤1 MB each (year stubs '621', Image:Map-of-<state> county pages 0.93 MB, …), very fragmented. Potential far below the ≥1 MB gate after CM already models them -> **N4 DROPPED** (out: exp/n4/out_excl.txt).
- Local L3 started: speed1 vs baseline A/B, 6 MB screen, cpus 4/5, 10 GB caps (runs/sp_baseline, runs/sp_speed1). Pass = identical bytes; measure secs.
- 02:46 UTC: remote main at 13 MB (2311 s), ref check 13/13 MB identical. noreset_long −762 B at 13 MB. N9: pca128 int4 top1 0.4502 but 3.2554 b/B (worse than base 3.2353). sp_baseline writes no curve (older build) -> compare final metrics only.
- 03:16 UTC: remote main 14 MB (3520 s; 13->14 MB took 1208 s, transformer on). ref check 14/14 identical. noreset_long −794 B @14 MB. sems970_long +0 @14 MB (knob confirmed in child log; SEMCACHE apparently not yet storing/finding — watch; if still 0 at 16 MB investigate). NOTE correction: sems=970 stores MORE states (p1<0.97 vs 0.95), not fewer.
- N9: lda64 int4 top1 0.4465 **3.2052 b/B = best (−0.030 vs base 3.2353) with HALF the key dims (64)** -> cheaper + better. lda128 int4 3.2631, pca128 whiten 3.4246 (bad).
- speed1 6 MB screen: payload 1,430,007 B, wall 2365 s, user 2254 s, instr 7.650e12; baseline still running.
- 03:46 UTC: remote main 15 MB, ref check 15/15 identical. noreset_long −797 B @15 MB (gain made in 2–13 MB, flat since). sems970_long +5 B @15 MB (SEMCACHE now active; tiny).
- ✅ N9 study_1 DONE (stats 13–25, db 25–29, q 29–31 MB, 20k q; readout bits/byte of kNN alone, not archive): base 3.2353 | float 3.2318 | raw192 3.2101 | pca128 3.2554 | pca128w 3.4246 | lda128 3.2631 | **lda64 3.2052** | lda64+pca64 3.2052 (identical to lda64 -> suspect the concat variant is a no-op bug; check before trusting).
- L4 started: N9 study_2 robustness, stats 13–30, db 30–34, q 34–35.5 MB (exp/n9dump/study_2.log).
  - lda64+pca64 explained: not a no-op; LDA rows unit-norm -> projections ~100s, whitened PCA ~1 -> per-row int4 max zeroes PCA half. Fix later by scaling each half to equal RMS.
- 04:20 UTC: sp_baseline KILLED: baseline build has no NEIF_SCREEN_BYTES (codes full file; 2.9% after 2 h). Redo A/B as sp2: lab build 44d71f77 (plan_none, = neif-2.0+screen+lab) cpu4 vs speed1 cpu5, 6 MB, simultaneous. noreset_long −801 @16 MB; sems970 +1.
- 04:46 UTC: main 17 MB (8343 s, ~1550 s/MB -> 20 MB ≈ 06:05 UTC). ref 17/17 identical. noreset −805, sems970 0. N9 study_2: base 3.1990, raw192 3.1795, pca128 3.2330 (same ordering as study_1).
- 05:16 UTC: main 19 MB, ref 19/19 identical. noreset −807 @18; sems970 −17 @18 (first real SEMCACHE effect).
- ✅ **speed1 A/B (sp2, simultaneous, 6 MB)**: payload identical 1,430,007 both. user s: lab 2273.95 vs speed1 2271.22 (−0.1% = noise). **speed1 ≈ no gain in metadata region**; would need a text-region test (not lab-enabled) -> parked.
- N9 study_2 (q 34–35.5 MB): base 3.1990 | raw192 3.1795 | pca128 3.2330 | pca128w 3.4110 | lda128 3.2269 | **lda64 3.1562 (−0.043 vs base)** -> LDA64 win REPLICATES on a 2nd region, larger margin.
- L5 started: study_3 (window 1) with lda32/48/96, lda64 int8/float, lda64 std-whitened, fixed equal-RMS concat (cpu 4, cap 16 GB).
- 05:46 UTC: **remote main reached 20 MB = 3,367,409 = ref22 EXACT (20/20 MB identical)**. Checkpoint 20 MB at 05:33: 9 children forked, isolation 2.7–3.6 s each. RAM: 104 GB used, MemAvailable 22 GB, Anon 77 GB + Shmem 27.5 GB (memfd copies), RSS main/long 10.2 GB, children 8.0 GB; COW already fully broken -> near peak, no OOM. Load 12 on 12 threads.
- noreset_long −811 @19 MB; sems970_long −20 @19 MB.
- N9 study_2 final: lda64+pca64 (old unscaled concat) = lda64 3.1562 (same scale bug).
- 06:16 UTC: HT contention: children at 20 MB no 21 MB mark after 43 min (alone ~27 min/MB) -> 4 MB windows ≈ 3.5–4 h; main also ~2x slower during checkpoints. Revised main ETA 46 MB ≈ 04:00–06:00 UTC 12-06 (guard 17:07 ok). noreset_long −813 @20 MB, sems970_long −52 @20 MB.
- 06:46 UTC **hz1 checkpoint 20 MB, first MB (20->21) vs base 3,512,502** (base child == main EXACT, remote fork at depth validated):
  noreset −15 | semq995 −6 | semq999 −8 | sems970 −13 | semt15 +20 | semt30 +51 | semflip_2 (2 flips) +79 | semflip_1 (1 flip) +266.
  Reading: flips matter most (each extra probe bucket helps a lot) -> **test kFlip 4/5/6 (needs code: kProbe const)**; T=20 is near optimal; lookup/store thresholds help slightly in the "more" direction (try semq/sems further: 999.5? sems 980/990).
  Scale: ~10–20 B/MB ≈ 5–10 KB over the stream for the threshold knobs; flips is the bigger lever.
- N9 study_3: lda32 int4 3.2479 (worse than lda64 3.2052) -> 64 dims is the sweet spot so far.
- 06:55 UTC: code: SEMCACHE flips up to kFlipMax=6 via knob semflip (=flips+1), compact bucket stride np=1+flips (default kFlip=3 -> original layout/order). kCandMax grows (kProbe=7 slots). Backups exp/lab/{predictor.cpp,semantic_cache.h,comp9}.44d71f77. Building (buildq_flips.out).
- 07:16 UTC **hz1 @20 MB, 2 MB window (20->22) vs base 3,628,528**: noreset −24 | semq995 −10 | semq999 −11 | sems970 −21 | semt15 +31 | semt30 +107 | semflip_2 +142 | semflip_1 +508. Base child == main == ref22 (22/22 MB identical) -> remote fully validated.
- N9 study_3: lda48 int4 3.2065, lda96 int4 3.2259, **lda64 int8 3.1771 (−0.058 vs base 3.2353)** -> int8 > int4 for LDA keys.
- Build **4984f535** (4,046,883 B) = flips up to 6. Validation plan: wave "flips" on server, own parent to 22 MB (curve must == ref22), forks at 20 MB semflip=5/6/7 (4/5/6 flips), 4 MB windows; compare vs hz1 main curve.
- 07:22 UTC: wave flips launched on server (run_wave.sh flips 22000000 3, oom_adj 500).
- 07:46 UTC ✅ N9 study_3 final (window 1): lda32 3.2479 | lda48 3.2065 | lda64 int4 3.2052 | lda96 3.2259 | **lda64 int8 3.1771 ≈ float 3.1776** | lda64 std-whitened 3.3365 | lda64+pca64 equal-RMS 3.3116. -> pick **LDA64 unwhitened, int8** (same bytes per entry as current int4x128!).
- L6 started: study_4 = all variants on window 2 (q 34–35.5 MB), pid 1570397.
- hz1: main 23 MB, ref 22/22 ok; noreset −838 @22, sems970 −64 @22.
- 08:05 UTC: N9 code in exp/n9/src (from lab 4984f535): kD 64, learned int8 W (n9_w.h, kSemW) via exact int8 dot SemDotI8, exact integer key scaling (u/ym), int8 ring (memcpy, kKB=64 = same memory), int8 cosine rerank. fit_w.py: W 13–25 MB fit: scale 425, |w| mean 24.4, zeros 1.5%. Building (compile check with holdout W).
- 08:16 UTC ✅ N9 int8-W check (fit 13–25, db 25–29, q 29–31): floatW 3.1532 | **int8W 3.1510** vs base key 3.2353 on same window (study_1) = **−0.084 b/B** readout; int8 weights lossless. n9 compile OK: 572fda6d 4,057,647 B (+10.8 KB vs lab).
- Full fit W on 13–35.5 MB (1M stores) -> n9/src/src/n9_w.h, rebuilding. Plan: server wave "n9" (parent only, N=36 MB, oom_adj 500) after hz1 20 MB children end (~09:30); compare per MB vs hz1 main from 13 MB.
- hz1: wave_flips parent @2 MB +0 vs main (ok so far).
- 08:42 UTC ✅ **hz1 @20 MB final, 4 MB window 20->24 (base 555,486 B)**: noreset −51 | sems970 −36 | semq995 −16 | semq999 −16 | semt15 +74 | semt30 +127 | semflip_2 +268 | semflip_1 +889. Times ~9.8–10.1 ks each (contended). Consistent with 1/2 MB reads.
- Launched on server: wave **n9** (build 3fb41fc9 = full-fit W 13–35.5, scale 469, parent only to 36 MB) and **combo_long** (noreset,sems=970,semq=995 from 1 MB to 46 MB).
- 09:16 UTC: main 26 MB. combo_long knobs parsed ok (noreset,sems=970,semq=995), −62 @5 MB (noreset alone ~−5x at 5 MB... compare later). n9 wave parent = main @5 MB (pre-SEMCACHE, as expected). flips wave = main @13 MB. noreset_long −867 @24, sems970 −83 @24. Load 6 = all 6 physical cores busy (HT idle only).
- 09:46 UTC: **flips build 4984f535 == main at 14 MB with SEMCACHE active** -> default path byte-identical, validated. combo_long @10 MB = noreset_long exactly (2,026,498; SEMCACHE knobs inactive <13 MB) as expected.
- ✅ N9 study_4 (window 2, q 34–35.5): lda32 3.2077 | lda48 3.1611 | lda64 int4 3.1562 | lda96 3.1832 | **lda64 int8 3.1143 vs base 3.1990 = −0.085** -> replicates window 1 (−0.058, int8W −0.084).
- 10:16 UTC: N9 study_4 final: lda64 float 3.1160, whitened 3.2896, concat 3.2733 (same pattern). L7 started: sweep_tk.py (T x K for base vs lda64i8 full-fit W, db 25–29, q 29–31, 10k q). combo_long −762 @13 (=noreset). n9 wave = main @13 MB.

## 2026-12-05 10:25 UTC — TEST QUEUE (user: more tests = better)
Local offline (n9dump, ~1–2 h each, 1 core, ≤16 GB):
 Q1 sweep_tk: T x K for LDA64 (running)
 Q2 LSH recall: SimHash buckets (kL 16, kB 18, flips 3..6) with LDA64 vs base key -> share of exact top-32 found
 Q3 two W (metadata/lists vs prose), or W per previous-byte class
 Q4 key + context: LDA on [q, prev-byte embedding]
 Q5 store policy: which p1 range of states pays as neighbours (sems/semq offline)
 Q6 LDA dims for sketch vs key separately (sketch 96 bits from LDA directions)
Local lab (8–10 GB, docker): Q7 n9 speed cost (int8 dot vs ±1) on 14 MB screen; Q8 n9 decode check (archive9 round trip, small screen)
Server: S1 flips 4/5/6 @20 MB (flips wave, ~14:00) | S2 hz1 checkpoints 30/40 MB | S3 n9 long A/B to 36 MB (running) | S4 combo_long (running)
 next waves: S5 n9 + forks at 20 MB (semt per Q1, flips 4–6, sems/semq) | S6 n9 + best knobs combined long run | S7 kNLog 25 (2x entries) if memory allows | S8 noreset in BITLSTM variants
- 10:50 UTC: n9 wave first SEMCACHE MB: **−22 B @14 MB** vs main. L8 started: lsh_recall.py (Q2, SimHash recall base vs lda64i8, flips 3/4/6, 2k queries).

## 2026-12-05 11:05 UTC — dashboard https://<dashboard>
- `dash/server.js` (no deps, PM2 `hutter-dash`, <ip>:3016), haproxy acl is_hutter -> hutter_app (backup /etc/haproxy/haproxy.cfg.bak-hutter-*), behind the standard <host> basic auth + noindex. PORTS.md row + port line, mirror `haproxy-hutter.cfg`.
- Renders live: Hetzner batch (ref check, per-checkpoint knob tables vs main, running children, long runs/waves with Δ sparklines, batch.log), local study logs (exp/n9dump/*.log), status snapshot (cloud/status.sh -> cloud/status_latest.txt, also rsyncs server out), LEDGER newest-first, ideas/GOAL/RESULTS/TODO, /raw/LEDGER.md.

## 2026-12-05 11:30 UTC — GitHub/web novelty scan -> refs/github_scan_2026-12-05.md
- N9 (learned LDA key projection): novel in compressors. Paper precedent outside: CKMT (ACL 2022, tjunlp-lab/PCKMT) token-supervised contrastive key compression 1024->64 for kNN-MT; efficient-knnlm uses PCA. Cite CKMT if written up.
- flips 4-6 and noreset: already done by ex-girlfriend 2.0 (kFlip 15; BITL_SEQ=0, −1,218 B/50 MB). Tuning points only.
- Fork lab: novel as warm-checkpoint A/B; DeanCooper777/HutterPrize2 has a cold K=16 split eval (~8 h, ~$12) + 3-process fork pipeline (identical bits, 2.7-3x).
- New: OleksandrDreval/cmix-neif-3.1 claims S=93,345,107 (−43,849 B, packing/weight codec only, decode unverified). HutterPrize2 NEIF_ACT16 = −0.074% bits on 3 MB (model gain, stackable). Lookaside-LM: gate on neighbour distance/margin beats entropy gate -> idea for semt/readout gating.
- Queue additions from GitHub scan (refs/github_scan_2026-12-05.md): Q9 HutterPrize2 NEIF_ACT16 (16-bit activations, −0.074% on 3x1 MB, est −66 KB) -> server fork A/B; Q10 cmix-neif-3.1 packing + lossless weight coder (−43.8 KB, GPL, stackable; verify decode); Q11 Lookaside-LM style readout gating on s_max / margin (offline in n9dump first). NOTE: flips>3 and noreset were done by ex-girlfriend 2.0 (15 flips; BITL_SEQ=0, −1,218 B/50 MB) -> not our novelty, credit if used. N9 (learned LDA key) = novel in compressors (closest: CKMT ACL 2022, cite).

## 2026-12-05 11:45 UTC — new ideas derived from the GitHub finds (queue)
- A1 online-learned readout temperature per match class (s_max, margin top1-top2, #agreeing of K) — beats Lookaside fixed gating; offline first (n9dump).
- A2 neighbour-vote features (vote entropy, #distinct bytes, s_max) as mixer/SSE inputs instead of a gate.
- B1 online LDA refit of the SEMCACHE key every N MB (0 KB weights, adapts to region drift); ring keyed per W generation. Novel.
- B2 W per region (metadata / lists / prose) via neif's region detector (= Q3).
- C1 compressibility-aware weights (entropy penalty / QAT rounding of transformer weights) — beyond neif-3.1's −44 KB codec.
- C2 CM coder for weight tensors (predict w from neighbours + same position previous layer).
- D1 selective precision: per-op A/B (attention scores / softmax / logits) instead of ACT16 everywhere; reinvest saved time.
- D2 online logit calibration (per-context temperature/bias) if neif SSE doesn't already cover it.
- E1 window->full predictor from our warm forks + long runs (replaces cold 16-split A/B).
Order: A1/A2 + C1/C2 sizing offline now; B2 + D1 next server wave; B1 after N9 full result.
- 11:55 UTC ✅ **Q2 LSH recall (base key, emulated neif index 16x18 bits, kM 15, 2k queries, db 25–29 / q 29–31)**: flips3 recall@32 0.275, 795 cand, readout 3.5717 | flips4 0.302, 985, 3.5384 | flips6 0.339, 1358, 3.5109. Exact kNN readout same window 3.2353 -> **index misses cost ~0.34 b/B** (emulation ranks all candidates by cosine = upper bound for neif's sketch+rerank). => NEW LEVER: index recall (more flips / more tables / learned or PCA-aligned hyperplanes / multi-index on LDA dims). LDA run restarted (OOM fix: chunked hashing).
- L9 started: temp_class.py (A1 per-class T vs global T, base + lda64i8, 16k q).
- 11:16 UTC (clock check: the three entries above stamped 11:30/11:45/11:55 were really ~11:00–11:10; my estimate was wrong).
- **Q2 LSH, lda64i8 flips3: recall@32 0.254, 769 cand, readout 3.4359 vs base flips3 3.5717 = −0.136 b/B through the real index** (exact-kNN gap was −0.084; LDA helps more under LSH).
- Q1 sweep_tk K=16: base best so far T=0.045 3.2876 (T=0.020: 3.3841); lda64i8 T=0.045 3.2498 -> optimal T > 20e-3 at K=16; await K=32/64.
- Server: main 29 MB; noreset_long −918 @28; sems970 −63; combo/n9 slow (14 MB; transformer on, contention).
- Local RAM: 3 jobs 24.4 GB of 26 — no new local job until one ends.
- 11:46 UTC ⚠️ **Offline readout T does NOT transfer**: offline best T ≈ 0.065 (temp_class global; sweep K=32 base 3.0719 @0.030 vs 3.1526 @0.020), but server semt=30 was WORSE (+107 B/4 MB, semt15 +74). Mixer/SSE rescale the cache output -> readout-alone bits/byte is a poor proxy for T-type knobs; only server A/Bs decide. For N9 the more robust offline signal is neighbour quality (top1 0.4631 vs 0.4567, LSH-recall readout −0.136).
- A1 per-class T vs global T: base −0.0144, lda −0.0126 b/B offline -> small + T doesn't transfer -> **A1 deprioritized**.
- Q2 lda64i8 LSH: flips3 0.254/3.4359, flips4 0.278/3.4110, flips6 0.310/3.3685 (base 3.5717/3.5384/3.5109) -> LDA ahead at every flip count (−0.13..−0.14).
- n9 wave vs main: 13 MB 0, 14 MB −22, **15 MB 0 exactly** (2,831,052) — watch 16 MB.
- Server main 29 MB since ~11:03 (slow MB, contention).
- 11:55 UTC: L10 started: b2_region.py (B2: W per markup-density class, partitioned cache vs one W).
- 12:17 UTC: 30 MB checkpoint forked (6 children); RAM 16 GB avail; flips wave forks 3 more at 20 MB in ~2 h -> **stopped sems970_long (pid 4142) at 29 MB, final −69 B vs main** (flat −63..−83 since 22 MB; forks cover sems). b2_region: markup-density median 0 -> classes = no-markup vs any-markup in prior 256 B. batch.log 'rsync failed' 12:04 (transient, check next).
- 12:20 UTC: **stopped noreset_long (pid 4140) at 29 MB, final −932 B vs main** (plateau since ~20 MB; combo_long carries noreset). RAM avail after: see next tick.

## 2026-12-05 12:35 UTC — disk cleanup: hutter 273 GB -> 3.9 GB
- Cause: hz_continue rsynced the fork children's fd*_ppm.page (sparse 14.7 GB on server, dense after plain rsync) -> cloud/ 233 GB. Fix: rsync `--exclude 'fd*'` in hz_batch.sh, status.sh, new guard (pid in guard.pid, same deadline 2026-12-06 17:07Z), new loop cloud/hz_sync.sh (replaces hz_continue loop; cancels on DONE). Deleted synced fd* copies.
- exp/runs: deleted regenerable preprocess intermediates (.main, .main_reordered, .ready4cmix, .main_phda9prepr, ppm.page, fd* pages) of finished runs; removed 12 coder-stream copies byte-identical (cmp) to n9dump100/archive9.cmix.temp. Kept: n9dump100/{semdump.bin,archive9.cmix.temp} (studies need them), ref22 stream, all curves/logs/metrics.
- 12:46 UTC ⚠️ **n9 on server, cumulative vs main: 14 MB −22, 15 MB 0, 16 MB +36 B** (per MB −22/+22/+36). Offline −0.08..−0.14 b/B readout NOT showing yet; W fit window (13–35.5 MB) even covers these MB. Early (cache filling) — judge at 20+ MB; if still ≥0, suspects: (a) readout proxy ≠ mixer value (as T), (b) kD 64 changes sketch/rerank stage (sketch bits from 64 dims), (c) build detail (int8 key scale). Plan if flat: offline emulate full neif pipeline (sketch -> rerank -> readout) with LDA key; check sketch built from ck.
- b2_region OOM at 14 GB cap (evaluate 256×2.24M f32) -> restarted with 18 GB cap (pid 1718778).
- sweep_tk K=64: base T=0.030 2.8927, lda 2.8489 (still ahead every cell; offline only).
- main 31 MB; combo_long −801 @16 MB.
- 13:16 UTC ✅ **smax_dist (3k q, db 25–29)**: s_max quantiles 10/25/50/75/90 base [.874 .909 .935 .955 .968], lda [.887 .928 .956 .973 .983] -> LDA cosines HIGHER. neif similarity classes (kC1E3 833 / kC2E3 927, used for end-stage/BITLSTM contexts) put 3.9% / 41% of base lookups below; for LDA the same fractions need 840 / 947. In n9 the classes are mis-calibrated (more lookups in class 3) -> plausible cause of n9 +36 B. **n9b build** = n9 + kC1E3 840, kC2E3 947 (exp/n9b, building). T (kTE3 20) probably fine: spread similar.
- ❌ **B2 (W per markup class)**: one W/all db 3.1434 vs split (own W, own db) 3.2360 b/B -> splitting the cache loses neighbours across classes; own W on own db also not better than one W on own db (class1 2.9330 vs 2.9168). **B2 dropped.**
- sweep_tk K=64: lda 2.8270 @T45 vs base 2.8609.
- 13:25 UTC: L11 started: lsh_geom.log = LSH geometry variants at flips 3, both keys: L24B18M15 (more tables, +50% bucket RAM), L16B16M15 (bigger buckets), L16B18M30 (more per bucket). Goal: cheapest recall gain (index misses ~0.34 b/B).

## 2026-12-05 13:40 UTC — papers scan -> refs/papers_scan_2026-12-05.md
- No 2025-26 paper is near neif on enwik9 (Nacrith 0.939 bpb enwik8 via 135M GPU LLM; StateSMix ~2.1; wPoE −0.01..−0.08 pp). Value is in components only.
- Top picks: (1) rate-aware weight rounding (CERWU 2505.18758 / EntQuant 2601.22787), offline, est −50..−200 KB; (2) SEMCACHE recall bundle: rotation/ITQ before SimHash on LDA keys, cross-polytope LSH, SOAR spill -> lsh_recall.py variants; (3) RaBitQ-style sketch filter; (4) ParetoQ 2/3-bit grid (GPU); (5) Muon halves retrain GPU cost (T1 enabler).
- Cheap knobs: MM-v2 fill-dependent readout bandwidth (T(n)), online logit-bias head (Nacrith), optimizer-under-drift for the fast-weight head and AdaGrad stage.
- Negative: dynamic eval on Gated-DeltaNet/KDA hybrids <1% (2610.33025) -> don't spend hours on online transformer training; spend them on retrieval.
- 13:33 UTC: **n9b wave launched** on server (build 70b28b4c, n9 + kC1E3 840 / kC2E3 947, N 36 MB, parent only). **combo_long stopped at 16 MB, final −801 B** vs main (freed core + 10 GB). Server RAM avail 43 GB.
- Queue from papers scan (refs/papers_scan_2026-12-05.md): P1 rate-aware weight rounding (CERWU/EntQuant, offline, EV −50..−200 KB) -> local next; P2 LSH recall bundle (rotate/ITQ before SimHash, cross-polytope, SOAR 2nd-bucket insert) -> extend lsh_recall.py; P3 RaBitQ filter instead of sketch; P6 fill-dependent readout sharpness (server forks only).
- 14:05 UTC ✅ **P1/C2 sizing (exp/p1/sizing.py)**: container 3,744,629 B; int4 weight rows = 9,227,344 values (155 tensors). Ideal adaptive entropy: order-0 per tensor 3,672,032 B (3.184 bits/w); per-column 3.296, per-row 3.289, left-neighbour 3.192, same position previous layer 3.192 bits/w -> **contexts give nothing: weights are ~iid within a tensor. Lossless headroom ≈ 0 (C2 CM weight coder DROPPED).** neif already has rate-aware QAT (c1_rate_v2, lambda 2.7e-9) + bits-back neuron order. Only lossy remains (P1 rate-aware re-rounding / P4 fewer bits), which needs a CE check: plan = re-round with Fisher-weighted rate term, rebuild container, measure coded bytes on a few MB local window (container fingerprint in source must be updated). Expected gain smaller than paper (already rate-trained).
- 14:10 UTC: ideas.md §8 added (P1–P8 papers + derived A1–E1 status). **P2 queued** (exp/n9dump/run_p2.sh, starts after lsh_geom): lsh_recall.py LSH_VAR=balance (per-dim unit-variance hashing), rot (random orthogonal rotation), soar (2nd insert into least-certain-bit bucket, 2x bucket RAM), flips 3, both keys -> p2_variants.log. P3 (RaBitQ) + P6 (fill-dependent T knob, needs C++) next; P1 lossy re-rounding needs container rebuild + local CE window -> design next.
- 13:46 UTC ✅ **lsh_geom (flips 3, 2k q; readout over candidates)**: base L16B18M15 0.275/3.5717 (ref) | L24B18M15 0.349/3.4867 | L16B16M15 0.192/3.7419 | **L16B18M30 0.404/3.4776**; lda L16B18M15 0.254/3.4359 | L24 0.316/3.3530 | B16 0.186/3.5759 | **M30 0.377/3.3397**. More entries per bucket is the best lever (−0.094 b/B base, −0.096 lda); bigger buckets (B16) hurt. BUT bucket table = 16 tables x 2^18 x kM x 16 B slot = 1 GB at kM 15; M30 = +1 GB and neif RSS is already ~10.2 GB -> only feasible at equal RAM: **design idea: kM 30 with 8-byte slots (32-bit counter + 32-bit sketch instead of 96-bit)**; sketch precision loss to test (sketch not in emulation). Code: kM==15 static_assert + cache-line prefetch layout (predictor.cpp:691-736).
- ⚠️ n9 vs main: 17 MB **+68 B** (getting worse). n9b (remapped classes) started 13:33, first data ~14 MB in ~2 h.
- sweep_tk ended (30 rows): best base K=64 T=0.045 2.8609, lda 2.8270 (offline readout only).
- Server main 32 MB.
- 14:16 UTC ✅ **P2 variants (flips 3, 2k q)**: base balance 0.276/3.5527 (−0.019), rot 0.242/3.5745 (0), soar 0.252/3.5947 (+0.023); lda balance 0.310/3.4521 (+0.016), **rot 0.252/3.4160 (−0.020)**, soar 0.233/3.5001 (+0.064). All small; SOAR hurts (kM newest shared by 2x entries). P2 ≪ kM 30 (−0.095). -> P2 parked; maybe rot for lda later.
- Builds started: **exp/m30** (kM 30, 16-B slots, +1 GB, upper bound) and **exp/m30s** (kM 30, 8-B slots: counter + 32-bit sketch, kSk 32, same RAM as lab). Both from lab 4984f535 src, SemOldest scalar. Plan: local runs 0->18 MB vs ref22 curve (SEMCACHE from 13 MB; ~1750 s/MB local), 2 runs x ~11 GB.
- Server: main 33 MB; n9b at 1 MB; 30 MB forks still running; flips wave 19 MB.
- 14:40 UTC: builds OK (m30 bc706aa8 4,046,945 B; m30s a3364a15 4,046,799 B). **Local runs started**: runs/m30 (cpu 4) + runs/m30s (cpu 5), 0->18 MB, cap 13 GB each, compare curve vs ref22 from 13 MB. Cleanup intermediates after end (disk rule).
- 14:46 UTC ✅ **hz1 checkpoint 30 MB (4 MB window 30->34, main 670,509 B)**: noreset 670,463 (**−46**), sems970 670,505 (−4), semq995 +14, semq999 +22, semt15 +30, semt30 +243. Same order as at 20 MB (noreset −51, sems −36, semq −16, semt +74/+127): knob gains shrink with depth; only noreset holds (~−12 B/MB). Knob tuning of thresholds/T = dead end; structural changes (kM, key) only.
- ⚠️ n9 vs main 18 MB: +78 B (cum). n9b at 6 MB.
- 14:47 UTC: server had free cores (30 MB forks ended) -> **wave m30s launched** (build a3364a15, N 21 MB, J 4): parent + forks at 16 MB, 4 MB windows: base, semflip=2 (=1 flip), semflip=6 (=5 flips), noreset. NOTE semflip = flips+1 (labels semflip_N = knob value). Local runs/m30 + runs/m30s keep going (same parent, cross-check: server m30s curve must equal local m30s).
- 15:16 UTC: flips wave first MB (20->21): flips4 −12 B, flips6 −25 B vs main (flips5 no point yet). n9 +98 @19 MB (still worsening, ~+20 B/MB). n9b 9 MB. Local m30/m30s at 4 MB = ref22 (pre-SEMCACHE, as expected). Disk 16 GB (local run intermediates, cleaned at end).
- 15:46 UTC: flips wave vs main: flips4 −24 @22 MB (2 MB), flips5 −19 @21, flips6 −25 @21 (1 MB). **❌ n9 stopped at 20 MB: +122 B** (cum from 13 MB, ~+17 B/MB; offline readout gain did not transfer). n9b decides the key idea (12 MB now, first SEMCACHE MB next).
- Freed server core -> **two long runs from 1 MB to 46 MB**: flips6_long (semflip=7) and nrflips6_long (noreset,semflip=7) — cumulative value + time cost of 6 flips (time is the currency). Server RAM avail 66 GB.
- 16:16 UTC: **flips wave @22 MB (2 MB window): flips4 −24, flips5 −43, flips6 −56 B** (monotone: more flips better). n9b @14 MB −24 (n9 had −22 at 14: same so far; 15+ decides). Long runs @5 MB: flips6 0, nrflips6 −62 (noreset early gain). Local m30/m30s 13 MB = ref (SEMCACHE starts now). Server load 5 (6 cores): balanced, no new job (HT contention).
- 16:46 UTC: first SEMCACHE MB (13->14) of local **m30 −9 B, m30s +14 B** vs ref22 (early, cache empty-ish). n9b @15 MB +1 (n9 was 0 at 15 -> same path so far). Long @12 MB: nrflips6 −687 (noreset), flips6 0 (pre-cache). Main 38 MB.
- 17:16 UTC: **m30 +1 B, m30s +35 B vs ref22 at 15 MB** (2 SEMCACHE MB). Server m30s +14 @14 MB = local m30s +14 @14 (cross-host consistent ✓). Likely why the emulator's −0.095 b/B doesn't show: emulator ranks ALL candidates by exact cosine, neif re-ranks only the kPre=128 best by sketch distance -> doubled candidates mostly cut by kPre; with a 32-bit sketch (m30s) the cut is noisier -> worse. Next variant if this holds at 18 MB: kM 30 + kPre 256 (time cost) / emulate sketch+kPre in lsh_recall first (cheap).
- n9b @15 MB +1 (unchanged since last tick: slow MB).
- 17:35 UTC: lsh_recall.py + LSH_SK/LSH_PRE (sketch bits, kPre cut by sketch Hamming distance before cosine rerank = neif pipeline). Running ON SERVER (numpy installed in rescue; data copied to /w/emu, oom_adj 900): base key, flips 3: M15 sk96 pre128 (neif), M30 sk96 pre128 (m30), M30 sk32 pre128 (m30s), M30 sk96 pre256, M15 sk96 pre256 -> /w/out/emu_sketch.log (synced).
- 17:46 UTC ⚠️ **Server RAM near OOM** (MemAvailable 5 GB): 40 MB checkpoint forked 8 children at 17:30 on top of 2 long runs, n9b, m30s wave and my server emulator. Fixed: killed emulator (my mistake: started a 8+ GB job before a known checkpoint), **killed 40 MB children semflip_1, semflip_2, semt_30** (known losers at 20 & 30 MB), **stopped m30s wave** at 15 MB (+35 B, = local; its 4 forks at 16 MB would have added ~40 GB). Avail now 44 GB. No OOM kills. Lesson: check run.sh checkpoint schedule (20/30/40 MB of main) before adding server jobs; emulator goes back to local after the m30 runs.
  (Also: `pkill -f`/cmdline loops over bash on the server matched my own ssh shell twice — use exact pids only.)
- Results: emu M15 sk96 pre128 (neif pipeline) recall 0.275, readout 3.5901 (vs 3.5717 all-candidates cosine: sketch cut costs only 0.018 b/B at kM 15). n9b @16 MB **+31 B** (n9 was +36 @16) -> remapped classes don't fix it. m30 +7 / m30s +58 @16 MB (local).
- 18:16 UTC ❌ **My bug: flips6_long / nrflips6_long ran with /w/comp9 = build 44d71f77 (kFlipMax 3)** -> semflip=7 clamped to the default 3 flips: flips6_long == main exactly, nrflips6 == noreset only (−794 @14 = combo). 2.5 h of 2 cores wasted. Fixed: run_long.sh takes BIN (default /w/comp9); both restarted from 1 MB with BIN=/w/comp9_flips (4984f535, verified sha). Old outputs kept as long_*_badbin on server. Rule: a knob run must name its binary; check kFlipMax/knob range of that build.
- n9b @17 MB **+64 B** (n9 +68 @17) -> **N9 learned key: DEAD** (both variants). Local m30 −2, **m30s +89** @17 MB. Main 41 MB. Server avail 60 GB.
- 18:20 UTC: n9b stopped at 17 MB (+64 B).
- 18:46 UTC: **local m30 −15 B, m30s +125 B vs ref22 at 18 MB** (5 SEMCACHE MB; m30 last MB −13). m30s (same RAM, 32-bit sketch) ❌ dead. m30 = −3 B/MB for +1 GB RAM -> not worth it (RAM ceiling). kM line closed. Local intermediates deleted.
- ❌ **My bug #2: wave flips ran with N=22 MB but windows 20->24** -> parent ended at 22 MB (rc 255, children E170/E256 at 15:44–15:47). Flips results = 2 MB windows only (flips4 −24, flips5 −43 @21-22, flips6 −56). Rule: N >= max(at+win). 
- Next: **f15 build** (lab + kFlipMax 15; ex-gf 2.0 uses 15 flips) -> server wave N 18.5 MB, forks at 14 MB, 4 MB windows: flips6/10/15 (semflip 7/11/16) — measures flips curve beyond 6 incl. time.
- 18:55 UTC: local emu_pre.log: neif pipeline (sk96) kPre 128 vs 256 at flips 3 and 6 (base key).
- 19:03 UTC: **wave f15 launched** (build 1960d7d9, kFlipMax 15), N 18.5 MB, J 3, forks at 14 MB 4 MB windows: flips6/10/15. Peak RAM ~40 GB (avail 54) at ~14 MB in ~4 h; 40 MB children end before.
- 19:16 UTC ✅ emu_pre (neif pipeline, base key): kPre 128->256: flips3 3.5901->3.5853 (−0.005), flips6 3.5377->3.5191 (−0.019); flips 3->6 at kPre128 −0.052. Offline proxy (weak, see m30). -> real test: **local p256 build** (kPre 256), run 0->18.5 MB, fork at 14 MB flips6; compare parent vs ref22 (kPre effect at flips3) and child vs server f15/flips6 child (same window 14-18) = kPre effect at flips6 + time.
- 19:30 UTC: p256 built (bdc5f741) and **local run started** (runs/p256, cpus 4-5, cap 26 GB, J 1).
- 19:46 UTC ✅ **hz1 checkpoint 40 MB (40->44, main 701,542 B)**: noreset **−65**, sems970 −6, semq995 +25, semq999 +40, semt15 +61 (semflip_1/2, semt_30 killed for RAM). Confirms 20/30 MB: noreset only real knob gain (~−13..−16 B/MB); thresholds/T useless.
- Main batch at 45 MB (ends 46 MB ~1 h). Server load 4 -> **wave f15b launched** (f15 build, N 26.5 MB, forks at 22 MB: flips 6/10/15, 4 MB windows) = second depth for the flips curve; forks at ~22 MB in ~7 h, after f15's 14 MB forks finish (RAM).
- 20:16 UTC: **main batch reached 46 MB = 7,577,879 B** (end of screen; DONE written when all waves/longs end). **flips6_long first cache MB (13->14): −45 B**; nrflips6 −842 = noreset (−794) + flips (−48): additive. f15 at 13 MB (forks at 14 next), f15b 5 MB, local p256 8 MB.

## 2026-12-05 20:46 UTC — ❌ SERVER CANCELLED EARLY (my bug #3)
- run.sh waited only for `pgrep -x 5` (comm of the main run). The waves/long runs run as comm "memfd:cmix", so when the main run ended at 46 MB, run.sh wrote DONE at 20:02 UTC; hz_sync synced it at 20:25 and **cancelled <server> immediately** (API: cancelled, then 404 = gone). Guard stopped as designed.
- Lost (unfinished): wave f15 (forks at 14 MB were about to start), f15b (5 MB), flips6_long (14 MB: −45 B), nrflips6_long (14 MB: −842 B). All data up to 20:25 UTC is synced locally.
- Server time 01:07–20:25 UTC = 19.3 h x €0.1987 = €3.84 (+VAT ≈ €4.6 ≈ $5.3). Budget $20.
- Fix in cloud/remote/run.sh: wait for "5" OR "memfd:cmix" OR run_wave/run_long scripts. (My summary claim "DONE only when ALL runs finished" was wrong — never verified the comm of wave processes.)
- **User action: remove the iptables exception** for <ip> (server gone).
- 21:16 UTC: no server (cancelled 20:25). Local p256 (kPre 256) at 14 MB: −3 B vs ref22 (first cache MB); flips6 child forked at 14 MB. Waiting for user decision on new server + iptables cleanup.
- 21:46 UTC: local p256 @15 MB +5 vs ref22 (14: −3). p256/flips6 child @15 MB = parent exactly (2,831,057) — suspicious (n9 also returned to exactly main at 15 MB). Check at 16 MB: if child == parent again, the knob is not acting in this run -> investigate.
- 22:16 UTC: p256 @16 MB **+9 B** vs ref22 (−3/+5/+9: kPre 256 no gain at flips 3). p256/flips6 child @16 = 2,957,847 = **−23 B vs its parent** (knob works; 14->15 MB simply cache-insensitive: child == parent, n9 == main there). So far: flips6 −23 per 2 MB at 14 MB on kPre 256.
- 22:46 UTC ✅ **local p256 @18 MB**: parent (kPre 256, flips 3) 3,170,729 = **+1 B vs ref22** -> kPre 256 useless at flips 3 ❌. Child flips6 (kPre 256) 3,170,634 = **−95 B vs parent over 14->18 MB (−24 B/MB)** — matches server flips6 (−56/2 MB at 20) and flips6_long (−45 @14). 6 flips worth ~−25 B/MB at 14–22 MB.
- Next local: f15 build, fork 14 MB flips15 (J 1, RAM budget) vs same parent path -> compare with flips6 −95 here.
- 23:16 UTC: p256 cleaned (4.5 MB kept). Local f15 run started 22:59 (2 MB now; fork 14 MB flips15 ~03:00, result 18 MB ~05:00).
- 01:00 UTC: SUMMARY.md written (goal, confirmed gains, dead ideas, running, what's left, spend, mistakes); dashboard shows it at the top (+ /raw/SUMMARY.md). Keep it current.
- 01:16 UTC: local f15 parent @15 MB = ref22 exactly ✓; flips15 child @15 MB **+7 B** vs parent (flips6 child was 0 in this MB, which is cache-insensitive). 16 MB decides (flips6: −23 @16).

## 2026-12-06 01:40 UTC — user decision: finish CPU side (core set, ~1 day), then publish on GitHub (2ge) and stop the project
- Core set: (1) f15 15 flips (running), (2) f10 10 flips (queued after f15, same build, runs/f10), (3) ACT16 port from DeanCooper777/HutterPrize2 + 2 windows, (4) neif-3.1 packing size/round-trip check. P1 only if (4) shows weight headroom. Long noreset+flips run skipped.
- 01:55 UTC: **ACT16 ported** (agent; exp/act16, PORT.md, act16.diff): HutterPrize2 commit c6c86afc (base neif 35d1957, our files byte-identical): KDA out-proj + window-attn out-proj 16-bit input, MLP down-proj 10-bit (DNMIN 2); integer-exact dots, -ffp-contract=off -> Intel/AMD-safe; risk: PEXT slow on Zen1/2 (judge CPU?). Build started. Queue (runs/next_queue.sh): after f15 -> act16 run 0->14.5 MB vs ref22 (changes model from byte 0, so no fork) -> f10.
- 01:45 UTC ✅ neif-3.1 check (refs/neif31_check.md): claimed −43,849 B adds up as 2×(−17,468) for the .c5 + 1,831 B more packed code + 10,744 B less payload. BITLSTM −23 KB rodata gives **0** in S because the packed code grew.
- 01:45 UTC ✅ neif-3.1 .c5 (3,727,161 B) is **lossless, verified independently**. Our np2_container.py can't read it (new C++-only coder), so I wrote a Python port of their C++ decoder (refs/neif31_c5_decode.py). Raw tensors: 293/597 identical. After canonical unit order (92 NP/NP2 groups): **597/597 identical**. The unit permutation differs in the NP2 KDA groups, so model output is not bit-identical; that probably explains the payload −10.7 KB (rounding noise, not a gain).
- 01:45 UTC ❌ neif-3.1 S = 93,345,107 is **unverified**: archive9 decompression is "pending" in their docs; compress 54.65 h > 54.52 h (2.0's limit, T=1284, same CPU family); no Geekbench T or VmHWM. Stackable on ours: the .c5 codec (≈ −33 KB net after decoder code; payload rounding shift must be measured). The rest is not worth taking.
- 02:16 UTC: local f15/flips15 @16 MB **−19 B** vs parent (flips6 on p256 parent: −23 @16). act16 build in progress (self-test stub probes 'bitidentisch' passed so far).
- 03:00 UTC: **publish/ prepared (not pushed)**: README, docs/{fork-lab,experiments,lessons,related-work}.md, patches 00–08 vs cmix-neif-2.0, tools/{lab,cloud,offline}, results/{server,local,offline}; paths sanitized (HUTTER_HOME/NEIF_SRC env), privacy scan clean (no names/emails/IPs/server ids/creds). 92 files, 628 KB. Push later as 2ge after user review; update final numbers (f15, act16, f10) before push.
- 03:10 UTC: **user approved publish**: repo 2ge/hutter-neif-lab (public), push after core set finishes (f15, act16, f10) and docs updated with final numbers; commit identity = 2ge GitHub noreply. Then stop project.
- 03:16 UTC ✅ **f15: 15 flips over 14->18 MB = −99 B vs parent** (parent = ref22 exactly at 18 MB). 6 flips (p256 run) −95 B over the same window -> **flips saturate at ~6**; 15 adds nothing. Child time 4 MB: 6,359 s (15 flips) vs 6,146 s (6 flips, other run) -> ~+3% for 15 (load-dependent, rough). act16 built (1852fbaf, 4,048,516 B); queue: act16 run next, then f10.
- 03:46 UTC: act16 run started ~03:25 (f15 cleaned). @1,2 MB identical to ref22 (376,993 / 723,849) — transformer path not active yet in the first MBs, or act16 has no effect there; watch from 3 MB.
- 04:16 UTC: act16 = ref22 exactly 1–8 MB: expected — transformer only switches on at ~13 MB (LEDGER 2026-12-04). First real ACT16 data at 14 MB (~07:30). Run N 14.5 MB is too short for a good estimate -> extend: after this run, consider act16 fork-free run to 18.5 MB instead of f10 (flips saturate at 6, f10 less useful).
- 04:22 UTC: act16 restarted with N 18.5 MB (old 0-8 MB = ref, runs/act16_short_aborted). f10 dropped (flips saturate at 6). (Killed my own shell with pgrep -f again — same lesson.)
- 06:20 UTC ✅ **ACT16 first transformer MBs: −74 B @14 MB, −72 B @15 MB** vs ref22 (13->14 −74, 14->15 +2; 14-15 is the cache/transformer-insensitive MB seen in every run). Biggest single-MB gain of any CPU change. Time not comparable (ref ran with contention). 16–18 MB by ~10:00.
- 06:50 UTC: ACT16 @16 MB **−169 B** cum (15->16: −97 B). ~−85 B/MB on transformer-active MBs so far.
- 07:20 UTC: ACT16 @17 MB **−262 B** cum (16->17 −93). Steady ~−90 B/MB.
- 07:50 UTC ✅ **ACT16 final: −365 B at 18 MB vs ref22** (per MB 14–18: −74, +2, −97, −93, −103; ≈ −90 B/MB on transformer MBs). Full-file naive: ~−90 B/MB x ~490 MB ≈ −44 KB (upstream estimate −66 KB). Time cost not measured (no equal-load reference). -> core set done; update publish docs, push.
- 08:10 UTC ✅ **PUBLISHED: https://github.com/2ge/hutter-neif-lab** (public, 93 files, commit 22f424f, author 2ge noreply). gh active account unchanged (opensubtitles); push used 2ge token only for that command.
- 08:12 UTC: 30-min status cron (37573f47) deleted — project ends. Open: dashboard keep/remove (user), iptables exception removal (user), local run dirs cleanup after act16 ends.
- 08:30 UTC: user removed the iptables SSH exception for <ip> (verified: no rule left).
