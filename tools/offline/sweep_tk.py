#!/usr/bin/env python3
"""N9: sweep the readout temperature T and neighbour count K for the LDA64 int8 key vs the base key.
usage: sweep_tk.py dump stream W_header db0 db1 q0 q1 nq"""
import sys, re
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
D, Dn, Dpos = q[dsel].astype(np.float32), nxt[dsel], pos[dsel]
Q, Qn, Qpos = q[qi].astype(np.float32), nxt[qi], pos[qi]
P = sk.pm1_proj()
base = lambda X: sk.int4_rows(sk.int8_rows(X @ P.T))
lda = lambda X: sk.int8_rows(X @ W.T)
for K in (16, 32, 64):
    for T in (0.010, 0.015, 0.020, 0.030, 0.045):
        sk.K, sk.T = K, T
        for nm, f in (("base", base), ("lda64i8", lda)):
            sk.evaluate(f"{nm} K={K} T={T:.3f}", f, Q, Qn, Qpos, D, Dn, Dpos)
