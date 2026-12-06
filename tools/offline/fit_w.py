#!/usr/bin/env python3
"""N9: fit the LDA64 SEMCACHE key projection, quantize it to int8 (one global scale) and
(a) compare float-W vs int8-W keys on a held-out window with sim_keys.evaluate,
(b) write the C header with the int8 matrix (rows = key dims, 192 columns).

usage: fit_w.py dump stream stats_from stats_to db_from db_to q_from q_to nq out_header [nfit]
The key mirrors predictor.cpp: y = W q (int8 x int8, exact), ck = trunc(y * 127 / max|y|).
"""
import sys
import numpy as np
from sim_keys import load, evaluate, int8_rows

MB = 1_000_000


def lda(F, Fn, dims):
    mu = F.mean(0)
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
    Li = np.linalg.inv(np.linalg.cholesky(Sw))
    lev, lvec = np.linalg.eigh(Li @ Sb @ Li.T)
    W = (Li.T @ lvec[:, np.argsort(lev)[::-1]]).T[:dims]
    return W / np.linalg.norm(W, axis=1, keepdims=True)


def main():
    a = sys.argv
    dump, stream = a[1], a[2]
    s0, s1, d0, d1, q0, q1 = (float(x) for x in a[3:9])
    nq, out = int(a[9]), a[10]
    nfit = int(a[11]) if len(a) > 11 else 400_000
    q, p1, pos, fl, nxt = load(dump, stream)
    rng = np.random.default_rng(1)
    fsel = np.flatnonzero(((fl & 2) > 0) & (pos >= s0 * MB) & (pos < s1 * MB))
    if len(fsel) > nfit:
        fsel = np.sort(rng.choice(fsel, nfit, replace=False))
    F, Fn = q[fsel].astype(np.float64), nxt[fsel]
    print(f"fit on {len(F):,} stores {s0}-{s1} MB", flush=True)
    W = lda(F, Fn, 64)
    sc = 127.0 / np.abs(W).max()
    Wq = np.rint(W * sc).astype(np.int8)
    print(f"int8 W: scale {sc:.1f}, |w| mean {np.abs(Wq).mean():.1f}, zeros {(Wq == 0).mean():.3f}", flush=True)
    with open(out, "w") as f:
        f.write("// exp/n9: LDA64 SEMCACHE key projection, int8, rows = key dims (fit_w.py "
                + " ".join(a[3:5]) + " MB stores)\n#pragma once\n#include <cstdint>\n")
        f.write("alignas(32) static const int8_t kSemW[64][192] = {\n")
        for r in Wq:
            f.write("  {" + ",".join(str(int(v)) for v in r) + "},\n")
        f.write("};\n")
    print("wrote", out, flush=True)
    if nq <= 0:
        return
    dsel = ((fl & 2) > 0) & (pos >= d0 * MB) & (pos < d1 * MB)
    qi = np.flatnonzero(((fl & 1) > 0) & (pos >= q0 * MB) & (pos < q1 * MB))
    qi = np.sort(rng.choice(qi, size=min(nq, qi.size), replace=False))
    D, Dn, Dpos = q[dsel].astype(np.float32), nxt[dsel], pos[dsel]
    Q, Qn, Qpos = q[qi].astype(np.float32), nxt[qi], pos[qi]
    Wf = W.astype(np.float32)
    Wi = Wq.astype(np.float32)
    evaluate("lda64 floatW int8key", lambda X: int8_rows(X @ Wf.T), Q, Qn, Qpos, D, Dn, Dpos)
    evaluate("lda64 int8W int8key", lambda X: int8_rows(X @ Wi.T), Q, Qn, Qpos, D, Dn, Dpos)


if __name__ == "__main__":
    main()
