import secrets

from ec_algebra import (add, multiply, to_affine, from_affine, generator,
                        on_curve_affine)
from ct_secure import secure_multiply, secure_compare

HEX_LEN = 64     


def i2h(x):
    return format(x, "064x")


def h2i(s):
    return int(s, 16)


def random_scalar(curve):
    while True:
        d = secrets.randbits(curve.nbits)
        if 0 < d < curve.q:
            return d


def public_key(d, curve):
    Q = to_affine(secure_multiply(d, generator(curve), curve), curve)
    return i2h(Q[0]), i2h(Q[1])


def generate_keypair(curve, d_hex=None):
    d = h2i(d_hex) if d_hex else random_scalar(curve)
    if not 0 < d < curve.q:
        raise ValueError("секретный ключ должен лежать в (0, q)")
    return i2h(d), public_key(d, curve)


def check_public_key(Q_hex, curve):
    x, y = h2i(Q_hex[0]), h2i(Q_hex[1])
    if not (0 <= x < curve.p and 0 <= y < curve.p):
        return False
    if not on_curve_affine(x, y, curve):
        return False
    return multiply(curve.q, from_affine(x, y), curve).Z == 0


def ecdh_shared_secret(d_hex, Q_peer_hex, curve):
    if not check_public_key(Q_peer_hex, curve):
        raise ValueError("недопустимый открытый ключ собеседника")
    d = h2i(d_hex)
    Q = from_affine(h2i(Q_peer_hex[0]), h2i(Q_peer_hex[1]))
    K = to_affine(secure_multiply(d, Q, curve), curve)
    if K is None:
        raise ValueError("получена бесконечно удалённая точка")
    return i2h(K[0])


def _hash_to_e(e_hex, curve):
    e = h2i(e_hex) % curve.q
    return 1 if e == 0 else e         


def sign(d_hex, e_hex, curve, k_hex=None):
    d = h2i(d_hex)
    e = _hash_to_e(e_hex, curve)
    G = generator(curve)
    while True:
        k = h2i(k_hex) if k_hex else random_scalar(curve)
        if not 0 < k < curve.q:
            raise ValueError("k должно лежать в (0, q)")
        C = to_affine(secure_multiply(k, G, curve), curve)
        r = C[0] % curve.q
        if r != 0:
            s = (r * d + k * e) % curve.q
            if s != 0:
                return i2h(r), i2h(s)
        if k_hex:
            raise ValueError("заданное k даёт r = 0 или s = 0")


def verify(Q_hex, e_hex, sig_hex, curve):
    r, s = h2i(sig_hex[0]), h2i(sig_hex[1])
    q = curve.q
    if not (0 < r < q and 0 < s < q):
        return False
    if not check_public_key(Q_hex, curve):
        return False
    e = _hash_to_e(e_hex, curve)
    v = pow(e, q - 2, q)
    z1 = s * v % q
    z2 = (-r * v) % q
    Q = from_affine(h2i(Q_hex[0]), h2i(Q_hex[1]))
    C = add(multiply(z1, generator(curve), curve), multiply(z2, Q, curve), curve)
    Ca = to_affine(C, curve)
    if Ca is None:
        return False
    return bool(secure_compare(Ca[0] % q, r))
