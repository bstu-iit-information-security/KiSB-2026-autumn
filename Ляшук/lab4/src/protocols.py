# protocols.py
# Модуль 2: Криптографические протоколы (ECDH и Ed25519)

import hashlib
import secrets

from ec_math import (
    L, BASE, IDENTITY,
    add, scalar_mult_public,
    encode_point, decode_point,
    point_equal, to_affine
)
from constant_time import secure_scalar_mult


def _expand_seed(seed: bytes) -> tuple[int, bytes]:
    """Развертывание 32-байтного seed по RFC 8032 (клампинг секретного скаляра a и префикс)."""
    if len(seed) != 32:
        raise ValueError("Seed должен содержать 32 байта")

    h = hashlib.sha512(seed).digest()
    a_bytes = bytearray(h[:32])
    a_bytes[0] &= 248
    a_bytes[31] &= 63
    a_bytes[31] |= 64

    a = int.from_bytes(a_bytes, "little")
    prefix = h[32:]
    return a, prefix


def public_key(seed: bytes) -> bytes:
    """Вычисление 32-байтного открытого ключа Ed25519 (Constant-Time)."""
    a, _ = _expand_seed(seed)
    A_point = secure_scalar_mult(a, BASE)
    return encode_point(A_point)


def sign(seed: bytes, message: bytes) -> bytes:
    """Формирование 64-байтной цифровой подписи Ed25519 (R || S) с Constant-Time защитой."""
    a, prefix = _expand_seed(seed)
    A_bytes = encode_point(secure_scalar_mult(a, BASE))

    r = int.from_bytes(hashlib.sha512(prefix + message).digest(), "little") % L
    R_bytes = encode_point(secure_scalar_mult(r, BASE))

    k = int.from_bytes(hashlib.sha512(R_bytes + A_bytes + message).digest(), "little") % L
    S = (r + k * a) % L

    return R_bytes + S.to_bytes(32, "little")


def verify(public: bytes, message: bytes, signature: bytes) -> bool:
    """Проверка цифровой подписи Ed25519: [S]G == R + [h]A."""
    if len(public) != 32 or len(signature) != 64:
        return False

    try:
        R_bytes = signature[:32]
        S = int.from_bytes(signature[32:], "little")

        if S >= L:
            return False

        A = decode_point(public)
        R = decode_point(R_bytes)

        k = int.from_bytes(hashlib.sha512(R_bytes + public + message).digest(), "little") % L

        left = scalar_mult_public(S, BASE)
        right = add(R, scalar_mult_public(k, A))

        return point_equal(left, right)
    except (ValueError, ZeroDivisionError):
        return False


def ecdh_generate_keys() -> tuple[int, bytes]:
    """Генерация эфемерной пары ключей (d, Q) для протокола ECDH."""
    private = secrets.randbelow(L - 1) + 1
    public = encode_point(secure_scalar_mult(private, BASE))
    return private, public


def ecdh_shared_secret(private: int, peer_public: bytes) -> bytes:
    """Вычисление общего секрета ECDH (32 байта координаты X в little-endian hex)."""
    peer_point = decode_point(peer_public)
    shared_point = secure_scalar_mult(private, peer_point)

    if point_equal(shared_point, IDENTITY):
        raise ValueError("Получена нейтральная точка")

    x, _ = to_affine(shared_point)
    return x.to_bytes(32, "little")