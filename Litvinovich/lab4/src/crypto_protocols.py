"""
Модуль 2: Криптографические протоколы (ECDH и EdDSA / Ed25519).
Использует модули ed25519_curve и ct_security.
"""

import hashlib
from ed25519_curve import (
    Point, BASE_POINT, Q, P, to_affine, unified_add,
)
from ct_security import secure_multiply, ct_equal


def point_to_hex(pt: Point) -> str:
    """Сериализация точки в сырой Hex (x || y) для вывода и хэширования."""
    x, y = to_affine(pt)
    return x.to_bytes(32, "big").hex().upper() + y.to_bytes(32, "big").hex().upper()


def _sha512_int(*parts: bytes) -> int:
    h = hashlib.sha512()
    for part in parts:
        h.update(part)
    return int.from_bytes(h.digest(), "little")


def _encode_point_bytes(pt: Point) -> bytes:
    x, y = to_affine(pt)
    return x.to_bytes(32, "big") + y.to_bytes(32, "big")


# ---------- Протокол ECDH ----------

def generate_keypair(secret_hex: str) -> tuple[int, Point]:
    """Генерация пары ключей (d, Q) из сырого 256-битного hex-секрета."""
    d = int(secret_hex, 16) % Q
    if d == 0:
        raise ValueError("Секретный ключ не может быть равен 0.")
    pub = secure_multiply(d, BASE_POINT)
    return d, pub


def ecdh_shared_secret(private_d: int, peer_public: Point) -> Point:
    """Вычисление общего секрета K = d * Q_peer."""
    return secure_multiply(private_d, peer_public)


# ---------- Схема ЭЦП EdDSA (Ed25519) ----------

def eddsa_sign(message: bytes, private_d: int, public_a: Point) -> tuple[Point, int]:
    """
    Детерминированная выработка подписи EdDSA:
    1) r = SHA-512(d_bytes || M) mod q
    2) R = r * G
    3) h = SHA-512(R || A || M) mod q
    4) S = (r + h * d) mod q
    """
    d_bytes = private_d.to_bytes(32, "big")
    r = _sha512_int(d_bytes, message) % Q
    r_point = secure_multiply(r, BASE_POINT)
    h = _sha512_int(_encode_point_bytes(r_point), _encode_point_bytes(public_a), message) % Q
    s = (r + h * private_d) % Q
    return r_point, s


def eddsa_verify(message: bytes, signature: tuple[Point, int], public_a: Point) -> bool:
    """
    Проверка подписи EdDSA:
    1) h = SHA-512(R || A || M) mod q
    2) Проверка S * G == R + h * A
    """
    r_point, s = signature
    if not (0 < s < Q):
        return False
    h = _sha512_int(_encode_point_bytes(r_point), _encode_point_bytes(public_a), message) % Q
    left = secure_multiply(s, BASE_POINT)
    right = unified_add(r_point, secure_multiply(h, public_a))
    lx, ly = to_affine(left)
    rx, ry = to_affine(right)
    return ct_equal(lx, rx) and ct_equal(ly, ry)