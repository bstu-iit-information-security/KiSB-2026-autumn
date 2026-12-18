# Модуль 2: Криптографические протоколы (ECDH и ECDSA)
# Использует Модуль 1 (ec_math) и Модуль 3 (constant_time)

import hashlib

from ec_math import (
    Point, G_POINT, Q_ORDER, P_MOD,
    point_add, mod_inv, scalar_mul_basic, is_on_curve
)
from constant_time import scalar_mul_wnaf_ct


def hash_message(msg_bytes: bytes) -> int:
    # e = SHA-256(M) mod q
    digest = hashlib.sha256(msg_bytes).digest()
    return int.from_bytes(digest, "big") % Q_ORDER


def generate_keypair(d: int):
    # Q = d * G (через Constant-time WNAF)
    if not (0 < d < Q_ORDER):
        raise ValueError("Секретный ключ d должен быть 0 < d < q")
    Q = scalar_mul_wnaf_ct(d, G_POINT)
    return d, Q


def ecdh_compute_secret(priv_d: int, pub_Q: Point) -> int:
    # K = d * Q; берём x-координату как общий секрет
    K = scalar_mul_wnaf_ct(priv_d, pub_Q)
    if K.inf:
        raise ValueError("Общий секрет — точка на бесконечности")
    return K.x


def ecdsa_sign(e: int, d: int, k: int):
    # Подпись (r, s) по ECDSA
    if not (0 < k < Q_ORDER):
        raise ValueError("Эфемерный ключ k вне диапазона")
    C = scalar_mul_wnaf_ct(k, G_POINT)
    r = C.x % Q_ORDER
    if r == 0:
        raise ValueError("r = 0, выберите другое k")
    k_inv = mod_inv(k, Q_ORDER)
    s = (k_inv * (e + r * d)) % Q_ORDER
    if s == 0:
        raise ValueError("s = 0, выберите другое k")
    return r, s


def ecdsa_verify(e: int, r: int, s: int, Q: Point) -> bool:
    # Проверка подписи (r, s)
    if not (0 < r < Q_ORDER and 0 < s < Q_ORDER):
        return False
    if Q.inf or not is_on_curve(Q):
        return False

    w = mod_inv(s, Q_ORDER)
    u1 = (e * w) % Q_ORDER
    u2 = (r * w) % Q_ORDER

    C1 = scalar_mul_basic(u1, G_POINT)
    C2 = scalar_mul_basic(u2, Q)
    C_prime = point_add(C1, C2)

    if C_prime.inf:
        return False
    return (C_prime.x % Q_ORDER) == r