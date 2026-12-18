"""
Модуль 1: Алгебра эллиптической кривой Эдвардса (Ed25519) в проективных координатах (X, Y, Z).
Уравнение кривой: a * x^2 + y^2 ≡ 1 + d * x^2 * y^2 (mod p)
где a = -1 mod p, p = 2^255 - 19.
Все параметры заданы напрямую в шестнадцатеричном виде.
"""

from dataclasses import dataclass

# Параметры кривой Ed25519 (RFC 8032) в сыром Hex-виде
P = int("7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFED", 16)
Q = int("1000000000000000000000000000000014DEF9DEA2F79CD65812631A5CF5D3ED", 16)
A = P - 1  # a = -1 mod p
D = int("52036CEE2B6FFE738CC740797779E89800700A4D4141D8AB75EB4DCA135978A3", 16)

# Базовая точка G в аффинных координатах (x, y)
GX = int("216936D3CD6E53FEC0A4E231FDD6DC5C692CC7609525A7B2C9562D608F25D51A", 16)
GY = int("6666666666666666666666666666666666666666666666666666666666666658", 16)


@dataclass(frozen=True, slots=True)
class Point:
    """Неизменяемая структура точки в проективных координатах (X, Y, Z)."""
    X: int
    Y: int
    Z: int


# Нейтральный элемент (точка на бесконечности) в проективных координатах: (0, 1, 1)
INFINITY = Point(0, 1, 1)
BASE_POINT = Point(GX, GY, 1)


def mod_inv(x: int, mod: int = P) -> int:
    """Модульная инверсия через малую теорему Ферма: x^(mod-2) mod mod (Constant-time возведение)."""
    return pow(x % mod, mod - 2, mod)


def to_affine(pt: Point) -> tuple[int, int]:
    """Перевод проективных координат (X, Y, Z) в аффинные (x, y)."""
    z_inv = mod_inv(pt.Z, P)
    return (pt.X * z_inv) % P, (pt.Y * z_inv) % P


def is_on_curve(pt: Point) -> bool:
    """Проверка принадлежности точки кривой: (a*X^2 + Y^2)*Z^2 ≡ Z^4 + d*X^2*Y^2 (mod p)."""
    x2 = (pt.X * pt.X) % P
    y2 = (pt.Y * pt.Y) % P
    z2 = (pt.Z * pt.Z) % P
    lhs = ((A * x2 + y2) * z2) % P
    rhs = (z2 * z2 + D * x2 * y2) % P
    return lhs == rhs


def unified_add(p1: Point, p2: Point) -> Point:
    """
    Единая полная формула сложения и удвоения точек (Unified Addition Formula)
    для скрученных кривых Эдвардса в проективных координатах (X, Y, Z).
    Отсутствуют условные ветвления (if p1 == p2), что устраняет SPA-утечку.
    """
    a_val = (p1.Z * p2.Z) % P
    b_val = (a_val * a_val) % P
    c_val = (p1.X * p2.X) % P
    d_val = (p1.Y * p2.Y) % P
    e_val = (D * c_val * d_val) % P
    f_val = (b_val - e_val) % P
    g_val = (b_val + e_val) % P

    x3 = (a_val * f_val * (((p1.X + p1.Y) * (p2.X + p2.Y) - c_val - d_val) % P)) % P
    y3 = (a_val * g_val * ((d_val - A * c_val) % P)) % P
    z3 = (f_val * g_val) % P
    return Point(x3, y3, z3)


def double(p1: Point) -> Point:
    """Удвоение точки через единую полную формулу сложения."""
    return unified_add(p1, p1)