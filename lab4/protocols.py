# protocols.py
# ECDH и ECDSA поверх модуля алгебры. Все секретные скалярные умножения
# выполняются через constant-time лестницу Монтгомери.

import hashlib
import secrets
from ec_algebra import (
    CurveParams, Point, INFINITY,
    mod_add, mod_sub, mod_mul,
    scalar_mult_double_and_add,
)
from constant_time import ct_mod_inv_fermat, ct_scalar_mult_montgomery_ladder

# ---------- ECDH ----------

def ecdh_generate_keypair(cp: CurveParams) -> tuple:
    """Возвращает (d, Q=d*G). d — секрет, Q — открытый ключ."""
    # rejection sampling: генерируем d в (0, q)
    while True:
        d = secrets.randbelow(cp.q - 1) + 1
        if 1 <= d < cp.q:
            break
    Q = ct_scalar_mult_montgomery_ladder(d, Point(cp.Gx, cp.Gy), cp)
    return d, Q

def ecdh_shared_secret(d: int, Q_peer: Point, cp: CurveParams) -> int:
    """Общий секрет = x-координата d*Q_peer."""
    K = ct_scalar_mult_montgomery_ladder(d, Q_peer, cp)
    if K.is_infinity():
        raise ValueError("Общий секрет — точка на бесконечности")
    return K.x

# ---------- ECDSA ----------

def _hash_to_int(msg: bytes, q: int) -> int:
    h = hashlib.sha256(msg).digest()
    e = int.from_bytes(h, "big")
    return e % q

def ecdsa_sign(msg: bytes, d: int, cp: CurveParams) -> tuple:
    """Подпись ECDSA. k генерируется rejection sampling'ом.
    Скалярное умножение k*G и инверсия k^{-1} — constant-time."""
    e = _hash_to_int(msg, cp.q)
    G = Point(cp.Gx, cp.Gy)
    while True:
        k = secrets.randbelow(cp.q - 1) + 1
        if not (1 <= k < cp.q):
            continue
        C = ct_scalar_mult_montgomery_ladder(k, G, cp)
        if C.is_infinity():
            continue
        r = C.x % cp.q
        if r == 0:
            continue
        k_inv = ct_mod_inv_fermat(k, cp.q)  # constant-time инверсия
        s = mod_mul(k_inv, mod_add(e, mod_mul(r, d, cp.q), cp.q), cp.q)
        if s == 0:
            continue
        return r, s

def ecdsa_verify(msg: bytes, r: int, s: int, Q: Point, cp: CurveParams) -> bool:
    """Верификация ECDSA. Входные данные публичны — Double-and-Add допустим."""
    if not (1 <= r < cp.q and 1 <= s < cp.q):
        return False
    e = _hash_to_int(msg, cp.q)
    w = ct_mod_inv_fermat(s, cp.q)  # s^{-1} mod q
    u1 = mod_mul(e, w, cp.q)
    u2 = mod_mul(r, w, cp.q)
    G = Point(cp.Gx, cp.Gy)
    C1 = scalar_mult_double_and_add(u1, G, cp)
    C2 = scalar_mult_double_and_add(u2, Q, cp)
    from ec_algebra import point_add
    C = point_add(C1, C2, cp)
    if C.is_infinity():
        return False
    return (C.x % cp.q) == r