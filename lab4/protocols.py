"""Модуль 2. ECDH и ЭЦП ГОСТ Р 34.10-2012."""

import secrets
import ec
import secure


def gen_keypair(c, d=None):
    if d is None:
        d = secrets.randbelow(c.q - 1) + 1
    return d, secure.secure_multiply(c, d, c.G)


def ecdh(c, d, Q_other):
    if not secure.on_curve(c, Q_other):
        raise secure.FaultError("чужой ключ не лежит на кривой")
    K = secure.secure_multiply(c, d, Q_other)
    return K.x


def sign(c, d, Q, e, k=None, tamper=None):
    secure.validate_keypair(c, d, Q)
    e %= c.q
    if e == 0:
        e = 1
    while True:
        kk = k if k is not None else secrets.randbelow(c.q - 1) + 1
        C = secure.secure_multiply(c, kk, c.G, tamper)
        r = C.x % c.q
        s = (r * d + kk * e) % c.q
        if r != 0 and s != 0:
            return r, s
        if k is not None:
            raise ValueError("плохое k")


def verify(c, Q, e, r, s):
    if not (0 < r < c.q and 0 < s < c.q):
        return False
    e %= c.q
    if e == 0:
        e = 1
    v = pow(e, -1, c.q)
    z1 = s * v % c.q
    z2 = -r * v % c.q
    C = ec.add(c, ec.multiply(c, z1, c.G), ec.multiply(c, z2, Q))
    return not C.inf and C.x % c.q == r
