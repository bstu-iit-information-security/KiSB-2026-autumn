from curve import p, q, O, add, dbl

W = 4
M = 1 << W
LEN = q.bit_length() + 1


def wnaf(k):
    digits = []
    for _ in range(LEN):
        odd = k & 1
        d = k & (M - 1)
        d -= M * (d >> (W - 1))
        d *= odd
        k = (k - d) >> 1
        digits.append(d)
    return digits


def make_table(P):
    P2 = dbl(P)
    T = [O, P]
    for _ in range(M // 2 - 1):
        T.append(add(T[-1], P2))
    return T


def ct_lookup(T, idx):
    x = y = inf = 0
    for i, pt in enumerate(T):
        mask = -(((i ^ idx) - 1) >> 63 & 1)
        x ^= pt[0] & mask
        y ^= pt[1] & mask
        inf ^= pt[2] & mask
    return (x, y, inf)


def ct_neg(pt, sign):
    mask = -sign
    ny = (p - pt[1]) % p
    return (pt[0], pt[1] ^ ((pt[1] ^ ny) & mask), pt[2])


def mul_wnaf(k, P):
    T = make_table(P)
    R = O
    for d in reversed(wnaf(k)):
        R = dbl(R)
        sign = (d >> 8) & 1
        mag = (abs(d) + 1) >> 1
        R = add(R, ct_neg(ct_lookup(T, mag), sign))
    return R
