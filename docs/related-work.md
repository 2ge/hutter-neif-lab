# Related work we checked (2026-12-05/06)

Two scans: public GitHub repos around the Hutter Prize / neif, and 2025–26 papers. Our notes; EV figures are our guesses, not measurements.

---
# GitHub and web novelty scan, 2026-12-05

Scope: `gh search repos` / `gh search code` / `gh api` (read only; nothing cloned, starred or posted) plus web search.
About 40 repo queries and 15 code queries were run (list at the end). Repos already in `ltcb/github/`, `refs/graveyard.md`,
`refs/pending_deltas.md` or `ideas.md` are not re-reported unless they changed after 2026-12-04.

## 1. Verdict per idea

| idea | verdict | who / evidence |
|---|---|---|
| **N9: learned LDA key projection for SEMCACHE** (64-d, int8, next byte as label) | **NOVEL in compressors.** Partial prior art **outside compression** (paper level). | No Hutter/CM/LLM-compressor repo uses a learned projection for a retrieval cache. neif-2.0, ex-girlfriend 2.0, **cmix-neif-3.1 (new fork)**, DeanCooper777/HutterPrize2 and mulmlord's survey all use or propose a **fixed random** projection. Closest prior art: (a) **CKMT/PCKMT**, Wang et al., ACL 2022 ([arXiv 2204.06175](https://arxiv.org/abs/2204.06175), code [tjunlp-lab/PCKMT](https://github.com/tjunlp-lab/PCKMT)). They train a compact network with a contrastive loss **on target-token labels** that cuts kNN-MT keys by more than 90% (1024 to 64 dimensions). That is the same principle as next-byte-supervised LDA. They also report that PCA keeps quality only down to about half the dimensions. (b) [jxhe/efficient-knnlm](https://github.com/jxhe/efficient-knnlm) (EMNLP 2021) uses **unsupervised PCA** (1024 to 512) on kNN-LM keys. Neither is linear LDA, neither uses SimHash/LSH, and neither runs online inside a lossless coder. If we write it up, cite CKMT as the supervised-key-compression precedent. |
| **More multiprobe flips (4-6 instead of 3)** | **DONE (ex-girlfriend 2.0), already in our lists.** | `rlanday/ex-girlfriend` `src/semantic_cache.h:65`: `kFlip 15` (with kM 63, re-rank 512, rings x2). The bundle gave −5,573 B on 50 MB (pending_deltas XG:226). Going to kFlip 17 gave nothing (graveyard). An intermediate 4-6 on neif-2.0's geometry was never published as a separate value, so our sweep is a tuning point, not a new idea. No other repo touches neif's multiprobe. |
| **"noreset": BITLSTM state not reset at seq/tbptt boundary** | **DONE (ex-girlfriend 2.0), already in our lists.** | ex-gf README:230 "BITLSTM's memory no longer erased every 1,024 bits", −1,218 B on 50 MB, knob `BITL_SEQ` (0 = never reset, `src/bit_head.h:95`). Related but different: mulmlord proposes carrying **KDA transformer state** across articles (unmeasured), and Giannstavr/hutter-sub100 proposes "cross-article carry" (plan only). |
| **Store/lookup threshold tuning** | **Partly done** (ex-gf tuned the geometry, not thresholds). One useful outside result. | No repo tunes neif's store/lookup thresholds. [RiceSouffle/Lookaside-LM](https://github.com/RiceSouffle/Lookaside-LM) (2026-10) is a small kNN-LM study. About 84% of the memory's value comes from a constant blend weight. **Gating on the neighbours (top distance d1 + distance spread/margin) beats gating on model entropy**: +0.52% / +1.89% against about +0.1% (not significant). The optimal λ falls monotonically with neighbour distance (0.163 to 0.049 across quintiles). That suggests a lookup/readout gate keyed on smax and (smax − s2) rather than on transformer confidence. Check whether neif's kUC4 SSE already captures it. |
| **Fork lab** (fork running compressor at checkpoints to A/B knobs) | **NOVEL as an A/B method.** Related tooling exists. | [DeanCooper777/HutterPrize2](https://github.com/DeanCooper777/HutterPrize2) forks neif-2.0 at the first model byte into a **3-process pipeline** (identical output, 2.7-3.0x) and has a **K=16 split evaluation**. Cold models with a 4 MB warm-up give an ideal-code-length baseline of 88,132,116.4 B over the 501,062,281-byte stream. That is 16/16 PASS in about 7.9 h on one 32-vCPU EPYC instance at about $10-14. It is not checkpoint forking: every split restarts cold, so cache-filling effects (the 27x scale-up of SEMCACHE ideas) are lost. No repo forks a warm compressor to A/B knobs. |

## 2. Repos (new to us, relevant first)

| repo | author | last push | what | our ideas? | size / result |
|---|---|---|---|---|---|
| [OleksandrDreval/cmix-neif-3.1](https://github.com/OleksandrDreval/cmix-neif-3.1) | Oleksandr Dreval | 2026-12-02 | neif-2.0 fork: weight codec (split-Dirichlet 4-way `.c5`), BITLSTM blob packing, dead-code pruning, PPMd RAM clamp, SEMCACHE demand-paged mmap, AVX2 `SemDotPm1` | none (SEMCACHE projection unchanged) | **S = 93,345,107** claimed (−43,849 B vs neif-2.0: comp9 −16,654, archive9 −27,195). Decompression of Iteration 9 **not verified** (CHANGES.md:12). 54.65 h compress. Lossy weight iterations 4-8 blew up to +22 MB and were reverted. |
| [DeanCooper777/HutterPrize2](https://github.com/DeanCooper777/HutterPrize2) | Dean W. Cooper (+Claude Code) | 2026-11-18 | neif-2.0 dev speed modes: packed 4-bit dense kernels, 3-process pipeline, verification decode, K=16 split eval, threaded speculative decoder (upper bound), `NEIF_ACT16` | fork-lab-adjacent | Official build byte-identical. ACT16 (16-bit activations on some matmuls) **−0.074% bits** on 3×1 MB windows at +2-8% time: **a model gain we did not have.** Packed 4-bit kernels −20-25% transformer time on a laptop, only 1-9% on EPYC 9654. |
| [DeanCooper777/HutterPrize](https://github.com/DeanCooper777/HutterPrize) | Dean W. Cooper | 2026-11-18 | cmix-T-dwc on fx2-cmix-T: transformer fine-tuned on the **mixed-prediction loss**, 16-bit activations at 4 matmul inputs, online output-layer adaptation, own CM exe packer | no | S = 99,395,679, never submitted |
| [mulmlord/hutter-prize-experiments](https://github.com/mulmlord/hutter-prize-experiments) | mulmlord | 2026-11-11 | training experiments on neif-1.0's transformer | proposes **random**-projection hash of state as a CM context (not learned), KDA state carry | T205 extra epochs −0.28% CE = −66 KB on 150 MiB. E303: 11 levels for q/k/mlp.down = weight file −175 KB, net ≈ −69 KB. Word-rate hierarchical transformer prototype, training step −48%. Rule of thumb: 1% CE ≈ 700 KB. |
| [kosza123/hutter-prize-filip-majchrzak](https://github.com/kosza123/hutter-prize-filip-majchrzak) | Filip Majchrzak | 2026-11-19 | neif-2.0 "compact footer" | no | S = 93,388,652 (−304 B), unverified |
| [GotthardtZ/cmix-neif-2.0-prep9](https://github.com/GotthardtZ/cmix-neif-2.0-prep9) | Zoltán Gotthardt | 2026-11-25 | neif-2.0 preprocessor extracted standalone | no | useful tool only |
| [RiceSouffle/Lookaside-LM](https://github.com/RiceSouffle/Lookaside-LM) | RiceSouffle | 2026-10 | 28M LM + kNN memory, careful gate study | threshold/gate (see §1) | perplexity study, not a compressor |
| [Tuafo/concordance](https://github.com/Tuafo/concordance) | Tuafo | 2026-11-25 | 13.7M byte LM + exact suffix-count "concordance" memory (orders 4-24), online | no | enwik8 test 1.084 bpb static / 1.023 adaptive |
| [sybaik1/fx2-cmix-transformer](https://github.com/sybaik1/fx2-cmix-transformer) | sybaik1 | 2026-12-03 | fx2-cmix-T tweak | no | S = 99,398,019 (irrelevant after neif) |
| [Giannstavr/hutter-sub100](https://github.com/Giannstavr/hutter-sub100) | Giannstavr | 2026-12-01 | plan: PPMd-entropy-gated depth, entropy-regularised QAT, cross-article carry + continuous neural cache (kNN-LM), MoE | plan only, no results | — |
| [fictorra-apps/cmix-fictorra1](https://github.com/fictorra-apps/cmix-fictorra1) | fictorra-apps | 2026-11-25 | "hutter prize entry": only LICENSE + a 9 MB `.rar` release, no README | unknown | not opened (untrusted archive) |
| [blucca/fx2-cmix-transformer-v1](https://github.com/blucca/fx2-cmix-transformer-v1) | Blucca/Codex | 2026-11-25 | research workbench on fx2-cmix-T (integer-coordinate QAT, causal priors) | no | — |
| [TheBee-3328/fx2-cmix-t-rework](https://github.com/TheBee-3328/fx2-cmix-t-rework) | Michael Chobot | 2026-11-25 | fx2-cmix-T fork with a fixed-slice benchmark | no | — |
| [libdense/densewiki](https://github.com/libdense/densewiki) | libdense | 2026-11-20 | neif-2.0 preprocessor + PPMd | no | 169.7 MB (description's 88.98M is ex-gf's number) |
| [lzhao03/hutterprize](https://github.com/lzhao03/hutterprize) | lzhao03 | 2026-12-03 | small byte-transformer experiments (PPM gate screens) | no | small-scale |
| [DavidCaastro/redukt](https://github.com/DavidCaastro/redukt) | DavidCaastro | 2026-12-05 | RWKV-7 + CM + AC (Rust) | no | — |
| [AVadhyanshverma/hutter-rs](https://github.com/AVadhyanshverma/hutter-rs) | — | 2026-12-03 | Rust CM + tiny transformer | no | — |
| [JEFF7712/autocompress](https://github.com/JEFF7712/autocompress), [gyori-andris/wikicompress](https://github.com/gyori-andris/wikicompress), [mrconter1/ai-solves-hutter](https://github.com/mrconter1/ai-solves-hutter) | various | 2026-06..10 | agent research loops on fx2-cmix / from scratch | no | ≥ 109 MB |
| [AlexMasmej/hutter-prize](https://github.com/AlexMasmej/hutter-prize), [TobiasPol/swarmdesk-hutter-swarm](https://github.com/TobiasPol/swarmdesk-hutter-swarm) | — | 2026-11 | third-party "bounty"/swarm sites | no | — |
| Others (non-contenders): IntrepidEnki/fx3-cmix-submission (S = 109,299,058), omakasekim/osmium (168.3M), SRKRZ23/edgezip (143.7M), infinityabundance/zentropy (182.9M), 403access/hutter-prize (design only), robtacconelli/Nacrith-GPU (SmolLM ensemble), ClaytonKnittel/enwik9 (Rust AC, no README) | | | | no | |

kNN-LM references checked: urvashik/knnlm, jxhe/efficient-knnlm (PCA keys), neulab/knn-transformers + retomaton
(pointer following ≈ neif's "follow 24 bytes"), tjunlp-lab/PCKMT (supervised compact keys), HAIV-Lab/NNLM,
frankxu2004/knnlm-why, GSYfate/knnlm-limits. Multiprobe LSH libraries (ekzhu/lsh etc.) are generic, with no LM use.

## 3. Details

### cmix-neif-3.1 (Dreval)
- Commit history 2026-11-06 .. 12-02 on top of neif-2.0 `35d1957`.
- All gains are size/packing, plus lossless weight-codec context mixing (`.c5` 3,744,629 → 3,727,161 B, ×2 = −34,936 B).
- BITLSTM `.rodata` −23,112 B, bit-exact. ELF −30 KB.
- Modelling is untouched: SEMCACHE only got demand-paged mmap + 4-row AVX2 `SemDotPm1`.
- −43,849 B is far below 1% (≈ 934 KB), so it is not a threat to the chain. Its codec/packing tricks are **stackable on our build** (GPL).

### DeanCooper777/HutterPrize2: what we can take
- `NEIF_ACT16=162 NEIF_ACT16_DNBITS=10 NEIF_ACT16_DNMIN=2`: 16-bit activations in some transformer matmuls.
  - −0.058 / −0.082 / −0.078% bits on 1 MB windows.
  - Scaled naively to 89.3 MB that is ≈ −66 KB, at 2-8% time. No full-stream number.
  - It is a model change: both compressor and decompressor need it.
- K=16 split evaluation: ≈ 8 h and ≈ $12 for a full-stream A/B on one cloud instance. It is cold-started, so it under-measures cache ideas.
- The 3-process pipeline gives identical bits at 2.7-3x for development runs. It can be combined with our fork lab.
- Speculative 2-thread decoder: about 1.1-1.2x realistic. Not useful under the single-core rule.

### Lookaside-LM gate finding (for the store/lookup thresholds)
- Signals: neighbour distance d1 and the distance spread/margin.
- The optimal blend weight is monotone in d1 and almost flat in model entropy.
- An entropy gate fitted by Adam ties a constant to 4 decimals.
- Implication for neif: if the readout weight / SSE input is driven mainly by transformer confidence, try conditioning it on smax and smax − s_2nd.

### Not found anywhere
- Learned (data-fitted) LSH hyperplanes or LDA for a retrieval cache inside any lossless compressor.
- Fork-at-warm-checkpoint knob A/B.
- Any new verified enwik9 result below neif-2.0. The only sub-93.39M claim is cmix-neif-3.1's unverified 93,345,107.

## 4. Queries run
Repos: hutter prize, hutter, enwik9, enwik8, enwik8 compression, cmix, cmix-neif, neif, neif 2.0, fx2-cmix, cmix transformer,
nncp, paq8, paq8px, paq8 enwik, lstm-compress, ts_zip, context mixing, context mixing transformer, kNN-LM, knnlm,
nearest neighbor language model, kNN-LM compression, knn language model lossless, LLM lossless compression,
neural compression enwik, transformer compression enwik9, semantic cache compression transformer, learned projection LSH,
learned hashing nearest neighbor, LDA projection, multiprobe LSH, multi-probe LSH, simhash knn cache, neural cache language
model, continuous cache language model, retrieval augmented compression, large text compression benchmark,
cluster-based knn-mt, CKMT.
Code: SemRng, kFlip semantic, semantic_cache.h, SEMCACHE, LDA projection knn cache, multiprobe simhash,
knn_cache compression, bitlstm reset, `fork(` in ex-girlfriend / HutterPrize2 / makimono / neif-3.1.
Web: CKMT paper; learned/supervised hashing for kNN-LM; LDA+LSH+kNN-LM; encode.su SEMCACHE; enwik9 Dec 2026 results.
Many "enwik8"/"paq8" hits were course projects or forks and were skipped.

---
# Papers scan, 2026-12-05 (Dec 2025 – Dec 2026, plus strong 2025)

Scope: web search over arXiv, OpenReview/NeurIPS/ICML/ACL listings and a DCC 2026 search (about 35 queries), plus abstract and HTML fetches of the most relevant papers.
Read-only. Already known and skipped: kNN-LM, efficient kNN-LM, CKMT, NNCP/ts_zip, LLMZip, Deletang 2023, cmix/paq8, Lookaside-LM, and everything in `refs/github_scan_2026-12-05.md` and `ideas.md`.
neif-2.0 facts used for relevance (README): a 16-layer d192 transformer with **12 KDA layers + 4 window layers**, value embeddings, attention residuals (Kimi 2603.15031) and value-residual-style tricks. **It is frozen while coding**; only the fast-weight head (blocks 12-15) learns online. BITLSTM is frozen, in 3 sets. There is a final mixer with a fixed-share Bayesian term, AdaGrad end stage and a 32-bit floor stage.

**Honesty notes**
- "EV" is my guess of S gain on the full run. Nothing below has been measured on neif.
- Several papers were read only at abstract level; the table marks them (abs).
- **No 2025-26 paper reports a result anywhere near cmix/neif on enwik9.** The 2026 "LLM compressors" are either GPU LLMs (Nacrith 0.939 bpb on enwik8 with a 135M model that likely saw enwik8) or far weaker online models (StateSMix about 2.1 bpb). Their value to us lies in components, not systems.
- The DCC 2026 program visible to search was image/video dominated. I found no DCC 2026 text/CM paper.

## 1. Ranked table (expected value for us = gain × feasibility under 1 core / 10 GB / determinism)

| # | idea (paper) | evidence in paper | our EV (guess) | test cost | rank note |
|---|---|---|---|---|---|
| 1 | **Rate-aware rounding of the transformer weights**: OBS rounding with a rate term, then entropy coding (CERWU, Conzelmann & Bamler, [2505.18758](https://arxiv.org/abs/2505.18758), May 2025, code [Conzel/cerwu](https://github.com/Conzel/cerwu)); EntQuant ([2601.22787](https://arxiv.org/abs/2601.22787), Jan 2026) | −20–40% bit rate vs NNCodec at equal accuracy (CV nets); EntQuant: SOTA (abs) | 50–200 KB of S (weights are 3.74 MB, counted ×2; mulmlord E303 already got net −69 KB from a cruder version) | offline: dump Fisher/Hessian (neif has it), rerun rounding with a rate penalty, re-code the container, short CE check; 1–3 days CPU, maybe a short QAT touch-up | **best ratio of EV to cost; no runtime cost** |
| 2 | **Index-recall bundle for SEMCACHE**: (a) random rotation / ITQ-balanced hyperplanes on the LDA key before SimHash; (b) cross-polytope LSH instead of hyperplanes (Andoni et al., [1509.02897](https://arxiv.org/abs/1509.02897), classic); (c) SOAR-style spilling, i.e. a second bucket chosen orthogonal to the first residual (Sun et al., [2404.00774](https://arxiv.org/abs/2404.00774), NeurIPS 2023) | cross-polytope multiprobe up to 10× faster than hyperplane LSH at equal recall (1.2× on SIFT); SOAR best speed/recall/memory on glove-100 | our offline gap: index misses ≈ 0.34 b/B in the readout proxy. Realistic share that reaches S: 20–100 KB | **offline in `lsh_recall.py` / `lsh_geom`**: half a day each variant; then a server fork | directly attacks the measured bottleneck |
| 3 | **RaBitQ-style candidate filter** (sketch replacement): random rotation + 1-bit codes + per-vector correction scalars, giving an unbiased inner-product estimate with error bound; Extended RaBitQ for 2–4 bit (Gao et al. [2405.12497](https://arxiv.org/abs/2405.12497) SIGMOD 2024; [2409.09913](https://arxiv.org/abs/2409.09913) SIGMOD 2025; SAQ [2509.12086](https://arxiv.org/abs/2509.12086)) | error ≈ O(2^-B/√D) on inner products; beats PQ/LVQ at equal memory (abs) | 10–50 KB (better pre-filter lets more of the 128 re-rank slots go to true neighbours), or time saved | offline: replace neif's sketch in the emulator, measure recall@32 after filter at equal bits; small/medium C++ change | pairs with #2 and Q6 |
| 4 | **ParetoQ quantizer / bit budget** (Liu et al. Meta, [2502.02631](https://arxiv.org/abs/2502.02631), NeurIPS 2025) | ternary, 2-bit and 3-bit tie on size-accuracy and usually beat 4-bit; best recipe ≈ 90% full precision + 10% QAT; SEQ grid for ≤ 2 bit | 50–200 KB (neif's own README admits the "bit budget was not compared") | GPU: redo Fisher-guided allocation with the ParetoQ grid and wider/lower-bit variants; pilot ≤ $50 | needs GPU gate; stacks with #1 |
| 5 | **Muon for any retrain** (T1/N1/N14). [2509.24406](https://arxiv.org/abs/2509.24406) (30–200M models) and the KDA sweep in [2607.07953](https://huggingface.co/papers/2607.07953) | Muon reaches AdamW's target loss with 48–52% of the compute; KDA + Muon had the lowest val loss at 350M (abs) | enabler: about half the GPU $ for T1 ("finish beehive training", est. $460, so maybe ≈ $230) | swap the optimizer in beehive's trainer; 1 pilot | makes T1 fit the budget gate |
| 6 | **Fill-dependent readout bandwidth** (Memory Mosaics v2, Zhang & Bottou, [2507.03285](https://arxiv.org/abs/2507.03285), Jul 2025): β = β1·n^α + β0, sharper kernel as the memory grows | no ablation of this piece in the paper | 5–30 KB | server fork A/B: semt as a function of ring fill (e.g. T(n) = T0·(n/n0)^-a), 2–3 values. Offline T does not transfer (LEDGER 11:46) | cheap knob; gain uncertain |
| 7 | **Online logit-bias head** on the transformer distribution (Nacrith, Tacconelli, [2602.19626](https://arxiv.org/abs/2602.19626), Feb 2026) | adaptive bias (one SGD step per token, lr 1e-3): −0.015 bpb (−1.2%) on 1 MB enwik8 over a frozen LLM, **without a CM mixer** | 0–30 KB (neif's mixers/SSE/fast-weight head absorb most of it) | small: a 256-wide bias per context class (e.g. order-1 or region) → corrected transformer logit as one more mixer input; 14 MB screen | cheap; probably mostly redundant |
| 8 | **Meta-learned init for online learning** (TTT-E2E, Tandon et al., [2512.23675](https://arxiv.org/abs/2512.23675), Dec 2025) | outer loop trains the init through the inner test-time next-token updates; at 3B/128K it turns the worst long-context line into the best (abs) | unknown, high variance: could make the fast-weight head (−71 KB now) worth several times more | big: GPU retrain with an unrolled fast-weight inner loop; pair with N1 | only if a retrain happens anyway |
| 9 | **Optimizer under drift for the online parts** (Adapt or Forget, [2605.04269](https://arxiv.org/abs/2605.04269), May 2026; plasticity: [2510.00304](https://arxiv.org/abs/2510.00304), [2402.18762](https://arxiv.org/abs/2402.18762)) | theory: under strong drift Adam's β1/β2 memory raises tracking error, SGD can win; LayerNorm + weight decay keep plasticity | 0–15 KB | small: fast-weight head and AdaGrad end stage. A/B (i) β1 = 0 / shorter β2, (ii) mild weight decay, (iii) optimizer-state reset at region switches | cheap knobs |
| 10 | **Neighbour-geometry gating** (kNN-Adapter [2302.10879](https://arxiv.org/abs/2302.10879); NEST [2405.19325](https://arxiv.org/abs/2405.19325); Biau et al. [2601.13744](https://arxiv.org/abs/2601.13744), Jan 2026, theory only) | learned token-wise λ from neighbour set > fixed λ (perplexity) | already queued as A2/Q11; small | (as queued) | no new info beyond Lookaside |

**Negative / informative results (they change priorities):**
- **Dynamic evaluation on KDA-type hybrids gains < 1%** (Saka, [2610.33025](https://arxiv.org/abs/2610.33025), Oct 2026). Softmax models gained 5–8%; hybrid Gated-DeltaNet models stayed under 1% at every lr, which the author attributes to the linear-attention layers already adapting. neif is 12/16 KDA. So **full online training of the transformer is a poor use of hours**, which fits ex-gf/neif's small fast-weight gains. Spend hours on retrieval instead.
- **Test-time steering wPoE** (Zhang et al., EMNLP Findings 2025, [2511.10660](https://arxiv.org/abs/2511.10660)) gives −0.01 to −0.08 pp on enwik9. The neif mixer already does far more. Skip.
- **StateSMix** ([2605.02904](https://arxiv.org/abs/2605.02904), Apr 2026) is an online Mamba (120K parameters) plus sparse n-gram logit bias: 2.12–2.16 bpb on 1–10 MB of enwik8. Nothing for us.
- **Llamazip** ([2511.17589](https://arxiv.org/abs/2511.17589)), **DualComp** ([2505.16256](https://arxiv.org/abs/2505.16256), 1.107 bpB on enwik9), **OmniZip** ([2602.22286](https://arxiv.org/abs/2602.22286)), **Diffuse to Compress** (DLM, [2608.11249](https://arxiv.org/abs/2608.11249), GPU), **chained lightweight predictors** ([2604.15472](https://arxiv.org/abs/2604.15472), GPU, ≈ PAC), **Micro-Diffusion** ([2603.08771](https://arxiv.org/abs/2603.08771), 1.75 bpb on enwik8) and **Frequency-Ordered Tokenization** ([2602.22958](https://arxiv.org/abs/2602.22958), LZ-family preprocessing): none is relevant at neif's level.
- **AIT Data Compression Challenge 2026** ([2606.17712](https://arxiv.org/abs/2606.17712)): 117 entries, 8 GB, decompressor ≤ 1 MB. One entry (G9-V1) uses sparse GLN neurons with hashed n-gram gating, i.e. PAQ mixing generalised. The leaderboard did not render ([aitdcc.github.io](https://aitdcc.github.io)). No numbers to compare. Possibly worth a later look at the binaries/source of the top text entries.
- **Determinism**: RepDL ([2510.09180](https://arxiv.org/abs/2510.09180), Oct 2025) and Schlögl et al. (NeurIPS 2023) confirm that the main cross-vendor risks are summation order and FMA. That is already on our checklist (integer kernels, no contraction). No new technique.
- **Architecture items already in neif**: value residual (ResFormer, ACL 2025, [2410.17897](https://arxiv.org/abs/2410.17897)), KDA (Kimi Linear [2510.26692](https://arxiv.org/abs/2510.26692)), attention residuals. Canon layers (Allen-Zhu, NeurIPS 2025, [2512.17351](https://arxiv.org/abs/2512.17351)) are short causal convolutions; KDA already has a short conv, and only the 4 window layers could gain. Retrain only.
- **Multi-byte / patching** for N10: BLT ([2412.09871](https://arxiv.org/abs/2412.09871), ACL 2025: up to 50% fewer inference FLOPs at equal quality) and H-Net ([2507.07955](https://arxiv.org/abs/2507.07955), ICLR 2026: byte H-Net beats a BPE transformer at matched compute). This is the literature backing for N10. It is a big change, with no small-model evidence.
- **Titans / ATLAS** ([2501.00663](https://arxiv.org/abs/2501.00663), NeurIPS 2025; [2505.23735](https://arxiv.org/abs/2505.23735)) are neural memories updated at test time. They are conceptually an alternative to SEMCACHE, need a retrain, and report no compression numbers. Low priority.
- **Streaming data-dependent quantization** ([2512.18335](https://arxiv.org/abs/2512.18335), Dec 2025, theory plus "beats baselines"). Relevant only if B1 (periodic LDA refit) is built: re-encode or tag key generations; the paper proves bounded-cost consistency.
- **Schedule-free** (ScheduleFree+, Defazio, [2605.19095](https://arxiv.org/abs/2605.19095); "Through the River", NeurIPS 2025) is for offline retrains only and is weaker than Muon for our use.

## 2. Details and concrete tests

### #1 Rate-aware weight rounding (CERWU / EntQuant)
- **Core**: per layer, minimise ‖WX − ŴX‖² + λ·R(Ŵ), where R is a quadratic estimate of the entropy-coded rate. OBS-style updates give locally exact solutions, and any grid works. EntQuant separates precision from storage: it optimises for low entropy and then uses ANS.
- **Why for us**: S counts the 3.74 MB container twice. neif trains with an MDL term and Fisher 2/3/4-bit allocation, but its **rounding** is not rate-aware. neif-3.1's lossless codec got −35 KB with no rounding change.
- **Test**:
  1. Take neif's dequantised weights and Fisher diagonals (training package).
  2. For λ in {small … large}, re-round with a rate penalty (start with a diagonal-Fisher proxy instead of full OBS) and code with neif's container.
  3. Measure Δbytes against ΔCE on a 1–3 MB stream window with the CPU engine.
- **Accept** if 2·Δcontainer + ΔCE·(stream) < 0. Cost: 1–3 days. Determinism is unaffected, because the weights are just different integers.

### #2 Index recall bundle
- (a) LDA output dims have very unequal variance, so SimHash bits on raw LDA coordinates are correlated or unbalanced. A random orthogonal rotation (or ITQ, Gong & Lazebnik 2011) before taking signs equalises them. This is free at run time if folded into W.
- (b) Cross-polytope: a rotation (FHT) followed by argmax |coord|. Each table gives one of 2d buckets per block, and multiprobe takes the next-largest coords. It is better than hyperplanes for angular distance in theory and in practice.
- (c) SOAR/spilling: insert each key in its primary bucket plus one "orthogonal-residual" secondary. This costs bucket RAM, which the 0.5 GiB freed by 64-dim LDA keys could pay for.
- **Test**: add each as a variant in `exp/n9dump/lsh_recall.py`, using the same 2k queries and db 25–29, and report recall@32 and readout at an equal candidate count (≈ 800). This takes half a day. Port only the winner to C++.

### #3 RaBitQ sketch
- neif filters candidates with a short sketch before the cosine re-rank of 128.
- RaBitQ replaces the sketch with 1 bit/dim of the rotated key plus two floats per vector (norm, ⟨o, ō⟩). The estimator is unbiased with a bound, so the filter can use a confidence threshold instead of a fixed count.
- Floats can be stored as int16 fixed point for determinism.
- **Test**: in the emulator, recall@32 after the filter at equal sketch bytes against neif's sketch.

### #4 ParetoQ
- **Finding**: at a fixed model *size in bits*, ternary/2/3-bit models beat 4-bit. Below 3 bits, QAT must "re-learn" rather than "compensate" (a transition between 2 and 3 bits). Spend about 10% of steps on QAT, and use the SEQ grid for ≤ 2 bit.
- **For us**: the bytes that matter are entropy-coded bytes (×2), which tilts further toward low bit.
- **Test** (GPU pilot): re-run neif's Fisher allocation allowing ternary/2-bit with the SEQ grid, plus one wider-but-lower-bit variant at equal container bytes, and compare stream CE. Gate on the $200 budget.

### #5 Muon
- 48–52% of AdamW compute to the target loss at 30–200M parameters (2509.24406).
- In the 350M linear-attention sweep, KDA + Muon gave the lowest final validation loss (2607.07953, abstract-level).
- This is the single biggest lever on the GPU cost of T1/N1/N14. Run a 1-epoch-equivalent pilot against beehive's AdamW curve before committing.

### #6 Fill-dependent bandwidth
- MM v2 uses β = β1·n^α + β0, with 0 < α < 1: the kernel gets sharper as the store grows. In neif, the effective n grows over the first ≈ 40 MB, which is exactly where SEMCACHE's gain ramps.
- **Test** as server forks: semt(n) = semt_end · max(1, (n_end/n))^a for a ∈ {0.1, 0.25}, judged at 20/30 MB.
- This is a cheap knob, but our offline-T lesson says the result must come from the server.

### #7 Online logit bias
- Nacrith: a 49k-dim log-space bias, one SGD step per token at lr 1e-3 in float64. Its gain sits on top of a frozen LLM, with no CM.
- **neif variant**: bias b[c][byte] for a small context c (region id or previous byte), int32 fixed point, updated with the transformer's own log-loss gradient. Feed the corrected log-odds of the top byte as an extra input to the layer-0 mixers.
- Expect mostly redundancy with the SSE/fast-weight head. Run a 14 MB screen only.

### #8 TTT-E2E
- **Core**: the outer loop optimises the loss *after* inner online next-token updates, so the initialisation is learned to be good at learning online.
- **neif analogue**: train the transformer (and the fast-weight head's init/lr) with the fast-weight inner loop unrolled over windows.
- This makes sense only inside a funded retrain (T1/N1). The KDA dynamic-eval result above caps expectations.

### #9 Optimizer under drift
- The fast-weight head and the AdaGrad end stage run for 50 h over shifting regions (metadata → prose → census → lists).
- Theory (2605.04269) says stale first moments hurt under drift. Plasticity papers say weight decay / normalisation keep learning alive.
- **Knob A/B on forks**: β1 → 0, a shorter AdaGrad horizon (decayed accumulator), and a reset at region switches.

## 3. Queries run (for reproducibility)
LLM lossless compression enwik8/enwik9 2025/2026; DCC 2026 program; test-time steering wPoE; online CM transformer CPU; kNN-LM learned keys / datastore compression 2025; kNN-LM adaptive λ / neighbour gating; dynamic evaluation 2025-26; schedule-free AdamW / TTT; Muon small models; Titans/ATLAS; TTT-E2E; streaming ANN; learned hashing vs SimHash; RaBitQ / Extended RaBitQ; cross-polytope / ITQ; SOAR; H-Net; BLT; value residual; Canon layers; Kimi Linear / KDA vs GDN; QAT entropy-coded weights / MDL; ParetoQ; GLN / AIT challenge; frequency-ordered tokenization; Wikipedia XML preprocessing; Memory Mosaics; deterministic inference (Thinking Machines blog, RepDL); plasticity / Adam under drift; context mixing second-order mixer (no 2025-26 paper found); xLSTM compression (none found).

---
# cmix-neif-3.1 size-claim check (2026-12-06)

Repo: OleksandrDreval/cmix-neif-3.1, HEAD `cc4f6137` (2026-12-02, "Iteration 9"). It is a plain repo, not a GitHub fork, with 11 commits on top of neif-2.0 `35d1957`. It has no releases. `comp9`/`archive9` are not published; only their sha256 prefixes are in the README.
Downloaded (untrusted data, nothing executed) to `refs/neif31/`: the `.c5` container, README.md, CHANGES.md, ERRORS.md, plus `src_data/*.txt` (their C++ weight decoder, np2_container.py, makefile, ppmd_page.h).

## 1. Breakdown of the claimed −43,849 B

Their table (README §"Verified ... summary", CHANGES.md) checks out arithmetically:
- archive9 = payload + .c5 + packed decompressor + 8 B.
- comp9 = packed compressor + .c5 + 86,497 B (the same constant in both versions).

| part | neif-2.0 | neif-3.1 | Δ in S |
|---|---:|---:|---:|
| `.c5` weight container (counts twice) | 3,744,629 | 3,727,161 | **−34,936** (2 × −17,468) |
| packed compressor (`cmix_orig`) | 211,438 | 212,252 | +814 |
| packed decompressor (`.decomp_bin`) | 183,885 | 184,902 | +1,017 |
| coded enwik9 payload | 85,417,870 | 85,407,126 | **−10,744** |
| **S** | 93,388,956 | 93,345,107 | **−43,849** |

- comp9 −16,654 = −17,468 + 814. archive9 −27,195 = −17,468 + 1,017 − 10,744.
- **The BITLSTM `.rodata` −23,112 B and ELF −30 KB yield nothing in S.** The packer's CM already compressed that data. Both packed binaries grew (+1,831 B total), because the new weight decoder and the guards cost more than the packing saved.
- The payload change of −10,744 B is not a designed gain; see §3. The modelling code is otherwise the same as 2.0.
- For reference, our lab comp9 (build 4984f535, flips) is 4,046,883 B. That is +4,319 B over the official neif-2.0 comp9 (4,042,564 B).

## 2. Weight container: is it lossless? Yes, verified independently

- File: 3,727,161 B, sha256 `40a782a4…c7a6ad`, FNV-1a-64 `0x9eadded350fbaf1a`. Both match their claim.
- Magic `FX2TFWP5` (NP2), 597 tensors, nA 583, lenA 3,727,137, K = 20,277. tailB = 0: stream B lives entirely inside the Lehmer-carried K bytes.
- **Our `np2_container.py` cannot read it.** It fails at the first tensor ("encoding 141 ... not a v5 encoding") because the coder models changed:
  - metadata role mixing;
  - 4-way mixing for the int4 magnitudes and signs;
  - a per-row "gbit" for rows on the {0, ±2, ±4, ±7} grid;
  - row-energy contexts for the row scales.
- Their repo ships the same `np2_container.py` byte for byte as ours. The new format exists only in C++ (`src/tf1/weights_io_compressed.cpp`), and their Python reader was not updated.
- **Independent port:** `refs/neif31_c5_decode.py` is a pure-Python transcription of their C++ `LoadId`, written by us and run with `python3 -I`; none of their code was executed. Results:
  - It decodes all 597 tensors and all 76 canonical names, and consumes stream B exactly (20,278/20,278 B). Decode takes 222 s.
  - **Raw stored order:** 293/597 tensors are byte-identical to ours.
  - **Canonical order:** `refs/neif31_canon_cmp.py` sorts every one of the 92 NP/NP2 groups by key rows, using our `np_groups(with_fw, kda)`. After that, **597/597 tensors are identical**. The canonical tensor sha256 is `178d907f…ff247da` for both sets.
- So the codec is lossless **up to the free hidden-unit order**. Their "597/597 bit-identical" is true only modulo permutation. The stored order necessarily differs, because the order carries a different stream B.

## 3. Where the −10,744 B payload change comes from (inference, not measured)

- The permutation differs in tensors of the NP2 KDA groups (`query_convolution.weight`, `dt_bias`, key/value dims, and so on). Per the format notes, a different order there "changes results only at the rounding level". So the transformer's outputs are **not** bit-identical to 2.0, and the payload moves by rounding noise.
- There is a second source of float-order changes under `-ffp-model=fast` (main build) in:
  - the AVX2 rewrites (`mixer_precond` column scaling, 4-row `SemDotPm1`);
  - the PGO/LTO rebuild.
- In both cases −10,744 B (0.013 %) is a side effect whose sign is not controlled. It is not a transferable gain.
- The PPMd RAM clamp (10 GiB → 8.75 GiB) does not change the bits. Per the 2.0 README, "the archive is the same for every pool size"; the clamp only affects speed.

## 4. Verification and eligibility

- **Decompression has not been verified.** CHANGES.md item 4 and README lines 10, 54, 68 and 191 all say "full archive9 decompression parity pending". Iteration 9 VmHWM has not been measured either. What they did check: round-trips on small files only (`empty.bin`, `prof_input/input`, `slice20.xml`), plus an `eval_ce` gate.
- **Time:**
  - Compression took 54.65 h on a `c2d-standard-4` (EPYC 7B13, `taskset -c 0`, no NVMe), with no Geekbench T measured on that machine.
  - neif-2.0's limit on the same CPU family was 70,000/1,284 = **54.52 h**. On a comparable T, compression is **over the limit by ~0.13 h**.
  - Decompression time is unknown. In 2.0 it was about the same as compression (49.3 h vs 49.18 h).
  - 3.1 is +11 % slower than 2.0's 49.18 h, probably because of the lower PPMd pool and paging without NVMe.
- **RAM:** the clamp is 8.75 GiB, which looks safe, but peak RSS has not been measured.
- **Determinism:** compressor and decompressor are separately built binaries (Nf/Nd) with `-ffp-model=fast` and new SIMD code. Without a full decode, compressor/decompressor bit-agreement is unproven. 2.0 had the same structure, but the new code has not been exercised end to end.
- Iterations 4–8 used lossy weights and blew the archive up by +22 MB before they reverted; that history is a reason to wait for an end-to-end decode.
- **Verdict on the claim:** the sizes are internally consistent. The −34,936 B container gain is real and lossless (independently verified). The S = 93,345,107 B claim is **unverified**: decompression has not been done and the time margin is negative on a 2.0-equivalent T.

## 5. Can it be stacked on our build?

- **The container codec: yes, about −33 KB net.**
  - Our lab build uses the identical neif-2.0 container: 3,744,629 B, the same tensors up to permutation (checked above).
  - We would need to port their C++ decoder into `src/tf1/weights_io_compressed.cpp`, in both programs, and swap in their `.c5`. Their decoder grows the packed code by part of the +1,831 B, so the expected net is roughly −33 KB.
  - Caveats:
    - the new unit order changes our payload at rounding level, by a few KB with unknown sign, so it needs a full-stream measurement;
    - it costs about 433 KiB of decoder RAM extra, which is negligible;
    - if we ever retrain or change weights (P1), we need an encoder. Theirs is C++ (`tf1_np_codec reenc-lossless`); our Python decoder port could be mirrored into an encoder.
- **BITLSTM packing and dead-code pruning:** no measurable S gain (packed size grew). Skip.
- **Payload −10,744 B:** not transferable (rounding noise).
- **License:** GPL-3.0, compatible.
- **Scale:** −43.8 KB is about 4.7 % of the 1 % threshold (about 934 KB). It does not threaten our chain margin.

Artifacts:
- `refs/neif31/` (downloaded data);
- `refs/neif31_c5_decode.py` (Python port of their NP2 decoder; `python3 -I ... <our np2_container.py> <our.c5> <their.c5> [out.pkl]`);
- `refs/neif31_canon_cmp.py` (canonical-order comparison).
