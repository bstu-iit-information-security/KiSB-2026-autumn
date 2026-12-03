"""Модуль 1. Алгебра кривой Эдвардса Ed25519 (проективные координаты).

Кривая: a*x^2 + y^2 = 1 + d*x^2*y^2 (mod p), a = -1.
Точка хранится как (X, Y, Z), x = X/Z, y = Y/Z. Нейтральный элемент: (0, 1, 1).
Все параметры заданы hex-строками.
"""

P = int("7fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffed", 16)
Q = int("1000000000000000000000000000000014def9dea2f79cd65812631a5cf5d3ed", 16)
D = int("52036cee2b6ffe738cc740797779e89800700a4d4141d8ab75eb4dca135978a3", 16)
A = P - 1  # a = -1 mod p
GX = int("216936d3cd6e53fec0a4e231fdd6dc5c692cc7609525a7b2c9562d608f25d51a", 16)
GY = int("6666666666666666666666666666666666666666666666666666666666666658", 16)

# Счётчики операций (нужны только для демонстрации в отчёте)
OPS = {"add": 0, "double": 0}


class Point:
    """Точка в фиксированной структуре из трёх координат, без вложенных контейнеров."""
    __slots__ = ("X", "Y", "Z")

    def __init__(self, X, Y, Z):
        self.X, self.Y, self.Z = X, Y, Z

    def __repr__(self):
        return f"Point(X={self.X:064x}, Y={self.Y:064x}, Z={self.Z:064x})"


def identity():
    return Point(0, 1, 1)


def generator():
    return Point(GX, GY, 1)


def inv(a):
    """Обратный элемент по малой теореме Ферма: a^(p-2) mod p."""
    return pow(a, P - 2, P)


def _add(P1, P2):
    """Единая формула сложения: работает и для P1 == P2, и для нейтрального элемента."""
    A_ = P1.Z * P2.Z % P
    B = A_ * A_ % P
    C = P1.X * P2.X % P
    D_ = P1.Y * P2.Y % P
    E = D * C % P * D_ % P
    F = (B - E) % P
    G = (B + E) % P
    X3 = A_ * F % P * ((P1.X + P1.Y) * (P2.X + P2.Y) - C - D_) % P
    Y3 = A_ * G % P * (D_ - A * C) % P
    Z3 = F * G % P
    return Point(X3, Y3, Z3)


def add(P1, P2):
    OPS["add"] += 1
    return _add(P1, P2)


def double(P1):
    OPS["double"] += 1
    return _add(P1, P1)


def to_affine(P1):
    zi = inv(P1.Z)
    return P1.X * zi % P, P1.Y * zi % P


def on_curve(P1):
    """(-X^2 + Y^2) Z^2 == Z^4 + d X^2 Y^2 (mod p)."""
    X2, Y2, Z2 = P1.X * P1.X % P, P1.Y * P1.Y % P, P1.Z * P1.Z % P
    return (A * X2 + Y2) * Z2 % P == (Z2 * Z2 + D * X2 % P * Y2) % P


def scalar_mult_public(k, P1):
    """Классический Double-and-Add. Только для ПУБЛИЧНЫХ скаляров (проверка подписи, подгруппы)."""
    R = identity()
    for i in range(k.bit_length() - 1, -1, -1):
        R = double(R)
        if (k >> i) & 1:
            R = add(R, P1)
    return R


def in_subgroup(P1):
    """q*P == O  <=>  X == 0 и Y == Z."""
    R = scalar_mult_public(Q, P1)
    return R.X % P == 0 and (R.Y - R.Z) % P == 0


def sqrt_mod(a):
    """Квадратный корень по модулю p (p = 5 mod 8). Возвращает None, если корня нет."""
    x = pow(a, (P + 3) // 8, P)
    if (x * x - a) % P != 0:
        x = x * pow(2, (P - 1) // 4, P) % P
    if (x * x - a) % P != 0:
        return None
    return x


def encode(P1):
    x, y = to_affine(P1)
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def decode(b):
    """Декомпрессия: y и знак x -> точка. None при ошибке."""
    if len(b) != 32:
        return None
    v = int.from_bytes(b, "little")
    sign, y = v >> 255, v & ((1 << 255) - 1)
    if y >= P:
        return None
    u = (y * y - 1) % P
    w = (D * y % P * y + 1) % P
    x = sqrt_mod(u * inv(w) % P)
    if x is None or (x == 0 and sign == 1):
        return None
    if (x & 1) != sign:
        x = P - x
    return Point(x, y, 1)
