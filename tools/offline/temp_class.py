#!/usr/bin/env python3
"""A1: does a readout temperature per match class beat one global T?
Collects the K best neighbours (cosine) per query once; classes by s_max, margin (top1 - top2) and the
number of the K neighbours that share the top-1 byte. T per class is fitted on the first half of the
queries (grid), scored on the second half; compared with the best single T fitted the same way.
usage: temp_class.py dump stream W_header db0 db1 q0 q1 nq"""
import sys
import numpy as np
import sim_keys as sk

MB = 1_000_000
a = sys.argv
q, p1, pos, fl, nxt = sk.load(a[1], a[2])
W = np.array([[int(v) for v in l.strip().strip('{},').split(',')] for l in open(a[3]) if l.strip().startswith('{')],
             dtype=np.float32)
d0, d1, q0, q1 = (float(x) for x in a[4:8])
nq = int(a[8])
rng = np.random.default_rng(1)
dsel = ((fl & 2) > 0) & (pos >= d0 * MB) & (pos < d1 * MB)
qi = np.flatnonzero(((fl & 1) > 0) & (pos >= q0 * MB) & (pos < q1 * MB))
qi = np.sort(rng.choice(qi, size=min(nq, qi.size), replace=False))
D, Dn, Dpos = q[dsel].astype(np.float32), nxt[dsel], pos[dsel]
Q, Qn, Qpos = q[qi].astype(np.float32), nxt[qi], pos[qi]
P = sk.pm1_proj()
K = 32
TG = np.array([0.006, 0.008, 0.010, 0.013, 0.016, 0.020, 0.025, 0.032, 0.040, 0.050, 0.065, 0.080, 0.100])


def topk(kf):
    kd = sk.cosnorm(kf(D)).astype(np.float32)
    kq = sk.cosnorm(kf(Q)).astype(np.float32)
    S_, B_, T_ = [], [], []
    for i0 in range(0, len(kq), 256):
        S = kq[i0:i0 + 256] @ kd.T
        for b in range(S.shape[0]):
            lim = np.searchsorted(Dpos, Qpos[i0 + b] - sk.GAP, side="right")
            if lim < K:
                continue
            row = S[b, :lim]
            idx = np.argpartition(-row, K - 1)[:K]
            o = np.argsort(-row[idx])
            S_.append(row[idx][o]); B_.append(Dn[idx][o]); T_.append(Qn[i0 + b])
    return np.array(S_), np.array(B_), np.array(T_)


def loss(S, B, T, temp):   # bits per query for temperature array temp (per query)
    w = np.exp((S - S[:, :1]) / temp[:, None])
    hit = (w * (B == T[:, None])).sum(1)
    return -np.log2((hit + 0.01) / (w.sum(1) + 0.01 * 256))


for name, kf in (("base", lambda X: sk.int4_rows(sk.int8_rows(X @ P.T))), ("lda64i8", lambda X: sk.int8_rows(X @ W.T))):
    S, B, T = topk(kf)
    n = len(S); h = n // 2
    smax, marg = S[:, 0], S[:, 0] - S[:, 1]
    agree = (B == B[:, :1]).sum(1)
    # class edges from the fit half (quantiles)
    e1 = np.quantile(smax[:h], [0.25, 0.5, 0.75]); e2 = np.quantile(marg[:h], [0.5]); e3 = np.array([4, 12])
    cls = np.digitize(smax, e1) * 6 + np.digitize(marg, e2) * 3 + np.digitize(agree, e3)
    # global T
    gl = [loss(S[:h], B[:h], T[:h], np.full(h, t)).mean() for t in TG]
    tg = TG[int(np.argmin(gl))]
    base_test = loss(S[h:], B[h:], T[h:], np.full(n - h, tg)).mean()
    tc = np.full(n, tg)
    for c in np.unique(cls):
        m = cls[:h] == c
        if m.sum() < 30:
            continue
        l = [loss(S[:h][m], B[:h][m], T[:h][m], np.full(m.sum(), t)).mean() for t in TG]
        tc[cls == c] = TG[int(np.argmin(l))]
    cls_test = loss(S[h:], B[h:], T[h:], tc[h:]).mean()
    print(f"{name:8s} n={n - h} globalT={tg:.3f} bits/byte={base_test:.4f} | perclassT bits/byte={cls_test:.4f} "
          f"(delta {cls_test - base_test:+.4f}); classes {len(np.unique(cls))}", flush=True)
    for c in np.unique(cls):
        m = cls == c
        print(f"   class {c:2d} n={m.sum():5d} T={tc[m][0]:.3f}", flush=True)
