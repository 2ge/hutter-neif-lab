#!/usr/bin/env python3
"""Independent Python port of the cmix-neif-3.1 NP2 (.c5) weight-container decoder.

Transcribed from their src/tf1/weights_io_compressed.cpp (commit cc4f6137, LoadId with
NEIF_TF1_WC5 off, magic FX2TFWP5), read as data only; nothing from their repo is executed.

usage: python3 -I neif31_c5_decode.py <np2_container.py of OUR tree> <our.c5> <their.c5>
Decodes their container with this port, ours with our reader, and compares tensor by tensor.
"""
import sys
import importlib.util
import struct
import time
import hashlib

KN = 76
DT_SIZE = {}  # filled from dtype codes: DT_I8 -> 1, DT_BF16 -> 2, else 4


def prob(n0, n1):
    p = 2048 * n0 // (n0 + n1)
    return 1 if p < 1 else (2047 if p > 2047 else p)


class CN:
    """table of CountNodes as two int lists"""
    __slots__ = ("a", "b")

    def __init__(self, n, init=None):
        if init is None:
            self.a = [1] * n
            self.b = [1] * n
        else:
            self.a = [init(i) for i in range(n)]
            self.b = [1] * n

    def P(self, i):
        return prob(self.a[i], self.b[i])

    def upd(self, i, bit, lim):
        a, b = self.a, self.b
        if bit:
            b[i] += 1
        else:
            a[i] += 1
        if a[i] + b[i] > lim:
            a[i] = (a[i] >> 1) or 1
            b[i] = (b[i] >> 1) or 1


def int4init(i):
    j = i & 7
    return 24 if j == 4 else (4 if j == 5 else 1)


def frisch_int4(t, n):
    for i in range(n):
        t.a[i] = int4init(i)
        t.b[i] = 1


def copy_warm(dst, doff, src, soff, n, sh, fl24=False):
    # read all source values first (src may equal dst at the same offset: elementwise is fine)
    for u in range(n):
        g0 = src.a[soff + u] >> sh
        g1 = src.b[soff + u] >> sh
        if fl24 and ((u + 1) & 7) == 4 and g0 < 24:
            g0 = 24
        dst.a[doff + u] = g0 or 1
        dst.b[doff + u] = g1 or 1


class Dec:
    def __init__(self, data):
        self.d = data
        self.p = 1  # skip the zero cache byte
        self.range = 0xFFFFFFFF
        self.code = 0
        for _ in range(4):
            self.code = ((self.code << 8) | self.byte()) & 0xFFFFFFFF

    def byte(self):
        if self.p < len(self.d):
            v = self.d[self.p]
            self.p += 1
            return v
        return 0

    def bit(self, pr):
        if pr < 1:
            pr = 1
        elif pr > 2047:
            pr = 2047
        bound = (self.range >> 11) * pr
        if self.code < bound:
            self.range = bound
            b = 0
        else:
            self.code -= bound
            self.range -= bound
            b = 1
        while self.range < (1 << 24):
            self.code = ((self.code << 8) | self.byte()) & 0xFFFFFFFF
            self.range = (self.range << 8) & 0xFFFFFFFF
        return b

    def cbit(self, t, i, lim):
        b = self.bit(t.P(i))
        t.upd(i, b, lim)
        return b

    def ctree(self, t, off, nbits, lim):
        node = 1
        for _ in range(nbits):
            node = (node << 1) | self.cbit(t, off + node, lim)
        return node - (1 << nbits)

    def tree16(self, probs, off, nbits, s0=5, s1=5):
        node = 1
        for _ in range(nbits):
            i = off + node
            p = probs[i]
            b = self.bit(p)
            sh = s0 if node < 4 else s1
            probs[i] = p - (p >> sh) if b else p + ((2048 - p) >> sh)
            node = (node << 1) | b
        return node - (1 << nbits)


def upd16(arr, i, bit, sh):
    p = arr[i]
    arr[i] = p - (p >> sh) if bit else p + ((2048 - p) >> sh)


kW2d = (0, 5, 8, 6, 0, 4, 6, 4)
kWrc = (0, 5, 3, 0, 8, 10, 2, 5)
kWgr = (0, 1, 0, 0, 12, 6, 6, 0)


def decode(path, DT_I8, DT_BF16):
    data = open(path, "rb").read()
    fnv = 14695981039346656037
    for c in data:
        fnv = ((fnv ^ c) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    print("container FNV-1a-64 0x%016x, sha256 %s, %d B" % (fnv, hashlib.sha256(data).hexdigest(), len(data)))
    magic = data[:8]
    assert magic == b"FX2TFWP5", magic
    n_tensors, nA, lenA, K = struct.unpack("<4I", data[8:24])
    print("n_tensors %d nA %d lenA %d K %d" % (n_tensors, nA, lenA, K))
    dec = Dec(b"\0" + data[24:24 + lenA])
    rest = data[24 + lenA:]
    X = 0  # carried number

    # models
    zrow = CN(1); tname = CN(1); tblock = CN(1); tmeta = CN(1)
    zr_ctx = CN(KN * 4)
    sign_int4w = CN(KN * 128); sign_2d = CN(KN * 256); sign_rc = CN(KN * 256)
    cmeta = CN(256 * 256); cm_role = CN(8 * 256)
    bf_hi_prev = CN(256 * 256); f32_hi_prev = CN(256 * 256)
    cplane = CN(2 * 256)
    cint4w = CN(KN * 16 * 8, int4init)
    c2d = CN(KN * 128 * 8, lambda i: int4init(i + KN * 16 * 8))
    plane = [1024] * (4 * 256); bf16_hi = [1024] * 256; bf16_lo = [1024] * (256 * 256)
    f32hl = [1024] * (257 * 256)
    bf16c = [None] * KN; f32hl_ci = [None] * KN; bf16c_hi = [None] * KN; f32hc = [None] * KN
    cname = {}
    st = {"meta_prev": 0, "in_A": True}
    last_zrow = [0] * 1024
    last_zrow_n = 0
    last_int4_ci = last_bf16_ci = last_f32_ci = -1

    def get_meta(role):
        t1 = st["meta_prev"] * 256
        if st["in_A"]:
            t2 = role * 256
            w = 15 if role else 14
            node = 1
            for _ in range(8):
                b = dec.bit(((16 - w) * cmeta.P(t1 + node) + w * cm_role.P(t2 + node)) >> 4)
                cmeta.upd(t1 + node, b, 255)
                cm_role.upd(t2 + node, b, 255)
                node = (node << 1) | b
            v = node - 256
        else:
            v = dec.ctree(cmeta, t1, 8, 255)
        st["meta_prev"] = v
        return v

    tmpl = []  # dicts: cn, isblk, hdr, succ
    fnv_names = 14695981039346656037
    t_prev = -1
    t_prev_blk = -1
    out = []  # (full name, dtype, shape, bytes, encoding)
    for i in range(n_tensors):
        if i == nA:
            st["in_A"] = False
            xb = X.to_bytes((K // 4 + 1) * 4, "little")[:K] if X.bit_length() <= 8 * ((K // 4 + 1) * 4) else None
            # the C++ keeps nx = K/4+1 words (mod 2^(32 nx)) and copies the K low bytes
            xb = (X % (1 << (32 * (K // 4 + 1)))).to_bytes((K // 4 + 1) * 4, "little")[:K]
            if X.bit_length() > 8 * K:
                print("WARNING: carried number has %d bits > 8K" % X.bit_length())
            dec = Dec(b"\0" + xb + rest)
            # NpFrisch(m, is_np2=true)
            frisch_int4(cint4w, KN * 12 * 8)
            zrow = CN(1)
            sign_int4w = CN(KN * 128)
            last_zrow_n = 0
            last_int4_ci = last_bf16_ci = last_f32_ci = -1
            f32hl = [1024] * (257 * 256)
            bf16c = [None] * KN; f32hl_ci = [None] * KN; bf16c_hi = [None] * KN; f32hc = [None] * KN
        blk = -1
        if dec.cbit(tname, 0, 255):
            if t_prev < 0 or tmpl[t_prev]["succ"] < 0:
                raise SystemExit("E268 template")
            ci = tmpl[t_prev]["succ"]
            if tmpl[ci]["isblk"]:
                blk = t_prev_blk if dec.cbit(tblock, 0, 255) else t_prev_blk + 1
        else:
            ln = get_meta(0)
            if ln == 0:
                raise SystemExit("E268 len")
            c2 = c1 = 0
            nm = bytearray()
            for _ in range(ln):
                key = ((c2 & 127) << 7) | (c1 & 127)
                tr = cname.get(key)
                if tr is None:
                    tr = cname[key] = CN(256)
                ch = dec.ctree(tr, 0, 8, 255)
                nm.append(ch)
                c2, c1 = c1, ch
            nm = bytes(nm)
            if len(nm) > 7 and nm[:7] == b"blocks.":
                j = 7
                n = 0
                while j < len(nm) and j < 16 and 48 <= nm[j] <= 57:
                    n = n * 10 + nm[j] - 48
                    j += 1
                k = j - 7
                if not (k < 1 or j >= len(nm) or nm[j] != ord(".") or (k > 1 and nm[7] == ord("0"))):
                    nm = b"blocks.#" + nm[j:]
                    blk = n
            ci = next((c for c, t in enumerate(tmpl) if t["cn"] == nm), -1)
            if ci < 0:
                if len(tmpl) == KN:
                    raise SystemExit("E268 too many names")
                for c in nm:
                    fnv_names = ((fnv_names ^ c) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
                fnv_names = (fnv_names * 1099511628211) & 0xFFFFFFFFFFFFFFFF
                tmpl.append({"cn": nm, "isblk": blk >= 0, "hdr": b"", "succ": -1})
                ci = len(tmpl) - 1
        if dec.cbit(tmeta, 0, 255):
            hdr = tmpl[ci]["hdr"]
            if len(hdr) < 3:
                raise SystemExit("E235 tmpl hdr")
        else:
            h = [get_meta(1), get_meta(2)]
            if h[1] > 8:
                raise SystemExit("E235 ndim")
            hlen = 3 + 4 * h[1]
            for k in range(2, hlen):
                h.append(get_meta(7 if k + 1 == hlen else 3 + ((k - 2) & 3)))
            hdr = bytes(h)
        if t_prev >= 0:
            tmpl[t_prev]["succ"] = ci
        tmpl[ci]["hdr"] = hdr
        t_prev = ci
        if blk >= 0:
            t_prev_blk = blk
        dtype, ndim = hdr[0], hdr[1]
        shape = [struct.unpack("<I", hdr[2 + 4 * d:6 + 4 * d])[0] for d in range(ndim)]
        numel = 1
        for v in shape:
            numel *= v
        npkey = hdr[-1] & 0x60
        enc = hdr[-1] & 0x1F
        rows = shape[0] if ndim > 1 else 1
        cols = numel // rows if rows else 0
        esz = 1 if dtype == DT_I8 else (2 if dtype == DT_BF16 else 4)
        cn = tmpl[ci]["cn"].decode()
        name = cn.replace("#", str(blk)) if blk >= 0 else cn
        vals = [0] * numel
        in_A = st["in_A"]

        if enc == 6:  # ENC_INT4W
            if rows > 1024:
                raise SystemExit("E190")
            for r in range(rows):
                last_zrow[r] = 0
            last_zrow_n = rows
            if in_A:
                cwo = ci * 128; c2o = ci * 1024; swo = ci * 128; s2o = ci * 256; sro = ci * 256
                sc = ci
                wsh = 2
                if cint4w.a[cwo]:
                    cint4w.a[cwo] = 0
                    if last_int4_ci >= 0:
                        sc = last_int4_ci
                        wsh = 4
                        copy_warm(sign_int4w, swo, sign_int4w, sc * 128, 128, 5)
                        copy_warm(sign_2d, s2o, sign_2d, sc * 256, 256, 5)
                        copy_warm(sign_rc, sro, sign_rc, sc * 256, 256, 5)
                    else:
                        wsh = 0
                if wsh:
                    fl = sc != ci
                    copy_warm(cint4w, cwo + 1, cint4w, sc * 128 + 1, 127, wsh, fl)
                    copy_warm(c2d, c2o + 1, c2d, sc * 1024 + 1, 1023, wsh, fl)
                last_int4_ci = ci
                cwA, cwB = cint4w.a, cint4w.b
                c2A, c2B = c2d.a, c2d.b
                cs = [0] * cols; cstate = [0] * cols
                c_vis = [0] * (8 * cols); c_n0 = [0] * (8 * cols)
                c_nz = [0] * cols; c_off = [0] * cols; c_pos = [0] * cols
                t_vis = [0] * 8; t_n0 = [0] * 8
                t_nz = t_off = t_pos = tot_sq = 0
                n = T = N = 0
                prev_z = prev_g = 0
                dbit = dec.bit
                for r0 in range(rows):
                    base = r0 * cols
                    pbase = base - cols if r0 > 0 else -1
                    zci = ci * 4 + prev_z
                    zbit = dbit((4 * zrow.P(0) + 12 * zr_ctx.P(zci)) >> 4)
                    zrow.upd(0, zbit, 1023)
                    zr_ctx.upd(zci, zbit, 1023)
                    prev_z = zbit
                    if zbit:
                        last_zrow[r0] = 1
                        continue
                    gbit = dec.cbit(zr_ctx, ci * 4 + 2 + prev_g, 1023)
                    prev_g = gbit
                    rs = r_sq = 0
                    ps = 0
                    r_sbal = 0
                    r_vis = [0] * 8; r_n0 = [0] * 8
                    r_nz = r_off = r_pos = 0
                    prev_mag = 0
                    nbits = 3 - gbit
                    for k in range(cols):
                        M = (T * 65536 + 12 * 168000) // (N + 12)
                        if M < 1:
                            M = 1
                        rr = (rs * 65536 + 16 * M) // (k + 16)
                        cc = (cs[k] * 65536 + 24 * M) // (n + 24)
                        w_mag = (rr * cc // M) >> 4
                        up_mag = abs(vals[pbase + k]) if pbase >= 0 else 0
                        pm_bin = 0 if prev_mag == 0 else (1 if prev_mag <= 2 else (2 if prev_mag <= 4 else 3))
                        um_bin = 0 if up_mag == 0 else (1 if up_mag <= 2 else (2 if up_mag <= 4 else 3))
                        ctx2d_base = ((pm_bin << 2) | um_bin) * 2 + gbit
                        node = 1
                        for _ in range(nbits):
                            ck = node * cols + k
                            tv = t_vis[node]; rv = r_vis[node]; cv = c_vis[ck]
                            t_n1 = tv - t_n0[node]
                            r_n1 = rv - r_n0[node]
                            c_n1 = cv - c_n0[ck]
                            p1_t = ((t_n1 + 4) << 12) // (tv + 8)
                            if p1_t < 1:
                                p1_t = 1
                            p1_r = ((r_n1 << 12) + 16 * p1_t) // (rv + 16)
                            p1_c = ((c_n1 << 12) + 32 * p1_t) // (cv + 32)
                            w_nd = ((p1_r * p1_c) // p1_t) * 4096 // p1_t
                            b = (((6 * w_mag + 2 * w_nd) >> 3) * 16) // 22528
                            if b > 15:
                                b = 15
                            i1 = cwo + b * 8 + node
                            i2 = c2o + (((b >> 2) << 5) | ctx2d_base) * 8 + node
                            p_tree = prob(cwA[i1], cwB[i1])
                            p_2d = prob(c2A[i2], c2B[i2])
                            p_t = (t_n0[node] * 2048 + 8 * p_tree) // (tv + 8)
                            if p_t < 1:
                                p_t = 1
                            p_r = (r_n0[node] * 2048 + 16 * p_t) // (rv + 16)
                            p_c = (c_n0[ck] * 2048 + 256 * p_t) // (cv + 256)
                            p_rc = (p_r * p_c) // p_t
                            if p_rc > 2047:
                                p_rc = 2047
                            p_grid = p_tree
                            wg = kWgr[node]
                            if wg > 0:
                                poff_t = (t_off * 2048 + 192 * 768) // (t_nz + 192)
                                if poff_t < 1:
                                    poff_t = 1
                                poff_r = (r_off * 2048 + 16 * poff_t) // (r_nz + 16)
                                poff_c = (c_off[k] * 2048 + 256 * poff_t) // (c_nz[k] + 256)
                                p_base = (p_tree + p_rc) >> 1
                                off_p = (((2048 - p_base) * poff_r // poff_t) * poff_c) // poff_t
                                if off_p > 2047:
                                    off_p = 2047
                                p_grid = 2048 - off_p
                            w2 = kW2d[node]; wr = kWrc[node]
                            wt = 32 - w2 - wr - wg
                            bit = dbit((wt * p_tree + w2 * p_2d + wr * p_rc + wg * p_grid) >> 5)
                            cint4w.upd(i1, bit, 3071)
                            c2d.upd(i2, bit, 3071)
                            r_vis[node] = rv + 1; c_vis[ck] = cv + 1; t_vis[node] = tv + 1
                            if not bit:
                                r_n0[node] += 1; c_n0[ck] += 1; t_n0[node] += 1
                            node = (node << 1) | bit
                        if gbit:
                            node = (node << 1) | (1 if node == 7 else 0)
                        mag = node - 8
                        prev_mag = mag
                        v = mag
                        if mag:
                            s = cstate[k]
                            ctx = (ps & 3) | (((mag - 1) >> 1) << 2) | ((s & 3) << 4) | ((1 if s < 0 else 0) << 6)
                            up_v = vals[pbase + k] if pbase >= 0 else 0
                            left_v = vals[base + k - 1] if k > 0 else 0
                            up_s = 0 if up_v == 0 else (2 if up_v < 0 else 1)
                            lf_s = 0 if left_v == 0 else (2 if left_v < 0 else 1)
                            c_sum = s >> 2
                            c_str = 0 if c_sum == 0 else (3 if c_sum < -128 else (2 if c_sum < 0 else 1))
                            ctx2 = lf_s | (up_s << 2) | (c_str << 4) | (((mag - 1) >> 1) << 6)
                            r_pol = 0 if r_sbal == 0 else (3 if r_sbal < -12 else (2 if r_sbal < 0 else 1))
                            ctx3 = (ps & 3) | (r_pol << 2) | (c_str << 4) | (up_s << 6)
                            ps_t = (t_pos * 2048 + 1536 * 1024) // (T + 1536)
                            if ps_t < 1:
                                ps_t = 1
                            ps_r = (r_pos * 2048 + 384 * ps_t) // (rs + 384)
                            ps_c = (c_pos[k] * 2048 + 256 * ps_t) // (cs[k] + 256)
                            p_src = (ps_r * ps_c) // ps_t
                            if p_src > 2047:
                                p_src = 2047
                            j1 = swo + ctx; j2 = s2o + ctx2; j3 = sro + ctx3
                            bit = dbit((13 * sign_int4w.P(j1) + 7 * sign_2d.P(j2) + 2 * sign_rc.P(j3)
                                        + 10 * p_src) >> 5)
                            sign_int4w.upd(j1, bit, 32767)
                            sign_2d.upd(j2, bit, 32767)
                            sign_rc.upd(j3, bit, 32767)
                            if bit:
                                v = -v
                            ps = ((ps << 1) | bit) & 0xFFFFFFFF
                            cstate[k] = ((s & ~3) + v * 4) | (bit + 1)
                            r_sbal += v
                            r_nz += 1; c_nz[k] += 1; t_nz += 1
                            if not bit:
                                r_pos += mag; c_pos[k] += mag; t_pos += mag
                            if mag < 7 and (mag & 1):
                                r_off += 1; c_off[k] += 1; t_off += 1
                        vals[base + k] = v
                        rs += mag; cs[k] += mag; T += mag; N += 1
                        r_sq += mag * mag
                    n += 1
                    tot_sq += r_sq
                    mean_sq = tot_sq // n
                    if mean_sq < 1:
                        mean_sq = 1
                    rb = 0 if r_sq * 10 < mean_sq * 9 else (1 if r_sq < mean_sq else (2 if r_sq * 10 < mean_sq * 11 else 3))
                    last_zrow[r0] = rb << 1
            else:
                cwo = ci * 96; swo = ci * 128
                if cint4w.a[cwo]:
                    cint4w.a[cwo] = 0
                    if last_int4_ci >= 0:
                        copy_warm(cint4w, cwo + 1, cint4w, last_int4_ci * 96 + 1, 95, 3)
                        for u in range(4, 96, 8):
                            if cint4w.a[cwo + u] < 24:
                                cint4w.a[cwo + u] = 24
                        copy_warm(sign_int4w, swo, sign_int4w, last_int4_ci * 128, 128, 4)
                last_int4_ci = ci
                cs = [0] * cols; cstate = [0] * cols
                n = T = N = 0
                for r0 in range(rows):
                    base = r0 * cols
                    if dec.cbit(zrow, 0, 1023):
                        last_zrow[r0] = 1
                        continue
                    rs = 0
                    ps = 0
                    for k in range(cols):
                        M = (T * 65536 + 16 * 190054) // (N + 16)
                        if M < 1:
                            M = 1
                        rr = (rs * 65536 + 16 * M) // (k + 16)
                        cc = (cs[k] * 65536 + 40 * M) // (n + 40)
                        b = (2 * rr * cc) // (M * 65536)
                        if b > 11:
                            b = 11
                        mag = dec.ctree(cint4w, cwo + b * 8, 3, 1535)
                        v = mag
                        if mag:
                            s = cstate[k]
                            ctx = (ps & 3) | (((mag - 1) >> 1) << 2) | ((s & 3) << 4) | ((1 if s < 0 else 0) << 6)
                            bit = dec.cbit(sign_int4w, swo + ctx, 32767)
                            if bit:
                                v = -v
                            ps = ((ps << 1) | bit) & 0xFFFFFFFF
                            cstate[k] = ((s & ~3) + v * 4) | (bit + 1)
                        vals[base + k] = v
                        rs += mag; cs[k] += mag; T += mag; N += 1
                    n += 1
            raw = bytes((v & 0xFF) for v in vals)
        elif enc in (8, 10):  # ENC_BF16C, ENC_F32HC
            f32 = enc == 10
            s_arr = f32hl
            if f32:
                if f32hc[ci] is None:
                    f32hc[ci] = CN(5 * 256)
                    if last_f32_ci >= 0:
                        copy_warm(f32hc[ci], 0, f32hc[last_f32_ci], 0, 5 * 256, 4)
                        f32hl_ci[ci] = list(f32hl_ci[last_f32_ci])
                    else:
                        f32hl_ci[ci] = [1024] * (6 * 257 * 256)
                last_f32_ci = ci
                hc = f32hc[ci]
                s_ci_base = f32hl_ci[ci]
            else:
                if bf16c[ci] is None:
                    if last_bf16_ci >= 0:
                        pb = bf16c[last_bf16_ci]
                        bf16c[ci] = [((3 * p + 1024) >> 2) for p in pb] if in_A else [((p + 1024) >> 1) for p in pb]
                    else:
                        bf16c[ci] = [1024] * (5 * 257 * 256)
                if bf16c_hi[ci] is None:
                    bf16c_hi[ci] = CN(256)
                    if last_bf16_ci >= 0:
                        copy_warm(bf16c_hi[ci], 0, bf16c_hi[last_bf16_ci], 0, 256, 4)
                last_bf16_ci = ci
                s_arr = bf16c[ci]
                hc = bf16c_hi[ci]
            prev_hi = 126
            prev_col_hi = [126] * 5
            j = 0
            for k in range(numel):
                if not f32 and k < last_zrow_n and (last_zrow[k] & 1):
                    continue
                if f32 and not npkey and rows == last_zrow_n and (last_zrow[k // cols] & 1):
                    continue
                if in_A:
                    if f32:
                        jb = j if j < 4 else 4
                    else:
                        jb = (last_zrow[k] >> 1) if k < last_zrow_n else 0
                    phi = prev_col_hi[jb] if (f32 and cols == 4) else prev_hi
                    h1o = jb * 256 if f32 else 0
                    hc2 = f32_hi_prev if f32 else bf_hi_prev
                    h2o = phi * 256
                    w_phi = 3 if (f32 and cols != 4) else 4
                    lim = 255 if f32 else 511
                    node = 1
                    for _ in range(8):
                        bit = dec.bit(((16 - w_phi) * hc.P(h1o + node) + w_phi * hc2.P(h2o + node)) >> 4)
                        hc.upd(h1o + node, bit, lim)
                        hc2.upd(h2o + node, bit, 511)
                        node = (node << 1) | bit
                    hi = node - 256
                    if f32:
                        prev_col_hi[jb] = hi
                        j += 1
                        if j == cols:
                            j = 0
                    prev_hi = hi
                    sarr = s_ci_base if f32 else s_arr
                    sci = 256 + hi * 256
                    ssub = sci + (jb + 1) * 257 * 256
                    s0 = (5 if hi else 1) if f32 else 3
                    s1 = (7 if hi else 1) if f32 else 5
                    node = 1
                    for _ in range(8):
                        if f32:
                            pr = (4 * sarr[sci + node] + 10 * sarr[ssub + node] + 2 * f32hl[256 + hi * 256 + node]) >> 4
                        else:
                            pr = (9 * sarr[sci + node] + 7 * sarr[ssub + node]) >> 4
                        bit = dec.bit(pr)
                        sh = s0 if node < 4 else s1
                        upd16(sarr, sci + node, bit, sh)
                        upd16(sarr, ssub + node, bit, sh)
                        if f32:
                            upd16(f32hl, 256 + hi * 256 + node, bit, sh)
                        node = (node << 1) | bit
                    lo = node - 256
                else:
                    if f32:
                        hi = dec.ctree(hc, (j if j < 4 else 4) * 256, 8, 255)
                        j += 1
                        if j == cols:
                            j = 0
                    else:
                        hi = dec.ctree(hc, 0, 8, 511)
                    lo = dec.tree16(s_arr, 256 + hi * 256, 8,
                                    (5 if hi else 2) if f32 else 4,
                                    (8 if hi else 2) if f32 else 5)
                vals[k] = (hi << 8) | lo
            if f32:
                raw = b"".join(struct.pack("<I", v << 16) for v in vals)
            else:
                raw = b"".join(struct.pack("<H", v) for v in vals)
        elif enc == 2:  # ENC_BF16
            for k in range(numel):
                hi = dec.tree16(bf16_hi, 0, 8)
                lo = dec.tree16(bf16_lo, hi * 256, 8)
                vals[k] = (hi << 8) | lo
            raw = b"".join(struct.pack("<H", v) for v in vals)
        elif enc == 3:  # ENC_PLANE4
            bb = bytearray(numel * esz)
            for k in range(numel * esz):
                bb[k] = (dec.ctree(cplane, (k & 3) * 256, 8, 1023) if (k & 3) < 2
                         else dec.tree16(plane, (k & 3) * 256, 8))
            raw = bytes(bb)
        elif enc in (4, 5):  # rope: recomputed, not stored
            raw = None
        else:
            raise SystemExit("unknown encoding %d at tensor %d (%s)" % (enc, i, name))
        if npkey:
            R = 64 if npkey == 0x60 else shape[0]
            C = numel * esz // shape[0]
            g = 64 if npkey & 0x20 else R
            for b0 in range(0, R, g):
                rowsb = [raw[(b0 + q) * C:(b0 + q + 1) * C] for q in range(g)]
                for k in range(g):
                    rk = rowsb[k]
                    c = sum(1 for jj in range(k + 1, g) if rowsb[jj] < rk)
                    X = X * (g - k) + c
        out.append((name, dtype, tuple(shape), raw, enc, npkey))
        if i % 50 == 0:
            print("  tensor %d/%d %s enc %d %.0fs" % (i, n_tensors, name, enc, time.time() - T0), flush=True)
    print("canonical names %d (expect %d), names FNV 0x%016x" % (len(tmpl), KN, fnv_names))
    print("stream B: decoder consumed %d of %d bytes" % (dec.p, len(dec.d)))
    return out


T0 = time.time()


def main():
    spec = importlib.util.spec_from_file_location("np2c", sys.argv[1])
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    wc = m.wc
    DT_I8 = wc.DTYPE_INT8
    DT_BF16 = wc.DTYPE_BF16_BITS
    print("DT_I8 %r DT_BF16 %r" % (DT_I8, DT_BF16))
    theirs = decode(sys.argv[3], DT_I8, DT_BF16)
    print("decoded theirs in %.0fs" % (time.time() - T0))
    if len(sys.argv) > 4:
        import pickle
        pickle.dump(theirs, open(sys.argv[4], "wb"))
    ours = m.read_container(sys.argv[2])
    print("ours: %d tensors, sha %s" % (len(ours), m.tensors_sha(ours)))
    assert len(ours) == len(theirs)
    nsame = ndiff = nskip = 0
    for e, (name, dt, shape, raw, enc, key) in zip(ours, theirs):
        if raw is None:
            nskip += 1
            ok_meta = e.name == name and tuple(e.a.shape) == shape
            if not ok_meta:
                print("DIFF (rope meta)", name)
                ndiff += 1
            continue
        ok = e.name == name and e.code == dt and tuple(e.a.shape) == shape and e.a.tobytes() == raw
        if ok:
            nsame += 1
        else:
            ndiff += 1
            if ndiff <= 10:
                print("DIFF", e.name, name, e.code, dt, e.a.shape, shape, enc, key)
    print("RESULT: identical %d, different %d, rope (recomputed, metadata only) %d, total %d"
          % (nsame, ndiff, nskip, len(ours)))


if __name__ == "__main__":
    main()
