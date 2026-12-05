import secrets
from curve import G, q
from wnaf import mul_wnaf


def keygen():
    d = secrets.randbelow(q - 1) + 1
    return d, mul_wnaf(d, G)


def ecdh(d, Q):
    return mul_wnaf(d, Q)[0]


def sign(e, d):
    e %= q
    while True:
        k = secrets.randbelow(q - 1) + 1
        r = mul_wnaf(k, G)[0] % q
        if r == 0:
            continue
        s = pow(k, -1, q) * (e + r * d) % q
        if s:
            return r, s


def verify(e, sig, Q):
    r, s = sig
    if not (0 < r < q and 0 < s < q):
        return False
    w = pow(s, -1, q)
    from curve import add
    C = add(mul_wnaf(e % q * w % q, G), mul_wnaf(r * w % q, Q))
    return not C[2] and C[0] % q == r
