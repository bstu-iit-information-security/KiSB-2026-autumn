"""
Модуль 2. Протоколы: ECDH и EdDSA (Ed25519, RFC 8032).
Секретные скалярные умножения идут через модуль 3 (secure_multiply).
Проверка подписи использует публичные данные -> обычное multiply допустимо.
"""
import hashlib, secrets
import ec_algebra as ec
from ec_algebra import Q, Point, BASE
from ct_protect import secure_multiply, secure_base_multiply, ct_point_eq


def sha512(*parts):
    h = hashlib.sha512()
    for p_ in parts:
        h.update(p_)
    return h.digest()

def clamp(b32):
    a = int.from_bytes(b32, "little")
    a &= (1 << 254) - 8       # обнуляем 3 младших бита (кофактор 8) и старшие
    a |= (1 << 254)
    return a


# ---------------- ECDH ----------------
def ecdh_keygen():
    seed = secrets.token_bytes(32)
    d = clamp(sha512(seed)[:32])
    Qp = secure_base_multiply(d)
    return d, ec.encode(Qp)

def ecdh_shared(d, peer_pub_bytes):
    peer = ec.decode(peer_pub_bytes)
    if peer is None:
        raise ValueError("некорректный открытый ключ")
    K = secure_multiply(d, peer)
    x, _ = K.to_affine()
    return x                   # итоговый секрет -- координата x


# ---------------- EdDSA ----------------
def eddsa_keygen(seed32):
    h = sha512(seed32)
    a = clamp(h[:32])
    A = ec.encode(secure_base_multiply(a))
    return a, h[32:], A        # секретный скаляр, prefix, публичный ключ

def eddsa_sign(seed32, msg):
    a, prefix, A = eddsa_keygen(seed32)
    r = int.from_bytes(sha512(prefix, msg), "little") % Q         # детерминированный nonce
    R = ec.encode(secure_base_multiply(r))
    k = int.from_bytes(sha512(R, A, msg), "little") % Q
    S = (r + k * a) % Q
    return R + S.to_bytes(32, "little")

def eddsa_verify(pub, msg, sig):
    if len(sig) != 64 or len(pub) != 32:
        return False
    Rb, Sb = sig[:32], sig[32:]
    S = int.from_bytes(Sb, "little")
    if S >= Q:
        return False
    A, R = ec.decode(pub), ec.decode(Rb)
    if A is None or R is None:
        return False
    k = int.from_bytes(sha512(Rb, pub, msg), "little") % Q
    left  = ec.multiply(8 * S, BASE)                               # 8*S*G
    right = ec.add(ec.multiply(8, R), ec.multiply(8 * k, A))       # 8*R + 8*k*A
    return ec.equal(left, right)
