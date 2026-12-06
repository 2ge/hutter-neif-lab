#!/usr/bin/env python3
"""Offline kNN key study for N9 (learned / data-derived SEMCACHE keys).

Input: the dump of exp/n9dump (records of 199 B: int8 q[192], u16 p1, u32 stream pos, u8 flags)
and the coder stream prefix (archive9.stream) for the byte that followed each record.

Exact kNN (no LSH): measures how well a key transform ranks neighbours that share the next
byte. Metrics per variant: top-1 hit (byte of best neighbour == true byte), and the
log-loss of the SEMCACHE readout exp((s - s_max)/T) over the K best, smoothed.
Database = stored records (flag 2) older than the query by >= 1024 stream bytes.

usage: sim_keys.py dump stream [db_from_MB db_to_MB q_from_MB q_to_MB nq]
"""
import sys
import numpy as np

REC = 199
K, T, GAP = 32, 0.020, 1024


def load(dump, stream):
    raw = np.fromfile(dump, dtype=np.uint8)
    n = raw.size // REC
    raw = raw[: n * REC].reshape(n, REC)
    q = raw[:, :192].view(np.int8)  # int8; subsets go to float32 in main (whole dump as f32 = 9.9 GB)
    p1 = raw[:, 192:194].copy().view(np.uint16).ravel() / 65535.0
    pos = raw[:, 194:198].copy().view(np.uint32).ravel().astype(np.int64)
    fl = raw[:, 198]
    s = np.fromfile(stream, dtype=np.uint8)
    ok = pos < s.size
    q, p1, pos, fl = q[ok], p1[ok], pos[ok], fl[ok]
    nxt = s[pos]
    return q, p1, pos, fl, nxt


def pm1_proj(seed_rows=128):
    # SEMCACHE's generator: SemRng(r) >> 31, first the projection kD x 192
    # (exact generator not needed for the study: any +-1 matrix is equivalent in law)
    rng = np.random.default_rng(12345)
    return rng.choice([-1.0, 1.0], size=(seed_rows, 192)).astype(np.float32)


def int8_rows(y):
    m = np.abs(y).max(axis=1, keepdims=True)
    m[m == 0] = 1
    return np.trunc(y * 127.0 / m)


def int4_rows(y):
    m = np.abs(y).max(axis=1, keepdims=True)
    m[m == 0] = 1
    return np.rint(y * 7.0 / m)


def cosnorm(y):
    n = np.linalg.norm(y, axis=1, keepdims=True)
    n[n == 0] = 1
    return y / n


def evaluate(name, keyf, Q, Qn, Qpos, D, Dn, Dpos):
    kq = cosnorm(keyf(Q)).astype(np.float32)
    kd = cosnorm(keyf(D)).astype(np.float32)
    hits, ll, cover = 0, 0.0, 0
    for i0 in range(0, len(kq), 256):
        S = kq[i0 : i0 + 256] @ kd.T  # (b, nd)
        for b in range(S.shape[0]):
            lim = np.searchsorted(Dpos, Qpos[i0 + b] - GAP, side="right")
            if lim < K:
                continue
            row = S[b, :lim]
            idx = np.argpartition(-row, K - 1)[:K]
            s = row[idx]
            w = np.exp((s - s.max()) / T)
            by = Dn[idx]
            true = Qn[i0 + b]
            p = (w[by == true].sum() + 0.01) / (w.sum() + 0.01 * 256)
            ll += -np.log2(p)
            hits += int(by[np.argmax(s)] == true)
            cover += 1
    print(f"{name:28s} n={cover:6d} top1={hits / max(cover, 1):.4f} bits/byte={ll / max(cover, 1):.4f}", flush=True)
    return ll / max(cover, 1)


def main():
    dump, stream = sys.argv[1], sys.argv[2]
    a = [float(x) for x in sys.argv[3:7]] if len(sys.argv) > 6 else [10, 40, 40, 45]
    nq = int(sys.argv[7]) if len(sys.argv) > 7 else 3000
    q, p1, pos, fl, nxt = load(dump, stream)
    print(f"records {len(q):,}  lookups {(fl & 1).sum():,}  stores {((fl & 2) > 0).sum():,}")
    MB = 1_000_000
    dsel = ((fl & 2) > 0) & (pos >= a[0] * MB) & (pos < a[1] * MB)
    qsel = ((fl & 1) > 0) & (pos >= a[2] * MB) & (pos < a[3] * MB)
    D, Dn, Dpos = q[dsel].astype(np.float32), nxt[dsel], pos[dsel]
    qi = np.flatnonzero(qsel)
    rng = np.random.default_rng(1)
    qi = np.sort(rng.choice(qi, size=min(nq, qi.size), replace=False))
    Q, Qn, Qpos = q[qi].astype(np.float32), nxt[qi], pos[qi]
    print(f"db {len(D):,}  queries {len(Q):,}")

    # statistics for data-derived transforms: records before the database window
    # (what an online method would have seen), stores only
    fsel = ((fl & 2) > 0) & (pos < a[0] * MB)
    F, Fn = q[fsel], nxt[fsel]
    if len(F) > 400_000:
        j = rng.choice(len(F), 400_000, replace=False)
        F, Fn = F[j], Fn[j]
    F = F.astype(np.float32)
    mu = F.mean(0)
    C = np.cov((F - mu).T)
    ev, evec = np.linalg.eigh(C)
    order = np.argsort(ev)[::-1]
    ev, evec = ev[order], evec[:, order]
    # LDA on next byte
    Sw = np.zeros((192, 192))
    Sb = np.zeros((192, 192))
    for c in np.unique(Fn):
        Xc = F[Fn == c]
        if len(Xc) < 2:
            continue
        mc = Xc.mean(0)
        Sw += (Xc - mc).T @ (Xc - mc)
        d = (mc - mu)[:, None]
        Sb += len(Xc) * (d @ d.T)
    Sw += 1e-3 * np.trace(Sw) / 192 * np.eye(192)
    Lw = np.linalg.cholesky(Sw)
    Li = np.linalg.inv(Lw)
    M = Li @ Sb @ Li.T
    lev, lvec = np.linalg.eigh(M)
    lorder = np.argsort(lev)[::-1]
    W_lda = (Li.T @ lvec[:, lorder]).T  # rows = directions
    W_lda /= np.linalg.norm(W_lda, axis=1, keepdims=True)

    P = pm1_proj()
    SD64 = (F @ W_lda[:64].T).std(0) + 1e-6
    base = lambda X: int4_rows(int8_rows(X @ P.T))
    variants = [
        ("base: pm1 128 int8 int4", base),
        ("pm1 128 float (no quant)", lambda X: X @ P.T),
        ("raw 192 (no proj)", lambda X: X),
        ("pca128 int4", lambda X: int4_rows((X - mu) @ evec[:, :128])),
        ("pca128 whiten int4", lambda X: int4_rows(((X - mu) @ evec[:, :128]) / np.sqrt(ev[:128] + 1e-6))),
        ("lda128 int4", lambda X: int4_rows(X @ W_lda[:128].T)),
        ("lda64 int4", lambda X: int4_rows(X @ W_lda[:64].T)),
        ("lda32 int4", lambda X: int4_rows(X @ W_lda[:32].T)),
        ("lda48 int4", lambda X: int4_rows(X @ W_lda[:48].T)),
        ("lda96 int4", lambda X: int4_rows(X @ W_lda[:96].T)),
        ("lda64 int8", lambda X: int8_rows(X @ W_lda[:64].T)),
        ("lda64 float", lambda X: X @ W_lda[:64].T),
        ("lda64 whitened-by-train-std int4", lambda X: int4_rows((X @ W_lda[:64].T) / SD64)),
        ("lda64 + pca64 int4 (equal RMS)", lambda X: int4_rows(np.concatenate([(X @ W_lda[:64].T) / SD64, (X - mu) @ evec[:, :64] / np.sqrt(ev[:64] + 1e-6)], 1))),
    ]
    for name, f in variants:
        evaluate(name, f, Q, Qn, Qpos, D, Dn, Dpos)


if __name__ == "__main__":
    main()
