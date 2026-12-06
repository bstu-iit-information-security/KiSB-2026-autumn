"""Raw prehashed GOST R 34.10-2012 signatures and ECDH."""
from secrets import randbelow
from blinding import blinded_multiply
from curve import G, Q, add, from_affine, multiply


def digest_scalar(digest):
    if len(digest) != 32:
        raise ValueError("Требуется 32-байтовый хэш в порядке RFC 7091 §7")
    return int.from_bytes(digest, "big") % Q or 1


def public_key(private):
    return blinded_multiply(private, G).affine()


def shared_secret(private, peer_x, peer_y):
    return blinded_multiply(private, from_affine(peer_x, peer_y)).affine()[0]


def sign(digest, private, *, test_nonce=None):
    e = digest_scalar(digest)
    if not 0 < private < Q:
        raise ValueError("Закрытый ключ вне диапазона")
    while True:
        k = test_nonce if test_nonce is not None else randbelow(Q - 1) + 1
        x, _ = blinded_multiply(k, G).affine()
        r = x % Q
        s = (r*private + k*e) % Q
        if r and s:
            return r, s
        if test_nonce is not None:
            raise ValueError("Контрольное значение k дало вырожденную подпись")


def verify(digest, public_x, public_y, r, s):
    if not (0 < r < Q and 0 < s < Q):
        return False
    try:
        public = from_affine(public_x, public_y)
        v = pow(digest_scalar(digest), -1, Q)
    except ValueError:
        return False
    point = add(multiply(s*v % Q, G), multiply(-r*v % Q, public))
    return bool(point.z) and point.affine()[0] % Q == r
