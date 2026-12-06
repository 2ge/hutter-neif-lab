# Lessons (mostly from our own mistakes)

1. **Offline proxies lie for cache changes.** The kNN readout bits/byte on a dump of SEMCACHE keys said:
   - N9 (learned key) −0.08 to −0.14 b/B: real compression was +122 B at 20 MB.
   - 30 slots per bucket −0.095 b/B: real compression was −15 B (16-byte slots) and +125 B (8-byte slots).
   - optimal temperature ≈ 3× neif's: real compression was +127 B and +243 B for temperature 30.

   The cache output goes through a mixer and two SSE/end stages, and they adapt to whatever the cache emits. Use offline studies only to rule ideas out, never to rule them in.
2. **Knob gains shrink with depth.** Threshold knobs that looked like −36 B at 20 MB were −4 to −6 B at 30 and 40 MB. Measure at two depths at least.
3. **Know your binary.** Our "6 flips" long runs ran with an older build whose flip cap was 3, so the knob was silently clamped and the runs equalled the main run exactly. Name the binary and the knob range in every plan.
4. **Screen length ≥ last window end.** One wave ran its parent to 22 MB with windows ending at 24 MB, and the children died at 22 MB.
5. **A "done" check must see every process.** Our batch script waited for the main process name only, while waves and long runs show as `memfd:cmix`. The batch was marked DONE early and the rented server was cancelled with work still running.
6. **Plan RAM per checkpoint.** At the 40 MB checkpoint, 8 children on top of other runs left 5 GB free. We had to kill known losers.
7. **Sparse files explode when copied.** rsync without `--sparse` / `--exclude 'fd*'` turned each 14.7 GB sparse page file into a dense one, and 233 GB of disk went in hours.
8. **Never `pkill -f`/`pgrep -f` with a pattern that appears in your own shell's command line.** Over ssh we killed our own control shell twice that way.
9. **Credit and novelty.** Before calling an idea new, read the other pending entries. Both of our working changes were already in ex-girlfriend 2.0.
