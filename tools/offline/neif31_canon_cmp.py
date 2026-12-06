#!/usr/bin/env python3
"""Compare decoded neif-3.1 tensors (pickle from neif31_c5_decode.py) with ours, modulo the free
NP/NP2 unit orders: each group is brought to a canonical order (key rows sorted bytewise) in both
sets, using the group definitions of OUR np2_container.py ("k fw np2 dead": with_fw, kda).

usage: python3 -I neif31_canon_cmp.py <our np2_container.py> <our.c5> <theirs.pkl>
"""
import sys
import importlib.util
import pickle
import numpy as np

spec = importlib.util.spec_from_file_location("np2c", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
ours = m.read_container(sys.argv[2])
theirs_raw = pickle.load(open(sys.argv[3], "rb"))
theirs = []
for e, (name, dt, shape, raw, enc, key) in zip(ours, theirs_raw):
    assert e.name == name and e.code == dt and tuple(e.a.shape) == shape, name
    a = e.a.copy() if raw is None else np.frombuffer(raw, dtype=e.a.dtype).reshape(shape)
    theirs.append(m.Ent(name, dt, a))

raw_same = sum(1 for a, b in zip(ours, theirs) if a.same(b))
print("raw (stored order): identical %d / %d" % (raw_same, len(ours)))

gs = m.np_groups(ours, True, True)
print("groups:", len(gs))


def canon(es):
    dup = 0
    for g in gs:
        kr = m.key_rows(es, g.key, g.r0, g.n)
        if len(set(kr)) != len(kr):
            dup += 1
        perm = sorted(range(g.n), key=lambda j: kr[j])
        m.apply_perm(es, g, perm)
    return dup


for it in range(3):
    d1 = canon(ours)
    d2 = canon(theirs)
same = [a.same(b) for a, b in zip(ours, theirs)]
print("groups with duplicate key rows: ours %d theirs %d" % (d1, d2))
print("canonical order: identical %d / %d" % (sum(same), len(same)))
for a, b, s in zip(ours, theirs, same):
    if not s:
        nd = int(np.sum(a.a.reshape(-1).view(np.uint8) != b.a.reshape(-1).view(np.uint8)))
        print("  DIFF %s %s differing bytes %d" % (a.name, a.a.shape, nd))
print("tensors sha (canonical) ours %s" % m.tensors_sha(ours))
print("tensors sha (canonical) theirs %s" % m.tensors_sha(theirs))
