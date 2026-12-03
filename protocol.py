"""Модуль 2. ECDH и EdDSA (Ed25519, RFC 8032)."""
import hashlib
import secrets
from curve import (Q, generator, add, scalar_mult_public, to_affine, encode,
                   decode, on_curve, in_subgroup)
from ct import secure_multiply, ct_point_eq


def sha512(*parts):
    return hashlib.sha512(b"".join(parts)).digest()


# ---------- ECDH ----------
def ecdh_keypair():
    d = secrets.randbelow(Q - 1) + 1          # 1 <= d <= q-1
    return d, secure_multiply(d, generator())


def ecdh_shared(d, Qpub):
    """K = d * Q. Входная точка проверяется (кривая и подгруппа)."""
    if not on_curve(Qpub) or not in_subgroup(Qpub):
        raise ValueError("некорректный открытый ключ")
    return secure_multiply(d, Qpub)


# ---------- EdDSA ----------
def _expand(seed):
    h = sha512(seed)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8                        # clamp: сбросить 3 младших бита и бит 255
    a |= 1 << 254                              # установить бит 254
    return a, h[32:]


def public_key(seed):
    a, _ = _expand(seed)
    return encode(secure_multiply(a, generator()))


def sign(seed, msg):
    a, prefix = _expand(seed)
    A = encode(secure_multiply(a, generator()))
    r = int.from_bytes(sha512(prefix, msg), "little") % Q
    R = encode(secure_multiply(r, generator()))
    h = int.from_bytes(sha512(R, A, msg), "little") % Q
    S = (r + h * a) % Q
    return R + S.to_bytes(32, "little")


def verify(pub, msg, sig):
    """S*G == R + h*A (все данные публичные, Double-and-Add допустим)."""
    if len(sig) != 64:
        return False
    Rp, Ap = decode(sig[:32]), decode(pub)
    S = int.from_bytes(sig[32:], "little")
    if Rp is None or Ap is None or S >= Q:
        return False
    h = int.from_bytes(sha512(sig[:32], pub, msg), "little") % Q
    left = scalar_mult_public(S, generator())
    right = add(Rp, scalar_mult_public(h, Ap))
    return bool(ct_point_eq(left, right))
