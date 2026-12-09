import os


def cap_dp(ws, vs, W):
    # Packed (SWAR) DP over capacities: lane c holds the best value of a set of weight <= c.
    B = (sum(vs) + 1).bit_length() + 1
    ones = ((1 << (B * (W + 1))) - 1) // ((1 << B) - 1)
    H = ones << (B - 1)
    full = H - ones
    dp = 0
    sh = B - 1
    for w, v in zip(ws, vs):
        if w > W:
            continue
        # x = c - dp + H lane by lane (no borrows); its guard is set where c >= dp
        x = ((((dp + v * ones) << (w * B)) & full) | H) - dp
        g = x & H
        dp += x & (g - (g >> sh))  # add c - dp where it is positive
    return dp >> (W * B)


# Pieces compiled only when a case needs them: compiling costs CPU on every run,
# so each test compiles just the code its cases use.
SRC = {'g': r'''
from itertools import compress


def case(t, p, e, W):
    # any case that is not trivial and not a tiny DP
    wt = t[p:e:2]
    vt = t[p + 1:e:2]
    if W < 100000000000:
        lw = len(str(W))
        # A longer token is heavier than W. Only a speed-up (the int filter below is exact),
        # so a sample decides whether scanning every token is worth it.
        if max(map(len, wt[::32])) > lw:
            k = list(map(lw.__ge__, map(len, wt)))
            wt = list(compress(wt, k))
            vt = list(compress(vt, k))
    ws = list(map(int, wt))
    if ws and max(ws) > W:
        k = list(map(W.__ge__, ws))
        ws = list(compress(ws, k))
        vt = list(compress(vt, k))
    if sum(ws) <= W:
        return sum(map(int, vt))
    if len(ws) * W <= 4000:
        return cap_dp(ws, list(map(int, vt)), W)
    if W <= 4096 and len(ws) > 3 * W:
        need('b')
        ws, vs = buckets(ws, vt, W)
        if len(ws) * W <= 60000:
            return cap_dp(ws, vs, W)
    else:
        vs = list(map(int, vt))
    need('f')
    return fix(ws, vs, W)
''', 'b': r'''
from itertools import repeat
from _operator import add, and_, mul, rshift
from _bisect import bisect_left


def buckets(ws, vt, W):
    # Only the W // w most valuable items of each weight w can be used together.
    # Float keys w * 2^32 + v stay exact (below 2^53) and sort faster than ints.
    n = len(ws)
    vf = list(map(float, vt))
    cut = None
    if W < 256 and n > 2000:
        # Sort fewer: try only the values at or above a sampled threshold. A weight that
        # keeps fewer than W // w items that way must have lost none, else start over.
        f = 2.0 * W * W / n + 0.02
        if f < 0.6:
            s = sorted(vf[::16])
            tau = s[int(len(s) * (1 - f))]
            k = list(map(tau.__le__, vf))
            cut = list(compress(ws, k)), list(compress(vf, k))
    cb = None
    while True:
        a, b = cut or (ws, vf)
        ks = sorted(map(add, map(mul, a, repeat(4294967296.0)), b))
        keep = []
        hi = 0
        for w in range(1, W + 1):
            lo = hi
            hi = bisect_left(ks, (w + 1) * 4294967296.0, lo)
            q = W // w
            if cut and hi - lo < q:
                if cb is None:
                    cb = bytes(ws)  # every weight here is below 256
                if cb.count(w) > hi - lo:
                    break
            if hi > lo:
                keep += ks[max(lo, hi - q):hi]
        else:
            break
        cut = None
    keep = list(map(int, keep))
    return list(map(rshift, keep, repeat(32))), list(map(and_, keep, repeat(0xFFFFFFFF)))
''', 'f': r'''
from itertools import accumulate, repeat
from _operator import le, lt, mul, sub, truediv
from _bisect import bisect_right


def exact(ws, vs, W):
    # every item has weight <= W
    if sum(ws) <= W:
        return sum(vs)
    n = len(ws)
    cw = n * W
    cv = n * sum(vs)
    if cw > 20000 and n <= 34 and (40 << (n >> 1)) < min(cw, cv):
        need('m')
        return mitm(ws, vs, W)
    if cw <= cv:
        return cap_dp(ws, vs, W)
    need('v')
    return val_dp(ws, vs, W)


def fix(ws, vs, W):
    # Lagrangian fixing at the critical ratio v_b / w_b, in exact integers:
    # forcing item j against the sign of d_j = v_j w_b - v_b w_j lowers the bound by |d_j| / w_b.
    n = len(ws)
    order = sorted(range(n), key=list(map(truediv, vs, ws)).__getitem__, reverse=True)
    sw = list(map(ws.__getitem__, order))
    sv = list(map(vs.__getitem__, order))
    pw = list(accumulate(sw))
    b = bisect_right(pw, W)
    wb = sw[b]
    vb = sv[b]
    lb = sum(sv[:b])
    room = W - (pw[b - 1] if b else 0)
    mn = min(ws)
    for j in range(b + 1, n):
        if room < mn:
            break
        if sw[j] <= room:
            room -= sw[j]
            lb += sv[j]
    d = list(map(sub, map(mul, vs, repeat(wb)), map(mul, ws, repeat(vb))))
    ub = vb * W + sum(compress(d, map(lt, repeat(0), d)))
    g = ub - (lb + 1) * wb
    if g < 0:
        return lb
    mid = list(map(le, map(abs, d), repeat(g)))
    if n > 34 and sum(mid) > 20:
        need('w')
        x = window(sw, sv, pw, b, W)
        if x > lb:
            lb = x
            g = ub - (lb + 1) * wb
            if g < 0:
                return lb
            mid = list(map(le, map(abs, d), repeat(g)))
    fin = list(map(lt, repeat(g), d))
    base = sum(compress(vs, fin))
    room = W - sum(compress(ws, fin))
    cw = list(compress(ws, mid))
    cv = list(compress(vs, mid))
    if cw and max(cw) > room:
        k = list(map(room.__ge__, cw))
        cw = list(compress(cw, k))
        cv = list(compress(cv, k))
    if not cw:
        return max(lb, base)
    return max(lb, base + exact(cw, cv, room))
''', 'w': r'''
def window(sw, sv, pw, b, W):
    # a lower bound: items sorted by ratio, those before a window of 20 around the break
    # item taken, the window solved exactly, the rest left out
    lo = max(0, b - 10)
    hi = min(len(sw), lo + 20)
    cap = W - (pw[lo - 1] if lo else 0)
    k = list(map(cap.__ge__, sw[lo:hi]))
    x = list(compress(sw[lo:hi], k))
    if not x:
        return sum(sv[:lo])
    return sum(sv[:lo]) + exact(x, list(compress(sv[lo:hi], k)), cap)
''', 'm': r'''
from itertools import accumulate, repeat
from _operator import add, and_, rshift
from _bisect import bisect_right


def mitm(ws, vs, W):
    n = len(ws)
    SH = (sum(vs) + 1).bit_length()
    msk = (1 << SH) - 1
    top = (W << SH) | msk

    def half(a, b):
        # every subset as packed weight << SH | value, kept sorted (each step merges two runs)
        L = [0]
        for i in range(a, b):
            L += list(map(add, L, repeat((ws[i] << SH) | vs[i])))
            L.sort()
        return L[:bisect_right(L, top)]

    A = half(0, n >> 1)
    B = half(n >> 1, n)
    # M[j]: best value of B[0..j]; A ascending in weight, so the B pointer only moves down
    Bw = list(map(rshift, B, repeat(SH)))
    M = list(accumulate(map(and_, B, repeat(msk)), max))
    j = len(B) - 1
    best = 0
    for wa, va in zip(map(rshift, A, repeat(SH)), map(and_, A, repeat(msk))):
        r = W - wa
        while Bw[j] > r:
            j -= 1
        s = va + M[j]
        if s > best:
            best = s
    return best
''', 'v': r'''
def val_dp(ws, vs, W):
    # Packed DP over values: lane j holds the least weight of a set worth at least j.
    V = sum(vs)
    S = sum(ws) + 1
    B = (2 * S).bit_length() + 1
    ones = ((1 << (B * (V + 1))) - 1) // ((1 << B) - 1)
    H = ones << (B - 1)
    full = H - ones
    dp = (S * ones) ^ S
    sh = B - 1
    for w, v in zip(ws, vs):
        x = (dp | H) - ((dp << (v * B)) & full) - w * ones
        g = x & H  # guard set where dp >= c
        dp -= x & (g - (g >> sh))  # take dp - c off where it is not negative
    t = ((((W + 1) * ones) | H) - dp) & H
    return t.bit_count() - 1
'''}


def need(k):
    s = SRC.pop(k, None)
    if s:
        exec(s, globals())


def main():
    import sys
    a = sys.argv
    if len(a) > 2:
        src, dst = a[1], a[2]
    else:
        name = os.listdir('/input')[0]
        src = '/input/' + name
        dst = '/output/' + name[:-3] + '.out'
    fd = os.open(src, os.O_RDONLY)
    chunks = []
    while True:
        b = os.read(fd, 1 << 22)
        if not b:
            break
        chunks.append(b)
    os.close(fd)
    t = b''.join(chunks).split()
    T = int(t[0])
    # many small cases: one conversion pass beats a slice and a map per case
    A = list(map(int, t)) if T > 100 and len(t) < 300000 else None
    p = 1
    out = []
    for _ in range(T):
        N = int(t[p])
        W = int(t[p + 1])
        p += 2
        e = p + 2 * N
        if N == 0 or W == 0:
            r = 0
        elif N * 1000000000000 <= W:
            r = sum(map(int, t[p + 1:e:2]))
        elif N <= 64 and N * W <= 4000:
            if A:
                ws = A[p:e:2]
                vs = A[p + 1:e:2]
            else:
                ws = list(map(int, t[p:e:2]))
                vs = list(map(int, t[p + 1:e:2]))
            if max(ws) <= W + 64:
                # an item a little heavier than W changes nothing in cap_dp (its shift
                # stays small), so no filtering here; a far heavier one would be costly
                r = sum(vs) if sum(ws) <= W else cap_dp(ws, vs, W)
            else:
                need('g')
                r = case(t, p, e, W)
        else:
            need('g')
            r = case(t, p, e, W)
        out.append(str(r))
        p = e
    fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    os.write(fd, ('\n'.join(out) + '\n').encode())
    os.close(fd)
    os._exit(0)


main()
