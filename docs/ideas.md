# Hutter Prize — ideas

Written 2026-12-03. Every "novelty" claim below was checked by grepping the source and writeups of the leading entries
(cmix-neif-2.0, cmix-neif-beehive, ex-girlfriend, cmix-views, cmix-wolf-2, fx2-cmix-T2, makimono, zmix writeup,
fx4/rata-cmix) in `ltcb/github/`. "Not found" means not found there; it does not prove nobody tried it privately.
All byte gains are guesses until measured.

---

## 1. Where the field really is

The official record (100,424,672, Ivanov, awarded 30 Sep 2026) is stale. Pending Hutter submissions, processed in
submission order, each needing 1% over the one before:

| entry | submitted | S = comp9 + archive9 | status |
|---|---|---:|---|
| zmix 1.0 (Byrne) | 14 Sep | 99,312,424 | pending |
| cmix-lex-transformer lexth11c (Patel) | 27 Sep | 99,313,750 | pending, but not 1% under zmix |
| cmix-neif 1.0 (Wölk) | 5 Oct | 95,914,051 | pending, eligible (LTCB 29 Nov: "Both 1.0 and 2.0 are valid") |
| cmix-neif-beehive (Malinovskii) | 23 Oct | 94,705,591 | pending |
| **cmix-neif 2.0 (Wölk)** | 30 Oct | **93,388,956** | pending; 49.2 h / 9.77 GiB on the Judging Assistant |

If that chain is accepted, **L = 93,388,956 and we need S < 92,454,000**. That is the real target.

Over the limits, and not eligible (but they show what works): ex-girlfriend 2.0 (archive 88.98M, 94 h, 24 GB),
cmix-views (90.5M, 58 h, 14 GB), makimono (95.8M, 63 h).

**Already done by others, so not our ideas any more:**
- **Pretrained transformer:** 4-bit weights; Fisher-guided 2/3/4-bit allocation per row; a weight-size (MDL) term in training.
- **Weight container:** entropy-coded, with bits-back on neuron permutations (Lehmer code); neurons sorted (t2).
- **SEMCACHE:** a kNN cache over transformer states (my earlier "idea 1").
- **Online fast weights:** on the transformer (ex-girlfriend), my earlier "idea 2". Over the time limit.
- **Dictionary derived from enwik9 inside comp9:** zmix (my earlier "idea 6").
- **Model add-ons:**
  - BITLSTM correction heads trained offline on traces
  - adaptive depth (my earlier "idea 7")
  - preconditioned mixers
- **Text transforms:**
  - census-page template transform
  - timestamp and revision-id algebra
  - precomputed unit conversions
  - a/an and title-repetition rules
- **Coding precision:** 32-bit "floor stage" probabilities; forced characters coded at zero cost.

Lesson: the obvious ideas are taken. What is left has to come from structure the others did not look at.

### Lessons from reading the cmix-neif-2.0 README in depth
- **Almost every item is worth KBs, not MBs.** Typical rows: −2 to −70 KB. The big ones are the pretrained transformer;
  SEMCACHE (−730 KB, 0.77%); BITLSTM (about −500 KB over 3 sets); and the census form plus its number coder (−129 KB without
  the transformer, more with it).
- **Gains combine sub-additively.** neif warns that its own table does not sum. Expect our estimates to shrink too.
- **Also already done:**
  - Herbster–Warmuth fixed-share Bayesian term in the final mixer
  - a "grammar automaton" that marks structurally fixed bits as free (about 89M bits)
  - ISBN check digits removed
  - repeated edit comments as references
  - the dictionary shipped as the first article
  - a fast-weight head from ex-girlfriend (−71 KB for +1–2 h)
- **Their "gate"** only withholds one 5 MB metadata region from the transformer. It is a coarse region switch, not a
  per-position mixture-aware loss, so **N1 stays new**.
- **SEMCACHE internals:**
  - Keys: last-layer 192-d state, mean-subtracted, then a **fixed random ±1 projection** to 128 dims, 4-bit.
  - Index: 16 LSH tables over a ring of 16.8M entries; 2.2 GB, about 5 h.
  - It stores where p(top byte) < 0.95 and looks up where < 0.99.
  - Gain grows over the first 40 MB, peaking at about −1.9 KB per MB of stream. That gives N9.
- **Infrastructure exists to reuse:**
  - Build variants dump the training rows (`training/tf/1_dump/trainmodes.patch`): PPMd priors, match channel, gate mask.
  - A BITLSTM trace replay trainer.
  - **Disk:** the training package is about 210 GB and the BITLSTM trace about 300 GB. This host has about 280 GB free.
- **Their own open items (§6):**
  - transformer size and quantization not re-tuned
  - SEMCACHE as a transformer input
  - 48-cell BITLSTM (about −11 KB)
  - larger attention windows (about −13 KB per +512)

  These are known to everyone, so they are not our edge.

---

## 2. The economics: what binds

S = L(comp9) + L(archive9). Anything that comp9 needs to *produce* the archive is paid twice.

- In neif-2.0 the transformer weights are 3,744,629 B: **7.5 MB of the 93.4 MB score.**
- **Time binds.** 49.2 h of the 54.5 h limit on the Judging Assistant machine (T = 1284).
- **RAM binds.** 9.77 of 10 GiB.
- **A bigger transformer does not pay.** Doubling it costs about +7.5 MB of S; a plausible 5% lower transformer loss buys maybe 3 MB of archive.
- **More time pays only modestly.** ex-girlfriend 2.0 spent about 2× the time and 2.4× the RAM for about 0.36 MB.

So the margins that matter are:
- **(a)** bits per *useful* weight;
- **(b)** where the transformer spends its capacity;
- **(c)** information we currently pay for that has a cheaper description.

A math note that kills a class of ideas: by the chain rule, H(A) + H(B|A) = H(B) + H(A|B). Reordering text *within* a
document gains nothing for an ideal predictor. It only helps through model imperfections, so it is low priority.
Reordering *between* documents helps through memory (match/SEMCACHE/transformer window), which is a different effect.

---

## 3. New ideas, ranked by expected value per effort

### N1. Train the transformer on the mixture's error, not on the text  ★★★
**Status:** Not found. neif feeds the PPMd distribution into the transformer and BITLSTM is trained on traces, but the
transformer's loss is plain next-byte cross-entropy, weighted equally everywhere.

**Math.** The coded length is CE of the *final mixture*, not of the transformer. For a fixed capacity budget, the
optimal transformer minimises E[−log m(x | t(·), c(·))], where c = the CM side (fixed, from traces) and m = the mixer.
Its gradient on the transformer logits is the transformer's own gradient, scaled by how much the mixer trusts it at
that position. Where CM already predicts a byte at 0.999 (markup, templates, repeats), the transformer's error costs
almost nothing, so its capacity is wasted there.

**Do:**
1. Dump per-byte CM-side predictions (the mixer input without the transformer: the 8 binary-path probabilities, or a
   top-k byte distribution) from one full neif-2.0 run, about 8–16 GB on disk.
2. Fine-tune the transformer with loss = CE(differentiable surrogate of the final mixer(transformer logits, CM probs)).
   Start with a learned per-context gated logit mix as the surrogate.

Same weight count, so no S cost. Expected: capacity moves to hard text, possibly a few % lower mixture loss on
text = 0.5–2 MB. Risk: the surrogate mixer differs from the real one; validate on a 100 MB run.

**Rules:** clean. Training data is enwik9 itself, which has precedent.

### N2. Interleaved multi-stream decoding → batched transformer  ★★☆
**Status:** Not found.

**Problem.** The decoder runs the transformer one byte at a time (GEMV). With about 8 MB of int8 weights that is bound by
L3 bandwidth. A batched GEMM reuses each weight across rows and would run several times faster on the same core.

**Trick.** Split the reordered article sequence into K contiguous segments. Code them **round-robin, one byte per segment
per step**, in a single arithmetic-coded stream:
- The transformer keeps K independent states.
- At each step all K next-byte contexts are known, so a K-row GEMM runs.
- CM models keep **per-segment history buffers** (contexts hash the right history) but **share all tables**.
- SEMCACHE and the match model are keyed per segment, with shared stores.

Loss: only K segment starts lose their transformer history, plus the CM loses cross-segment recency. Gain: transformer
wall time ÷ maybe 2–4. The freed hours go to things that cost time but no bytes:
- online fast weights (ex-girlfriend showed they help but blow the limit)
- larger attention windows (neif measured about −13 KB per +512 window at +5.5% time)
- deeper SEMCACHE search

Single thread, so it is within the single-core rule.

**Risk:** big engineering effort, and the value of time is modest (see §2). Do it only after N1 shows where the bottleneck is.

### N3. Forward-adaptive (rate-distortion-optimised) side decisions  ★★☆
**Status:** Not found. Every entry is purely backward-adaptive. The only side-information tricks are bits-back
permutations and order residuals.

**Math.** Video codecs win by having the encoder *try* modes and signal the best (RDO). CM text compressors never do.
For any knob θ that the decoder normally guesses online, the encoder knows the data. It can pick θ_b per block
b (article or 64 KB) from a small set and send the index with an adaptive model.

Net gain = Σ_b [len(b | θ_default) − min_θ len(b | θ)] − cost(indices).

**Keep it cheap for the encoder.** Only knobs in **small, late, cheaply re-runnable stages** qualify. The encoder snapshots
the state of those stages at the block start and replays the block K times from cached upstream outputs (RAM per block).
Candidate knobs:
- final-stage temperature / APM rate
- which BITLSTM weight set (neif has 3, chosen by region)
- SEMCACHE gate threshold
- adaptive-depth threshold (an encoder-optimal skip map also saves decoder time)

Side cost is about 1–2 bits per article before context modelling (243k articles ≈ 30–60 KB), so the gains must beat that.
Upside unknown; this is a new paradigm here, so worth a cheap probe.

### N4. Generalised template induction (census transform for every machine-written family)  ★★☆
**Status:** neif-2.0 hand-built the transform for census pages only. That cut those pages' coder stream from 79.1 MB
to 21.7 MB. No automatic generalisation was found.

**Do:**
1. Cluster articles by skeleton: replace digits/proper nouns with slots, then MinHash.
2. For clusters above a size threshold, multiple-sequence-align them into template + slot values + deviation text,
   the same form neif uses for census.

Candidates in a 2006 dump:
- bot-made geography stubs (non-US towns, French communes, etc.)
- year/date pages
- minor planets
- species stubs
- election/sports tables

Gain: depends entirely on how much such text exists. **First measure it**, which takes a day of scripting.

### N5. Bits-back on quantisation near-ties  ★☆☆
**Status:** neif uses bits-back for neuron *permutations* only.

**Math.** After QAT, many weights sit near a quantisation boundary. Choosing either of the two levels changes the loss by
< ε. Let the *data bits* choose (bits-back): the decoder reads the weight and recovers a bit for the stream. Per near-tie
the net gain is up to 1 bit minus the extra cost of coding a less-probable level. It applies to the archive copy only
(once), not to comp9. Use Fisher/Hessian diagonals (neif already computes them for bit allocation) to find ties.
Expected 30–100 KB. Cheap once the weight tool-chain exists.

### N6. Exact-symmetry canonicalisation of the weights  ★☆☆
**Status:** Not found (only permutations are used).

**Exact symmetries in this architecture:**
- **ReLU² MLP:** w_in,row ×α, w_out,col ×α⁻². One free scale per neuron.
- **Value/output basis change:** W_v→W_vB, W_o→B⁻¹W_o. Exact where no norm sits between them. With a single shared KV
  head, one B per attention layer.
- **RoPE pairs:** rotation per pair (if q/k norms allow).

**Use:** train in a canonical parametrisation (for example W_v with an identity block). The removed parameters never need
to be stored, at no loss of expressiveness. Alternatively, pick the free scale to minimise quantisation error.

Small here (about 30–60K parameters ≈ 15–30 KB ×2), but free. Bundle it with N5.

### N7. Entity–attribute memory  ★☆☆ (check novelty first)
A symbolic cache keyed by link target ([[X]]) holding the attribute strings seen next to it before: dates in
parentheses, nationality, population. It predicts them when X recurs. SEMCACHE catches some of this by state
similarity. neif has alias/sentence-intersect contexts, so read those before building. Zero bytes, some RAM.

### N8. Article order as a real optimisation problem  ★☆☆
Current orders come from heuristics (readalike, plus edits). Treat it as an asymmetric TSP whose edge weight is the
*measured* gain of putting B after A: run a cheap proxy compressor on candidate pairs from MinHash kNN, then solve with
LKH. Moderately known territory, so only after the above.

---

### N9. Learned retrieval keys for SEMCACHE  ★★☆
**Status:** Not found. neif's keys use a fixed random ±1 projection of the last-layer state. That keeps cosine similarity
of the *state*, but the state is not trained to make "same next byte" states close.

**Math.** Learn a projection P (192→128, int4, about 12 KB, counted ×2) with a contrastive / metric-learning loss on dumped
states. Positives are pairs whose following k bytes match; negatives are other states at unsure positions. Optimise the
quantity SEMCACHE actually uses: the log-probability of the true byte under the cosine-weighted kNN vote at temperature
0.02 (differentiable through soft top-k). Also learn the LSH hyperplanes (or use P's top directions) so that bucket
collisions follow the learned metric.

Cheap: no transformer retrain, a small CPU/GPU job on a states dump, and only about 24 KB of S. If it lifts SEMCACHE by
10–30%, that is 70–200 KB. A good first ML experiment because it is self-contained.

**Evidence from ex-girlfriend 2.0** (README v2.0, read 2026-12-03). Their screens found SEMCACHE **"limited by search effort
rather than by storage"**:
- **More search effort helped:**
  - wider buckets, 15 probed buckets instead of 3, and a 512-candidate re-rank: −5.6 KB per 50 MB
  - a second cache keyed on **layer 12**: −5.3 KB, because "the middle of the network finds different neighbours"
  - a third cache that is the same key with a different random seed: −0.5 KB; more hash tables means more recall
- **They paid for it with brute force:** +6 GB per extra cache and about 2× the time, so it is not eligible.

All of this says recall, at a fixed memory and time budget, is the bottleneck. Learned keys and learned hashing attack
exactly that, and stay inside the limits:
- **(a)** A learned projection over the *concatenation* of layer-12 and layer-16 states gives one cache that gets both
  views, with no second 6 GB cache.
- **(b)** Learned hash hyperplanes (or product quantisation) raise recall per probe, so 3 probes behave like 15.
- **(c)** Shorter learned keys (for example 64 dims × 4 bit = 32 B instead of 64 B) mean twice the entries in the same RAM.

**Follow-up:** add an auxiliary retrieval loss to transformer training, so its own states become better keys. That
needs a transformer retrain, so pair it with N1.

**Addendum (2026-12-04): zero-storage variant N9-online.** Compute the projection *at run time* from data already coded,
the way neif already freezes its key mean after kCen = 2^20 lookups:
- At that point, also solve LDA, with the next byte as the class (generalised eigenproblem Sw⁻¹Sb, 192×192).
  Alternatively use whitened PCA.
- Use the top-d directions as the projection.
- Cost: 0 stored bytes, so nothing to pay ×2, and a one-off eigen solve.
- It stays deterministic if the solver is plain IEEE double code with no contraction: a Jacobi sweep in a fixed order.

**Trade memory for search.** If a 64-dim LDA key is as good as the 128-dim random key, the key ring halves: 1 GiB down to
0.5 GiB. The freed 0.5 GiB can buy the wider search that ex-girlfriend showed pays (kM, kFlip, kPre), while staying
under the 10 GB limit. First check offline with `exp/n9dump/sim_keys.py` on a dump of the 100 MB screen.

### Free or cheap adoptions from ex-girlfriend 2.0 (not our ideas; credit them)
- **Don't reset BITLSTM's state every 1,024 bits**; reset only at weight-set switches. −1.2 KB per 50 MB at no
  measurable cost. Extra for us: also *train* BITLSTM with long/no resets, so training matches use. Their weights were
  trained with resets and still gained.
- **Fast weights on blocks 4–15** (−2.4 KB per 50 MB) cost about 3 h. Fits only if we free time elsewhere (N2).
- **Their method is worth copying:**
  - research knobs read from environment variables, frozen into constants by `EntryApply()`
  - encoder-only screens on the first 50 MB of the coder stream, with a noise floor of about ±200 B
  - caveat: caches under-read on short screens because they gain as they fill

  Scale check: their whole 2.0 was −378 KB of payload for 2.4× RAM and 2× time. Brute force is used up; quality per unit
  of compute is the lever.

## 4. Ideas rejected, with reason (so we don't revisit)

- **Multi-core.** The main prize page says "single CPU core", and the Judging Assistant runs in a 1-CPU container.
  Not worth the eligibility risk.
- **Training the weights inside comp9 so they are stored once.** It needs about 1000× the CPU budget. Dead.
- **Storing comp9's weights conditional on enwik9 (L(W|enwik9)).** The same compute wall. Only embeddings are cheaply
  predictable, which is negligible.
- **A bigger transformer.** It costs about 2× its bytes; see §2.
- **Probability-precision leaks.** Already handled: 32-bit floor stage, forced characters.
- **Reordering text inside an article.** The chain rule says no gain for an ideal model.
- **ISA dispatch (AVX-512/VNNI on Intel).** The judge's machine is AMD Zen 3 without AVX-512.
- **Pretraining on non-enwik9 data.** It would only hurt, and it invites "spirit of the contest" objections.

---

## 5. Eligibility checklist (apply to every candidate build)

- **The target:** S = comp9 + archive9 + length of command-line arguments. comp9 must run with no arguments
  (neif: comp9.args = 0 B).
- **Must pass the Judging Assistant** (github.com/jabowery/HutterPrizeJudgingAssistant): source-only build, 1-CPU
  container, 16 GiB machine, T measured by Geekbench 5.5.1. The limit is 70000/T per program (T = 1284 → 54.5 h).
  Aim for ≤ 50 h to have a margin.
- **Memory and disk:**
  - peak RSS ≤ 10 GB over the **whole process tree**
  - temporary disk ≤ 100 GB
  - static linking (no glibc-version surprises)
- **Determinism:**
  - bit-identical on Intel and AMD: `-mrecip=none`, no FMA contraction differences, integer kernels
  - AVX2 maximum
  - test compressing on one vendor and decompressing on the other
- **Licence:** neif-2.0, beehive and ex-girlfriend are all GPL-3, so our entry is GPL-3. Attribute the lineage the way
  neif's NOTICE.md does.
- **Documentation:** a write-up of the ideas, build instructions, and download links.
- **Submission order:** we are measured against L at our turn in the queue. Our own new record within 30 days withdraws
  our previous one. Each step needs ≥ 1%. There is a 30-day public comment period.
- **Spirit of the contest:** no hidden outside information; everything is derived from enwik9 or written by hand.

### Correction (2026-12-04): N5/N6 partly done in neif-2.0
README §4.3, "Container": neif-2.0 already codes "the order of interchangeable groups of neurons ... into the choice of their permutation (bits-back)", which is the permutation half of N6. What remains new: the continuous symmetries (V/O and ReLU² scale) and N5 (bits-back on quantisation near-ties). Expect the low end of 30–100 KB, or less.

## 6. Extended idea list (2026-12-04): everything that might help
Status keys: 🔎 = novelty not checked yet · ✅new = checked new · ♻ = exists elsewhere (credit) · each with gain estimate, cost, and eligibility risk.

### Model / prediction (where MB can come from)
- **N10 Multi-byte transformer** 🔎. Today the transformer runs once per stream byte. Predict a 2–4-byte token per step and turn the token distribution into exact bit probabilities for the mixer, by summing over the tokens consistent with the bytes coded so far (a trie over the vocabulary). Fewer steps → a 2–4× larger model in the same time, or the time freed. Gain: unknown, possibly MB. Cost: big (new engine plus GPU training). Risk: the time limit. Exactness is solvable (deterministic sums).
- **N12 Better mixer** 🔎. Second-order / natural-gradient / Adam-style online mixer updates, or exact Bayesian switching mixtures for the final stages. Gain 0.1–0.5%? Cost: CPU only, medium. Risk: time.
- **N14 Re-size the transformer for this stream** 🔎 (neif README §4.3 admits it: "size and quantization taken over from beehive … not optimal … no width, depth or bit budget compared"). Sweep width/depth/bit budget on a short training run. Gain: unknown, maybe 100s of KB. Cost: GPU (pilot fits the low-budget gate).
- **N23 Structure-aware mixer contexts** 🔎. Select mixer weight sets by page region (infobox, table, prose, references, category/interwiki block, list). Gain: small–medium. Cost: CPU, small. Check whether neif already does it.
- **N24 Templates inside articles** 🔎. The N4 idea for in-article structures: `{{cite web|…}}`, infobox fields, table rows, i.e. field-aware models ("which field comes next, its value type"). Gain: unknown. Cost: CPU, medium.
- **N25 Number/date models in text** 🔎. Years, dates, quantities in prose (the census number coder covers only census). Gain: small–medium.
- **N21 Cheap SSE/APM contexts** 🔎. E.g. transformer confidence × SEMCACHE agreement × match length. Gain: small, cheap.

### Speed (time saved → spend on proven model gains)
- **N11a speed1**: a prefetch pass in ContextMap3/4::mix (built; bit-identical).
- **N11b** Prefetch the pending-bit-history writes at bpos 0 (rare collisions can change bits → needs a size check).
- **N11c** Refresh the PGO profile (neif's build has 54 stale-profile warnings).
- **N11d** Memory layout: co-locate a context's slots; smaller slots for low-order contexts.
- **N11e** Dynamic model skipping when the prediction is near certain (it changes bits → a trade-off; measure bits vs time).
- **N26 Spend the freed time** on known gains: a larger attention window (neif: about −13 KB per +512 at +5.5% time), more fast-weight blocks (ex-girlfriend: −2.4 KB/50 MB for ~3 h), a 48-cell BITLSTM (about −11 KB).

### Side information / coding tricks
- N3 forward-adaptive side decisions, N5 bits-back on near-ties, N6 continuous weight symmetries (the permutation part is ♻ neif), N8 article order as asymmetric TSP (all in §3).

### Engineering that speeds up the search itself
- Curve logging + early stopping (built), cached preprocessing (todo), two runs in parallel.
- **N27 Smaller/pruned PPMd** (from the graveyard: Neel49 measured a pruned 1.3 GB PPMd −0.30% better than 14 GB). neif-2.0 uses a 14,000 MiB sparse page file. Freed RAM/time → other models. Check neif's PPMd role first.
- **N28 SEMCACHE as a transformer input** (named by the neif-2.0 authors, README:1193, untried). Needs a retrain → GPU gate.

## 7. Similar-but-different ideas from the pending entries (2026-12-04, source: refs/pending_deltas.md)

Lesson of the chain: **bytes come from transformer CE (≈1:1 into S), stream transforms (bytes AND hours), and hours spent on retrieval (SEMCACHE ≈145 KB/h)**. Hand-tuned CM items give 2–70 KB each. We need ≈0.93 MB.

- **T1 Finish beehive's under-training** ★★★ (GPU). Phase 1 was stopped at e930 of 2,000 with the eval still falling (1.2688 @900 → 1.2443 @1300 ≈ −1.68 MB CE, before the QAT gap). neif-2.0 only fine-tuned from e930 on its own stream ("almost no gain" from more bf16 epochs *in fine-tuning*, which is a different claim). Cost from beehive training/README.md:85 (4× RTX 5090: 6 min/bf16 epoch, 22 min/QAT, 32 min/fp32): +400 bf16 epochs ≈ 160 GPU-h; QAT 64 ≈ 94 GPU-h; re-fine-tune on the neif-2.0 stream (600+96+16 ep) ≈ 415 GPU-h → **≈ 670 GPU-h ≈ $460 at $0.69/h** (over the $200 gate). Cheaper variants: skip the re-fine-tune (train phase 1 directly on the neif-2.0 stream), or fewer epochs. **Blocker:** the bf16 checkpoint (e930/e1344) is not on disk; the shipped weights are quantized. Check whether the beehive training package publishes it. Needs the user's approval for GPU money.
- **T2 Partial windows (Patel's unfinished plan)** ★★☆: "the deepest vanilla-attention layer carries essentially the whole window gain; (1,1,2) keeps 52% of it for one third of the cost" (LX:167-169). Applied to neif-2.0: W=2048 on the deepest layer only, W=1536 elsewhere → buys hours, or a 2560/3072 window on the deepest layer for ~the cost of +512 everywhere. Needs fine-tuning (GPU, smaller).
- **T3 Buy hours, then spend them on retrieval** ★★☆ (CPU only): every hour freed is worth ≈145 KB if SEMCACHE-like retrieval can be scaled (ex-gf 2.0: retrieval is search-limited, not storage-limited; caches pay more as they fill). Hour sources: speed1 prefetch (N11a), zmix-style deletion of CM slots the transformer made redundant (ZA:107-114, "available, deliberately not taken"), N4 transforms. Spend: more LSH tables / probes, a lower p(top) threshold than 0.99, a bigger ring within 10 GB, N9 learned projection.
- **T4 N4 generalised template transform** ★★☆ (CPU): census alone gave −273 KB and −4.4 h. Our measurement: 133,041 template-dominated articles = 175.7 MB (census + redirects to be excluded; pending). Next family candidates: US places (912 articles, 2.84 MB), stubs (13,044 / 5.31 MB).
- **T5 Retrieval beyond the transformer's view** ★☆☆: zmix: "a substantial part of the file's cost lies outside the span it can see". SEMCACHE keys are transformer states; a second key space (e.g. article-level: same-template sibling article's corresponding byte) is a different index of the same kind. Overlaps N4/N24.
- **T6 Authors' open items, small**: lower-case link context (+9.3% tokens, N1:1291), links to longer titles (N1:1292), stale transformer output after alias rows (N1:1290), 48-cell BITLSTM ≈ −11 KB. Each is ≤ tens of KB: bulk only.

## 8. From the papers scan (2026-12-05, refs/papers_scan_2026-12-05.md) and our derived ideas

Ideas from recent papers (EV = guess, none measured on neif):
- **P1 Rate-aware weight rounding** ★★★ (CERWU 2505.18758, code Conzel/cerwu; EntQuant 2601.22787). Re-round the shipped transformer weights with a coded-size term, re-code the container; check CE on short windows. EV −50..−200 KB, offline, no runtime/determinism cost. Prep: map the weights container format (weights-*.c5) + neif's quantizer/Fisher data.
- **P2 SEMCACHE index-recall bundle** ★★★ (ITQ / random rotation before SimHash; cross-polytope LSH 1509.02897; SOAR 2nd-bucket insert, NeurIPS 2023). Target: measured ~0.34 b/B lost to index misses. EV −20..−100 KB. Test: lsh_recall.py variants -> server fork.
- **P3 RaBitQ candidate filter** ★★☆ (SIGMOD 2024/25; SAQ 2509.12086) instead of the 96-bit sketch. EV −10..−50 KB or same recall faster.
- **P4 ParetoQ bit budget** ★★☆ (2502.02631): 2/3-bit ≈ ternary > 4-bit at equal size. GPU pilot ≤ $50 → user OK needed.
- **P5 Muon for any retrain** (enabler, ~half compute) for T1/N1/N14.
- **P6 Fill-dependent readout sharpness** ★☆☆ (Memory Mosaics v2 2507.03285): T shrinks as ring fills. Server forks only (offline T doesn't transfer).
- **P7 Online logit-bias head** ☆ (Nacrith 2602.19626) — likely redundant with SSE.
- **P8 Meta-learned init (TTT-E2E 2512.23675)** — only inside a funded retrain.
- Lesson: dynamic evaluation on KDA hybrids < 1% (2610.33025) → spend hours on retrieval, not online transformer training.

Derived from GitHub finds (2026-12-05, refs/github_scan_2026-12-05.md): A1 per-class readout T (offline −0.013, deprioritized), A2 neighbour-vote features as mixer/SSE inputs, B1 online LDA refit (novel), B2 W per region (❌ dropped: 3.236 vs 3.143), C1/C2 compressible weights / CM weight coder (overlaps P1), D1 selective precision, D2 logit calibration, E1 window→full predictor.
