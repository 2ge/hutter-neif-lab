#!/usr/bin/env python3
"""s_max (top-1 cosine) distribution of base int4 key vs LDA64 int8 key, to map neif's similarity-class
thresholds kC1E3=833 / kC2E3=927 (tuned on the base key) to the LDA key by quantile.
usage: smax_dist.py dump stream W_header db0 db1 q0 q1 nq"""
import sys
import numpy as np
import sim_keys as sk
MB = 1_000_000
a = sys.argv
q, p1, pos, fl, nxt = sk.load(a[1], a[2])
W = np.array([[int(v) for v in l.strip().strip('{},').split(',')] for l in open(a[3]) if l.strip().startswith('{')], dtype=np.float32)
d0, d1, q0, q1 = (float(x) for x in a[4:8]); nq = int(a[8])
rng = np.random.default_rng(1)
dsel = ((fl & 2) > 0) & (pos >= d0 * MB) & (pos < d1 * MB)
qi = np.flatnonzero(((fl & 1) > 0) & (pos >= q0 * MB) & (pos < q1 * MB))
qi = np.sort(rng.choice(qi, size=min(nq, qi.size), replace=False))
Dpos, Qpos = pos[dsel], pos[qi]
P = sk.pm1_proj()
res = {}
for name, kf in (("base", lambda X: sk.int4_rows(sk.int8_rows(X @ P.T))), ("lda64i8", lambda X: sk.int8_rows(X @ W.T))):
    kd = np.concatenate([sk.cosnorm(kf(q[np.flatnonzero(dsel)[c:c + 300000]].astype(np.float32))).astype(np.float32)
                         for c in range(0, dsel.sum(), 300000)])
    kq = sk.cosnorm(kf(q[qi].astype(np.float32))).astype(np.float32)
    sm = []
    for i0 in range(0, len(kq), 64):
        S = kq[i0:i0 + 64] @ kd.T
        for b in range(S.shape[0]):
            lim = np.searchsorted(Dpos, Qpos[i0 + b] - sk.GAP, side="right")
            if lim >= 1:
                sm.append(S[b, :lim].max())
    res[name] = np.array(sm)
    del kd
    print(name, "s_max quantiles 10/25/50/75/90:", np.round(np.quantile(res[name], [.1, .25, .5, .75, .9]), 3), flush=True)
b, l = res["base"], res["lda64i8"]
for t in (0.833, 0.927):
    f = (b < t).mean()
    print(f"base threshold {t}: {f:.3f} of lookups below -> LDA equivalent {np.quantile(l, f):.3f}", flush=True)
