#!/usr/bin/env python3
"""P1/C2 sizing: how much could the shipped transformer weights still shrink?
Reads the NP2 container (np2_container.read_container), groups tensors by encoding, and for the int4 weight
tensors compares several ideal adaptive-entropy estimates (bits, KT-style adaptive counts):
  o0   one adaptive model per tensor
  col  per column (input dim) model            row  per row model
  nb   context = previous value in the row (16 states)
  lay  context = value at the same (r, c) in the same-named tensor of the previous layer
Not a coder: estimates only; neif's v5 coder uses width-bucket contexts (row/col sums), comparable to 'col/row'.
usage: sizing.py container"""
import os, sys, re, math, collections
import numpy as np
sys.path.insert(0, os.environ["NEIF_SRC"] + "/training/tf/3_train/export/np2")
sys.path.insert(0, os.environ["NEIF_SRC"] + "/training/tf/3_train/export/export4")
import np2_container as nc

es = nc.read_container(sys.argv[1])
encs = nc.encodings(es, True)


def adaptive_bits(sym, ctx, nsym=16):
    """ideal adaptive (KT, +0.5) code length in bits of sym under context ids ctx"""
    sym = np.asarray(sym, np.int64); ctx = np.asarray(ctx, np.int64)
    key = ctx * nsym + sym
    # per (ctx,sym): occurrences in order -> sum log((k+0.5)/(n_ctx+nsym/2))
    order = np.argsort(key, kind="stable")
    k = np.empty(len(key), np.int64)
    ks = key[order]; starts = np.r_[0, np.flatnonzero(np.diff(ks)) + 1]
    run = np.arange(len(ks)) - np.repeat(starts, np.diff(np.r_[starts, len(ks)]))
    k[order] = run
    oc = np.argsort(ctx, kind="stable"); cs = ctx[oc]; st = np.r_[0, np.flatnonzero(np.diff(cs)) + 1]
    n = np.empty(len(ctx), np.int64)
    n[oc] = np.arange(len(cs)) - np.repeat(st, np.diff(np.r_[st, len(cs)]))
    return float(-np.log2((k + 0.5) / (n + nsym / 2)).sum())


by_enc = collections.Counter(); cnt_enc = collections.Counter()
int4 = []
for e, enc in zip(es, encs):
    name = getattr(enc, "name", str(enc))
    by_enc[str(enc)] += e.a.nbytes; cnt_enc[str(enc)] += e.a.size
    if enc == nc.wc.ENC_INT4W:
        int4.append(e)
print("tensors", len(es), "| raw bytes by encoding:", dict(by_enc), "| values:", dict(cnt_enc))
tot = collections.Counter()
prev = {}
for e in int4:
    q = e.m2().astype(np.int64)
    nz = q[np.abs(q).sum(1) > 0]
    v = (nz + 7).reshape(-1)
    R, C = nz.shape
    rows = np.repeat(np.arange(R), C); cols = np.tile(np.arange(C), R)
    left = np.concatenate([np.full((R, 1), 16), nz[:, :-1] + 7], 1).reshape(-1)
    est = {"o0": adaptive_bits(v, np.zeros_like(v), 16),
           "col": adaptive_bits(v, cols), "row": adaptive_bits(v, rows),
           "nb": adaptive_bits(v, left, 16)}
    base = re.sub(r"\d+", "#", e.name)
    if base in prev and prev[base].shape == e.a.shape:
        pv = prev[base].reshape(q.shape)[np.abs(q).sum(1) > 0].reshape(-1) + 7
        est["lay"] = adaptive_bits(v, pv)
    else:
        est["lay"] = est["o0"]
    prev[base] = e.m2().astype(np.int64)
    for k_, b in est.items():
        tot[k_] += b / 8
    tot["n"] += v.size
print(f"int4 tensors {len(int4)}, values {tot['n']:,}")
for k_ in ("o0", "col", "row", "nb", "lay"):
    print(f"  {k_:4s} ideal adaptive: {tot[k_]:,.0f} B ({8 * tot[k_] / tot['n']:.3f} bits/weight)")
