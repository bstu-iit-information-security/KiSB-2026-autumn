from ec import G, q, mul, add
from ct import gen_k


def keygen():
    d = gen_k()

    return d, mul(d, G)


def ecdh(d, Q):
    return mul(d, Q)[0]


def sign(e, d):
    e = e % q or 1

    while True:
        k = gen_k()
        C = mul(k, G)
        r = C[0] % q
        s = (r * d + k * e) % q

        if r != 0 and s != 0:
            return r, s


def verify(e, sig, Q):
    r, s = sig

    if not (0 < r < q and 0 < s < q):
        return False

    e = e % q or 1
    v = pow(e, -1, q)
    z1 = s * v % q
    z2 = -r * v % q
    C = add(mul(z1, G), mul(z2, Q))

    return C is not None and C[0] % q == r
