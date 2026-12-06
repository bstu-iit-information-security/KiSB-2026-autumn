# Модуль 2: ECDH и ЭЦП СТБ 34.101.45
import secrets
from jacobi import G, Q
from fixwin import mul_fixed


def keygen():
    d = secrets.randbelow(Q - 1) + 1
    return d, mul_fixed(d, G)


def ecdh(d, pub):
    return mul_fixed(d, pub).to_affine()[0]     # x-координата общего секрета


def sign(e, d):
    e = e % Q or 1
    while True:
        k = secrets.randbelow(Q - 1) + 1
        r = mul_fixed(k, G).to_affine()[0] % Q
        s = (r * d + k * e) % Q
        if r and s:
            return r, s


def verify(e, sig, pub):
    r, s = sig
    if not (0 < r < Q and 0 < s < Q):
        return False
    e = e % Q or 1
    v = pow(e, -1, Q)
    z1, z2 = s * v % Q, -r * v % Q
    C = mul_fixed(z1, G).add(mul_fixed(z2, pub))
    return not C.is_inf() and C.to_affine()[0] % Q == r
