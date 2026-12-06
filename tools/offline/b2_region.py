#!/usr/bin/env python3
"""B2: one learned key W per text region vs one W for all.
Region proxy per record: markup density of the 256 stream bytes before it (chars of [|{}=*#<>&]),
two classes split at the median of the fit window. Variant "split": a cache partitioned by class, each
with its own LDA64 int8 W; variant "one": one W fitted on all, database = all records.
Scored per query (exact kNN readout, sim_keys.evaluate) and combined weighted by class size.
usage: b2_region.py dump stream fit0 fit1 db0 db1 q0 q1 nq"""
import sys
import numpy as np
import sim_keys as sk
from fit_w import lda

MB = 1_000_000
a = sys.argv
q, p1, pos, fl, nxt = sk.load(a[1], a[2])
f0, f1, d0, d1, q0, q1 = (float(x) for x in a[3:9])
nq = int(a[9])
s = np.fromfile(a[2], dtype=np.uint8)
mark = np.zeros(256, np.int32)
for c in b"|{}=*#<>&":
    mark[c] = 1
cm = np.concatenate([[0], np.cumsum(mark[s])])
lo = np.maximum(pos - 256, 0)
dens = (cm[pos] - cm[lo]) / np.maximum(pos - lo, 1)
rng = np.random.default_rng(1)
fsel = np.flatnonzero(((fl & 2) > 0) & (pos >= f0 * MB) & (pos < f1 * MB))
thr = np.median(dens[fsel])
cls = (dens > thr).astype(int)
print(f"markup density median {thr:.4f}", flush=True)


def fitW(idx):
    if len(idx) > 400_000:
        idx = np.sort(rng.choice(idx, 400_000, replace=False))
    W = lda(q[idx].astype(np.float64), nxt[idx], 64)
    return (np.rint(W * 127.0 / np.abs(W).max())).astype(np.float32)


Wall = fitW(fsel)
dsel = ((fl & 2) > 0) & (pos >= d0 * MB) & (pos < d1 * MB)
qall = np.flatnonzero(((fl & 1) > 0) & (pos >= q0 * MB) & (pos < q1 * MB))
qall = np.sort(rng.choice(qall, size=min(nq, qall.size), replace=False))
tot_one = tot_split = 0.0
for c in (0, 1):
    Wc = fitW(fsel[cls[fsel] == c])
    qi = qall[cls[qall] == c]
    Q, Qn, Qpos = q[qi].astype(np.float32), nxt[qi], pos[qi]
    D, Dn, Dpos = q[dsel].astype(np.float32), nxt[dsel], pos[dsel]
    one = sk.evaluate(f"class {c} one W, all db", lambda X: sk.int8_rows(X @ Wall.T), Q, Qn, Qpos, D, Dn, Dpos)
    dm = dsel & (cls == c)
    D, Dn, Dpos = q[dm].astype(np.float32), nxt[dm], pos[dm]
    spl = sk.evaluate(f"class {c} own W, own db", lambda X: sk.int8_rows(X @ Wc.T), Q, Qn, Qpos, D, Dn, Dpos)
    oneb = sk.evaluate(f"class {c} one W, own db", lambda X: sk.int8_rows(X @ Wall.T), Q, Qn, Qpos, D, Dn, Dpos)
    tot_one += one * len(qi); tot_split += spl * len(qi)
print(f"combined: one W {tot_one / len(qall):.4f} | split {tot_split / len(qall):.4f} bits/byte", flush=True)
