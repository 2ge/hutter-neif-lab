#!/usr/bin/env python3
"""N9 Q2: does SEMCACHE's SimHash lookup find the neighbours of a key?
Emulates the index: kL tables of kB-bit SimHash (+-1 hyperplanes on the int8 key), per table the own
bucket and `flips` buckets with the least certain bits flipped, buckets keep the kM newest entries.
Per key variant and flip count: recall of the exact top-K (cosine) among the candidates, mean candidates,
and the kNN readout bits/byte when only the candidates are ranked (cosine, no sketch stage).
usage: lsh_recall.py dump stream W_header db0 db1 q0 q1 nq keys(base,lda64i8)"""
import sys
import numpy as np
import sim_keys as sk

MB = 1_000_000
kL, kB, kM = 16, 18, 15
import os
kL, kB, kM = (int(x) for x in os.environ.get('LSH_GEOM', '16,18,15').split(','))
VAR = os.environ.get('LSH_VAR', 'none')
SK = int(os.environ.get('LSH_SK', '0'))       # sketch bits (0 = rank all candidates by cosine)
PRE = int(os.environ.get('LSH_PRE', '128'))   # candidates kept by sketch distance before the cosine re-rank
FLIPS = [int(x) for x in os.environ.get('LSH_FLIPS', '3,4,6').split(',')]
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
keys = {
    "base": lambda X: sk.int8_rows(X @ P.T),       # ck of the current code (int8, 128 dims)
    "lda64i8": lambda X: sk.int8_rows(X @ W.T),    # ck of exp/n9 (int8, 64 dims)
}
for name, kf in [(k, v) for k, v in keys.items() if k in sys.argv[9].split(",")]:
    kd, kq = kf(D), kf(Q)
    dim = kd.shape[1]
    H = np.random.default_rng(7).choice([-1.0, 1.0], size=(kL * kB, dim)).astype(np.float32)
    if VAR == 'balance':   # P2a: hash on per-dim unit-variance key (balanced bits), rerank unchanged
        sd = kd.astype(np.float32).std(0) + 1e-6
        H = H / sd[None, :]
    elif VAR == 'rot':     # P2a': random orthogonal rotation before +-1 hyperplanes
        Qr, _ = np.linalg.qr(np.random.default_rng(11).standard_normal((dim, dim)))
        H = (H @ Qr.T).astype(np.float32)
    bw = (1 << np.arange(kB - 1, -1, -1)).astype(np.int64)
    # database hashes and per-table bucket index (entries newest last within a bucket after stable sort)
    hd = np.empty((len(kd), kL), np.int64)   # (n, kL), in chunks (the bool->int64 cube is 4.8 GB at once)
    for c0 in range(0, len(kd), 200_000):
        hd[c0:c0 + 200_000] = ((kd[c0:c0 + 200_000] @ H.T) > 0).reshape(-1, kL, kB).astype(np.int64) @ bw
    if VAR == 'soar':      # P2c: each entry also stored in the bucket with its least certain bit flipped (2x bucket RAM)
        idx2 = np.empty((len(kd), kL), np.int64)
        for c0 in range(0, len(kd), 200_000):
            dd = (kd[c0:c0 + 200_000] @ H.T).reshape(-1, kL, kB)
            j = np.abs(dd).argmin(2)
            idx2[c0:c0 + 200_000] = hd[c0:c0 + 200_000] ^ (1 << (kB - 1 - j))
        ids_all = np.concatenate([np.arange(len(kd)), np.arange(len(kd))])
        hd = np.concatenate([hd, idx2])
    else:
        ids_all = np.arange(len(kd))
    order = [np.argsort(hd[:, t], kind="stable") for t in range(kL)]
    sorted_h = [hd[order[t], t] for t in range(kL)]
    dq = (kq @ H.T).reshape(len(kq), kL, kB)
    hq = (dq > 0).astype(np.int64) @ bw
    if SK:
        Hs = np.random.default_rng(13).choice([-1.0, 1.0], size=(SK, dim)).astype(np.float32)
        sk_d = np.packbits((kd @ Hs.T) > 0, axis=1)
        sk_q = np.packbits((kq @ Hs.T) > 0, axis=1)
        pc = np.array([bin(i).count('1') for i in range(256)], np.int32)
    kdn = kd / np.maximum(np.linalg.norm(kd, axis=1, keepdims=True), 1e-9)
    kqn = kq / np.maximum(np.linalg.norm(kq, axis=1, keepdims=True), 1e-9)
    for flips in FLIPS:
        rec, ncand, ll, cover = 0.0, 0, 0.0, 0
        for i in range(len(kq)):
            lim = np.searchsorted(Dpos, Qpos[i] - sk.GAP, side="right")
            if lim < sk.K:
                continue
            cand = []
            for t in range(kL):
                least = np.argsort(np.abs(dq[i, t]), kind="stable")[:flips]
                for b in [hq[i, t]] + [hq[i, t] ^ (1 << (kB - 1 - j)) for j in least]:
                    lo = np.searchsorted(sorted_h[t], b, side="left")
                    hi = np.searchsorted(sorted_h[t], b, side="right")
                    ids = ids_all[order[t][lo:hi]]
                    ids = np.sort(ids[ids < lim])[-kM:]   # the kM newest entries old enough
                    cand.append(ids)
            c = np.unique(np.concatenate(cand)) if cand else np.zeros(0, np.int64)
            ex = kdn[:lim] @ kqn[i]
            top = np.argpartition(-ex, sk.K - 1)[: sk.K]
            rec += np.isin(top, c).mean()
            ncand += len(c)
            if SK and len(c) > PRE:   # neif: candidates ordered by sketch distance (stable on ties), first PRE kept
                hm = pc[np.bitwise_xor(sk_d[c], sk_q[i])].sum(1)
                c = c[np.argsort(hm, kind="stable")[:PRE]]
            if len(c) >= 1:
                s = kdn[c] @ kqn[i]
                k = min(sk.K, len(c))
                idx = np.argpartition(-s, k - 1)[:k]
                w = np.exp((s[idx] - s[idx].max()) / sk.T)
                by = Dn[c[idx]]
                p = (w[by == Qn[i]].sum() + 0.01) / (w.sum() + 0.01 * 256)
            else:
                p = 1 / 256
            ll += -np.log2(p)
            cover += 1
        print(f"{name:8s} {VAR} L{kL}B{kB}M{kM} sk{SK} pre{PRE} flips={flips} n={cover} recall@{sk.K}={rec / cover:.3f} cand={ncand / cover:.0f} "
              f"bits/byte={ll / cover:.4f}", flush=True)
