"""
Модуль 2: Криптографические протоколы (ECDH и ЭЦП по схеме СТБ 34.101.45).

Использует:
- Модуль 1 (ecc_math.py): параметры кривой Вейерштрасса, арифметика GF(p) и точки Point.
- Модуль 3 (ct_security.py): защищённое скалярное умножение secure_multiply
  с ослеплением точки (Point Blinding) и Constant-Time примитивами.

Ограничения ввода/вывода:
- Работает исключительно с сырыми шестнадцатеричными строками (hex).
- Никакого парсинга PEM, DER, ASN.1 или X.509.
"""

import hashlib
from typing import Optional, Tuple

from ct_security import (
    ct_compare_bytes,
    ct_generate_scalar,
    secure_compare,
    secure_multiply,
)
from ecc_math import EllipticCurve, Point, mod_inv


def _int_to_hex64(val: int) -> str:
    """Преобразование 256-битного числа в 64-символьную шестнадцатеричную строку."""
    return f"{val:064x}"


def hash_hex_message(message_hex: str, curve: EllipticCurve) -> str:
    """
    Вычисление SHA-256 хэша от сырого сообщения (в hex) и приведение по модулю q.
    """
    msg_bytes = bytes.fromhex(message_hex)
    digest_int = int.from_bytes(hashlib.sha256(msg_bytes).digest(), "big") % curve.q
    if digest_int == 0:
        digest_int = 1
    return _int_to_hex64(digest_int)


def generate_keypair(curve: EllipticCurve) -> Tuple[str, Tuple[str, str]]:
    """
    Генерация ключевой пары (d_hex, (Qx_hex, Qy_hex)):
    - d вычисляется в постоянном времени в (0, q);
    - Q = d * G вычисляется через Point Blinding (secure_multiply).
    """
    d = ct_generate_scalar(curve.q)
    Q = secure_multiply(curve, d, curve.G)
    if Q.is_infinity or not curve.is_on_curve(Q):
        raise ValueError("Сгенерирован некорректный открытый ключ.")
    return _int_to_hex64(d), Q.to_hex_pair()


def ecdh_shared_secret(
    curve: EllipticCurve,
    priv_d_hex: str,
    peer_qx_hex: str,
    peer_qy_hex: str,
) -> Tuple[str, Tuple[str, str]]:
    """
    Протокол согласования ключей ECDH:
    1. Проверка валидности открытого ключа второй стороны (Q != O, Q in E).
    2. Вычисление K = d * Q_peer с использованием Point Blinding (secure_multiply).
    3. Возврат общего секрета (координата x точки K в hex) и полных координат K.
    """
    d = int(priv_d_hex, 16)
    if not (0 < d < curve.q):
        raise ValueError("Закрытый ключ d вне допустимого диапазона (0, q).")

    peer_Q = Point(int(peer_qx_hex, 16), int(peer_qy_hex, 16), False)
    if peer_Q.is_infinity or not curve.is_on_curve(peer_Q):
        raise ValueError("Открытый ключ собеседника не принадлежит эллиптической кривой.")

    shared_point = secure_multiply(curve, d, peer_Q)
    if shared_point.is_infinity:
        raise ValueError("Получена бесконечно удалённая точка общего секрета.")

    return _int_to_hex64(shared_point.x), shared_point.to_hex_pair()


def sign_hash_stb(
    curve: EllipticCurve,
    priv_d_hex: str,
    hash_e_hex: str,
    ephemeral_k_hex: Optional[str] = None,
) -> Tuple[str, str]:
    """
    Выработка электронной цифровой подписи по схеме СТБ 34.101.45:
    1. k <- (0, q) через Constant-Time генератор.
    2. C = k * G через Point Blinding (secure_multiply).
    3. r = C.x mod q (если r == 0, повтор).
    4. s = (r * d + k * e) mod q (если s == 0, повтор).
    Возвращает пару (r_hex, s_hex).
    """
    d = int(priv_d_hex, 16)
    e = int(hash_e_hex, 16) % curve.q
    if not (0 < d < curve.q):
        raise ValueError("Секретный ключ d должен лежать в (0, q).")
    if e == 0:
        raise ValueError("Хэш сообщения e mod q не должен быть равен нулю.")

    for _ in range(32):
        if ephemeral_k_hex is not None:
            k = int(ephemeral_k_hex, 16) % curve.q
        else:
            k = ct_generate_scalar(curve.q)

        if k == 0:
            if ephemeral_k_hex is not None:
                raise ValueError("Эфемерный ключ k не может быть равен нулю.")
            continue

        C = secure_multiply(curve, k, curve.G)
        r = C.x % curve.q
        if r == 0:
            if ephemeral_k_hex is not None:
                raise ValueError("Вычислено r == 0 для заданного k.")
            continue

        s = (r * d + k * e) % curve.q
        if s == 0:
            if ephemeral_k_hex is not None:
                raise ValueError("Вычислено s == 0 для заданного k.")
            continue

        return _int_to_hex64(r), _int_to_hex64(s)

    raise RuntimeError("Не удалось выработать ненулевую подпись (r, s).")


def verify_signature_stb(
    curve: EllipticCurve,
    pub_qx_hex: str,
    pub_qy_hex: str,
    hash_e_hex: str,
    r_hex: str,
    s_hex: str,
) -> Tuple[bool, str]:
    """
    Проверка электронной цифровой подписи по схеме СТБ 34.101.45:
    1. Проверка 0 < r, s < q и принадлежности Q кривой.
    2. v = e^(-1) mod q.
    3. z_1 = (s * v) mod q, z_2 = (-r * v) mod q.
    4. C' = z_1 * G + z_2 * Q.
    5. R = C'.x mod q; подпись верна, если R == r.

    Возвращает (is_valid, R_hex).
    """
    r = int(r_hex, 16)
    s = int(s_hex, 16)
    e = int(hash_e_hex, 16) % curve.q

    if not (0 < r < curve.q) or not (0 < s < curve.q) or e == 0:
        return False, "0" * 64

    Q = Point(int(pub_qx_hex, 16), int(pub_qy_hex, 16), False)
    if Q.is_infinity or not curve.is_on_curve(Q):
        return False, "0" * 64

    v = mod_inv(e, curve.q)
    z1 = (s * v) % curve.q
    z2 = (-r * v) % curve.q

    p1 = curve.multiply(z1, curve.G)
    p2 = curve.multiply(z2, Q)
    C_prime = curve.add(p1, p2)

    if C_prime.is_infinity:
        return False, "0" * 64

    R = C_prime.x % curve.q
    r_bytes = r.to_bytes(32, "big")
    R_bytes = R.to_bytes(32, "big")
    return ct_compare_bytes(R_bytes, r_bytes), _int_to_hex64(R)


def verify_ecdh_equality(secret_a_hex: str, secret_b_hex: str) -> bool:
    """Constant-time проверка совпадения общих секретов Алисы и Боба."""
    return ct_compare_bytes(bytes.fromhex(secret_a_hex), bytes.fromhex(secret_b_hex))


def verify_keypair_integrity(curve: EllipticCurve, priv_d_hex: str, pub_qx_hex: str, pub_qy_hex: str) -> bool:
    """Проверка соответствия Q == d * G (защита от Fault Injection)."""
    d = int(priv_d_hex, 16)
    Q = Point(int(pub_qx_hex, 16), int(pub_qy_hex, 16), False)
    expected_Q = secure_multiply(curve, d, curve.G)
    return secure_compare(Q, expected_Q)
