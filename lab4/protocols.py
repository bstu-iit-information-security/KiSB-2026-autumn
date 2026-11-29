"""Модуль 2: протокол ECDH и формулы подписи из методички."""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass

if __package__:
    from .constant_time import secure_multiply
    from .ec_algebra import Curve, Point, is_on_curve, mod_inv, point_add
else:  # Поддержка запуска файлов напрямую из каталога проекта.
    from constant_time import secure_multiply
    from ec_algebra import Curve, Point, is_on_curve, mod_inv, point_add


@dataclass(frozen=True, slots=True)
class KeyPair:
    private: int
    public: Point


@dataclass(frozen=True, slots=True)
class Signature:
    r: int
    s: int


def generate_private_key(curve: Curve) -> int:
    """Сгенерировать секретный скаляр в диапазоне [1, n-1] с помощью системного ГСЧ."""
    return secrets.randbelow(curve.n - 1) + 1


def generate_keypair(curve: Curve, private: int | None = None) -> KeyPair:
    """Сгенерировать пару ключей; заданный private предназначен для тестов."""
    d = generate_private_key(curve) if private is None else private
    if not 1 <= d < curve.n:
        raise ValueError("Секретный ключ должен удовлетворять условию 1 <= d < n")
    public = secure_multiply(curve, d, Point(curve.gx, curve.gy))
    if public.infinity or not is_on_curve(curve, public):
        raise RuntimeError("Сгенерированный открытый ключ не прошёл проверку")
    return KeyPair(d, public)


def validate_public_key(curve: Curve, public: Point) -> None:
    if public.infinity:
        raise ValueError("Открытый ключ не должен быть бесконечно удалённой точкой")
    if not is_on_curve(curve, public):
        raise ValueError("Открытый ключ не принадлежит заданной кривой")
    # Проверяем принадлежность точки подгруппе, порождённой базовой точкой G.
    if not secure_multiply(curve, curve.n, public).infinity:
        raise ValueError("Открытый ключ не принадлежит подгруппе, порождённой G")


def ecdh_shared_secret(curve: Curve, private: int, peer_public: Point) -> bytes:
    """Вернуть координату x общей точки ECDH в виде массива фиксированной длины."""
    if not 1 <= private < curve.n:
        raise ValueError("Секретный ключ должен удовлетворять условию 1 <= d < n")
    validate_public_key(curve, peer_public)
    shared = secure_multiply(curve, private, peer_public)
    if shared.infinity:
        raise ValueError("Протокол ECDH вернул бесконечно удалённую точку")
    width = (curve.p.bit_length() + 7) // 8
    return shared.x.to_bytes(width, "big")


def _message_scalar(curve: Curve, message: bytes) -> int:
    """Вычислить e = Hash(M) mod n; нулевое значение заменить единицей."""
    digest = hashlib.sha256(message).digest()
    e = int.from_bytes(digest, "big") % curve.n
    return e if e != 0 else 1


def sign_stb_style(curve: Curve, private: int, message: bytes) -> Signature:
    """Создать подпись по формулам (r, s), приведённым в методичке.

    r = x(kG) mod n
    s = (r*d + k*e) mod n

    Для каждой подписи генерируется новое криптографически стойкое случайное k.
    """
    if not 1 <= private < curve.n:
        raise ValueError("Секретный ключ должен удовлетворять условию 1 <= d < n")
    e = _message_scalar(curve, message)
    base = Point(curve.gx, curve.gy)

    while True:
        k = secrets.randbelow(curve.n - 1) + 1
        ephemeral = secure_multiply(curve, k, base)
        r = ephemeral.x % curve.n
        if r == 0:
            continue
        s = (r * private + k * e) % curve.n
        if s == 0:
            continue
        return Signature(r, s)


def verify_stb_style(curve: Curve, public: Point, message: bytes, signature: Signature) -> bool:
    """Проверить подпись по формулам проверки из методички."""
    try:
        validate_public_key(curve, public)
    except ValueError:
        return False

    r, s = signature.r, signature.s
    if not (0 < r < curve.n and 0 < s < curve.n):
        return False

    e = _message_scalar(curve, message)
    try:
        v = mod_inv(e, curve.n)
    except ValueError:
        return False

    z1 = (s * v) % curve.n
    z2 = (-r * v) % curve.n
    base = Point(curve.gx, curve.gy)
    check = point_add(
        curve,
        secure_multiply(curve, z1, base),
        secure_multiply(curve, z2, public),
    )
    if check.infinity:
        return False
    return check.x % curve.n == r
