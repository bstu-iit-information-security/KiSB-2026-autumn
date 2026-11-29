"""Модуль 1: арифметика эллиптических кривых Вейерштрасса над GF(p).

Учебная реализация для лабораторной работы № 4, вариант 1.
Используется только стандартная библиотека Python.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Curve:
    name: str
    p: int
    a: int
    b: int
    gx: int
    gy: int
    n: int  # Порядок базовой точки G.

    def __post_init__(self) -> None:
        if self.p <= 3:
            raise ValueError("Модуль поля p должен быть больше 3")
        if (4 * pow(self.a, 3, self.p) + 27 * pow(self.b, 2, self.p)) % self.p == 0:
            raise ValueError("Эллиптическая кривая является вырожденной")
        if self.n <= 1:
            raise ValueError("Порядок базовой точки n должен быть больше 1")
        if not is_on_curve(self, Point(self.gx, self.gy)):
            raise ValueError("Базовая точка G не принадлежит заданной кривой")


@dataclass(frozen=True, slots=True)
class Point:
    """Точка в аффинных координатах.

    Бесконечно удалённая точка кодируется как Point(0, 0, infinity=True).
    """

    x: int = 0
    y: int = 0
    infinity: bool = False

    @classmethod
    def zero(cls) -> "Point":
        return cls(0, 0, True)


# Основные операции в поле GF(p).

def mod_add(x: int, y: int, modulus: int) -> int:
    if modulus <= 0:
        raise ValueError("Модуль должен быть положительным")
    return (x + y) % modulus


def mod_sub(x: int, y: int, modulus: int) -> int:
    if modulus <= 0:
        raise ValueError("Модуль должен быть положительным")
    return (x - y) % modulus


def mod_mul(x: int, y: int, modulus: int) -> int:
    if modulus <= 0:
        raise ValueError("Модуль должен быть положительным")
    return (x * y) % modulus


def mod_inv(x: int, modulus: int) -> int:
    """Вернуть x^(-1) по заданному модулю; при отсутствии обратного элемента вызвать ошибку."""
    if modulus <= 1:
        raise ValueError("Модуль должен быть больше 1")
    x %= modulus
    if x == 0:
        raise ValueError("Для нуля не существует обратного элемента по модулю")
    try:
        return pow(x, -1, modulus)
    except ValueError as exc:
        raise ValueError("Элемент не имеет обратного по заданному модулю") from exc


def is_on_curve(curve: Curve, point: Point) -> bool:
    if point.infinity:
        return True
    if not (0 <= point.x < curve.p and 0 <= point.y < curve.p):
        return False
    lhs = pow(point.y, 2, curve.p)
    rhs = (pow(point.x, 3, curve.p) + curve.a * point.x + curve.b) % curve.p
    return lhs == rhs


# Для учебной демонстрации используются параметры кривой secp256k1.
# Формулы подписи ниже соответствуют методичке, но сами по себе не означают,
# что набор параметров является сертифицированным набором СТБ 34.101.45.
SECP256K1 = Curve(
    name="secp256k1",
    p=int("FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F", 16),
    a=0,
    b=7,
    gx=int("79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798", 16),
    gy=int("483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8", 16),
    n=int("FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141", 16),
)


def point_neg(curve: Curve, point: Point) -> Point:
    if point.infinity:
        return point
    return Point(point.x, (-point.y) % curve.p)


# Арифметика точек в аффинных координатах.

def point_double(curve: Curve, point: Point) -> Point:
    """Вычислить 2P в аффинных координатах."""
    if point.infinity or point.y % curve.p == 0:
        return Point.zero()

    p = curve.p
    numerator = (3 * point.x * point.x + curve.a) % p
    denominator = (2 * point.y) % p
    slope = (numerator * mod_inv(denominator, p)) % p

    x3 = (slope * slope - 2 * point.x) % p
    y3 = (slope * (point.x - x3) - point.y) % p
    return Point(x3, y3)


def point_add(curve: Curve, left: Point, right: Point) -> Point:
    """Вычислить P + Q в аффинных координатах, включая особые случаи."""
    if left.infinity:
        return right
    if right.infinity:
        return left

    p = curve.p
    if left.x == right.x:
        # Для корректных точек с одинаковой координатой x точки равны
        # либо являются противоположными друг другу.
        if (left.y + right.y) % p == 0:
            return Point.zero()
        return point_double(curve, left)

    numerator = (right.y - left.y) % p
    denominator = (right.x - left.x) % p
    slope = (numerator * mod_inv(denominator, p)) % p

    x3 = (slope * slope - left.x - right.x) % p
    y3 = (slope * (left.x - x3) - left.y) % p
    return Point(x3, y3)


def format_point(point: Point, width_bytes: int = 32) -> str:
    """Представить координаты точки в виде шестнадцатеричных строк."""
    if point.infinity:
        return "O"
    return f"x={point.x:0{width_bytes * 2}x}\ny={point.y:0{width_bytes * 2}x}"
