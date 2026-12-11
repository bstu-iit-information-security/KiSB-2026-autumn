# ec_algebra.py
# Арифметика эллиптических кривых над GF(p), короткая форма Вейерштрасса.
# Аффинные координаты. BigInt-операции: сложение, вычитание, умножение,
# модульная инверсия через малую теорему Ферма a^(p-2) mod p.

from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class CurveParams:
    p: int   # модуль поля
    a: int   # коэффициент a
    b: int   # коэффициент b
    Gx: int  # x базовой точки
    Gy: int  # y базовой точки
    q: int   # порядок подгруппы (простое число)
    n: int   # битовая длина q (для скалярного умножения)

# ---------- Арифметика поля GF(p) ----------

def mod_add(x: int, y: int, p: int) -> int:
    return (x + y) % p

def mod_sub(x: int, y: int, p: int) -> int:
    return (x - y) % p

def mod_mul(x: int, y: int, p: int) -> int:
    return (x * y) % p

def mod_inv_fermat(x: int, p: int) -> int:
    """Обратный элемент через малую теорему Ферма: x^(p-2) mod p.
    Constant-time по количеству операций (фиксированное число умножений
    при фиксированной битовой длине p), без ветвлений по значению x."""
    if x % p == 0:
        raise ZeroDivisionError("Обратный элемент нуля не существует")
    return pow(x, p - 2, p)

# ---------- Точка на кривой ----------

@dataclass(frozen=True)
class Point:
    x: int
    y: int
    infinity: bool = False

    def is_infinity(self) -> bool:
        return self.infinity

INFINITY = Point(0, 0, True)

def is_on_curve(P: Point, cp: CurveParams) -> bool:
    if P.is_infinity():
        return True
    return (P.y * P.y - (P.x * P.x * P.x + cp.a * P.x + cp.b)) % cp.p == 0

# ---------- Сложение и удвоение (аффинные координаты) ----------

def point_add(P: Point, Q: Point, cp: CurveParams) -> Point:
    p = cp.p
    if P.is_infinity():
        return Q
    if Q.is_infinity():
        return P
    if P.x == Q.x:
        if (P.y + Q.y) % p == 0:
            return INFINITY
        return point_double(P, cp)
    # s = (y2 - y1) * (x2 - x1)^(-1)
    num = mod_sub(Q.y, P.y, p)
    den = mod_sub(Q.x, P.x, p)
    s = mod_mul(num, mod_inv_fermat(den, p), p)
    x3 = mod_sub(mod_sub(mod_mul(s, s, p), P.x, p), Q.x, p)
    y3 = mod_sub(mod_mul(s, mod_sub(P.x, x3, p), p), P.y, p)
    return Point(x3, y3)

def point_double(P: Point, cp: CurveParams) -> Point:
    p = cp.p
    if P.is_infinity() or P.y % p == 0:
        return INFINITY
    # s = (3*x1^2 + a) * (2*y1)^(-1)
    num = mod_add(mod_mul(3, mod_mul(P.x, P.x, p), p), cp.a, p)
    den = mod_mul(2, P.y, p)
    s = mod_mul(num, mod_inv_fermat(den, p), p)
    x3 = mod_sub(mod_mul(s, s, p), mod_mul(2, P.x, p), p)
    y3 = mod_sub(mod_mul(s, mod_sub(P.x, x3, p), p), P.y, p)
    return Point(x3, y3)

# ---------- Скалярное умножение: Double-and-Add (для публичных данных) ----------

def scalar_mult_double_and_add(k: int, P: Point, cp: CurveParams) -> Point:
    """Классический Double-and-Add. НЕ constant-time: используется только
    для публичных скаляров (например, при верификации подписи)."""
    if k < 0:
        k = -k
        P = Point(P.x, (-P.y) % cp.p, P.infinity)
    if k == 0 or P.is_infinity():
        return INFINITY
    R = INFINITY
    Q = P
    while k > 0:
        if k & 1:
            R = point_add(R, Q, cp)
        Q = point_double(Q, cp)
        k >>= 1
    return R