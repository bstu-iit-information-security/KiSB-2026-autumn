"""
Модуль 1: Алгебра эллиптических кривых в короткой форме Вейерштрасса над GF(p)
в аффинных координатах (y^2 = x^3 + a*x + b mod p).

Ограничения архитектуры и безопасности:
- Все параметры кривой задаются исключительно в виде сырых шестнадцатеричных строк.
- Координаты точек хранятся в фиксированной плоской структуре со слотами (__slots__),
  без использования многомерных динамических контейнеров.
"""

from typing import Tuple


# Стандартизированная 256-битная кривая в короткой форме Вейерштрасса (secp256k1)
# Параметры заданы напрямую в виде сырых шестнадцатеричных строк (hex).
DEFAULT_CURVE_HEX = {
    "name": "secp256k1 (Weierstrass 256-bit)",
    "p": "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F",
    "a": "0000000000000000000000000000000000000000000000000000000000000000",
    "b": "0000000000000000000000000000000000000000000000000000000000000007",
    "Gx": "79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798",
    "Gy": "483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8",
    "q": "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141",
}


class Point:
    """
    Фиксированная плоская структура точки эллиптической кривой в аффинных координатах.
    Использует __slots__ для исключения динамических словарей (__dict__) на куче.
    """
    __slots__ = ("x", "y", "is_infinity")

    def __init__(self, x: int = 0, y: int = 0, is_infinity: bool = False):
        self.x = x
        self.y = y
        self.is_infinity = is_infinity

    def to_hex_pair(self) -> Tuple[str, str]:
        """Возвращает координаты (x, y) в сыром шестнадцатеричном формате (64 hex-символа)."""
        if self.is_infinity:
            return ("0" * 64, "0" * 64)
        return (f"{self.x:064x}", f"{self.y:064x}")

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Point):
            return False
        if self.is_infinity and other.is_infinity:
            return True
        if self.is_infinity != other.is_infinity:
            return False
        return self.x == other.x and self.y == other.y

    def __repr__(self) -> str:
        if self.is_infinity:
            return "Point(INFINITY)"
        return f"Point(x=0x{self.x:064x}, y=0x{self.y:064x})"


INFINITY = Point(0, 0, True)


def mod_add(a: int, b: int, m: int) -> int:
    """Сложение по модулю m."""
    res = a + b
    if res >= m:
        res -= m
    return res % m


def mod_sub(a: int, b: int, m: int) -> int:
    """Вычитание по модулю m."""
    return (a - b) % m


def mod_mul(a: int, b: int, m: int) -> int:
    """Умножение по модулю m."""
    return (a * b) % m


def mod_inv(a: int, m: int) -> int:
    """
    Модульная инверсия a^(-1) mod m через итеративный расширенный алгоритм Евклида.
    """
    a %= m
    if a == 0:
        raise ZeroDivisionError("Обратный элемент для нуля по модулю не существует.")
    old_r, r = a, m
    old_s, s = 1, 0
    while r != 0:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_s, s = s, old_s - quotient * s
    if old_r != 1:
        raise ValueError("Элемент не взаимно прост с модулем, инверсия невозможна.")
    return old_s % m


class EllipticCurve:
    """
    Эллиптическая кривая Вейерштрасса над конечным простым полем GF(p):
        y^2 = x^3 + a*x + b (mod p)
    """
    __slots__ = ("name", "p", "a", "b", "q", "G")

    def __init__(
        self,
        p_hex: str = DEFAULT_CURVE_HEX["p"],
        a_hex: str = DEFAULT_CURVE_HEX["a"],
        b_hex: str = DEFAULT_CURVE_HEX["b"],
        gx_hex: str = DEFAULT_CURVE_HEX["Gx"],
        gy_hex: str = DEFAULT_CURVE_HEX["Gy"],
        q_hex: str = DEFAULT_CURVE_HEX["q"],
        name: str = DEFAULT_CURVE_HEX["name"],
    ):
        self.name = name
        self.p = int(p_hex, 16)
        self.a = int(a_hex, 16) % self.p
        self.b = int(b_hex, 16) % self.p
        self.q = int(q_hex, 16)
        self.G = Point(int(gx_hex, 16) % self.p, int(gy_hex, 16) % self.p, False)

        if not self.is_valid_curve():
            raise ValueError("Дискриминант кривой равен нулю: 4a^3 + 27b^2 == 0 (mod p).")
        if not self.is_on_curve(self.G):
            raise ValueError("Базовая точка G не принадлежит эллиптической кривой.")

    def is_valid_curve(self) -> bool:
        """Проверка условия отсутствия кратных корней: 4a^3 + 27b^2 != 0 (mod p)."""
        disc = (4 * pow(self.a, 3, self.p) + 27 * pow(self.b, 2, self.p)) % self.p
        return disc != 0

    def is_on_curve(self, P: Point) -> bool:
        """Проверка принадлежности точки кривой: y^2 == x^3 + ax + b (mod p)."""
        if P.is_infinity:
            return True
        lhs = (P.y * P.y) % self.p
        rhs = (pow(P.x, 3, self.p) + self.a * P.x + self.b) % self.p
        return lhs == rhs

    def negate(self, P: Point) -> Point:
        """Возвращает противоположную точку -P = (x, -y mod p)."""
        if P.is_infinity:
            return INFINITY
        return Point(P.x, (-P.y) % self.p, False)

    def double(self, P: Point) -> Point:
        """Удвоение точки 2P в аффинных координатах."""
        if P.is_infinity or P.y == 0:
            return INFINITY
        num = (3 * P.x * P.x + self.a) % self.p
        den = (2 * P.y) % self.p
        slope = (num * mod_inv(den, self.p)) % self.p
        x3 = (slope * slope - 2 * P.x) % self.p
        y3 = (slope * (P.x - x3) - P.y) % self.p
        return Point(x3, y3, False)

    def add(self, P: Point, Q: Point) -> Point:
        """Сложение двух точек P + Q в аффинных координатах."""
        if P.is_infinity:
            return Q
        if Q.is_infinity:
            return P
        if P.x == Q.x:
            if (P.y + Q.y) % self.p == 0:
                return INFINITY
            return self.double(P)

        slope = ((Q.y - P.y) * mod_inv((Q.x - P.x) % self.p, self.p)) % self.p
        x3 = (slope * slope - P.x - Q.x) % self.p
        y3 = (slope * (P.x - x3) - P.y) % self.p
        return Point(x3, y3, False)

    def multiply_classic(self, k: int, P: Point) -> Point:
        """
        Классический алгоритм скалярного умножения Double-and-Add (с ветвлением if bit == 1).
        Используется исключительно для публичных вычислений (проверка подписи)
        и для сравнительной демонстрации уязвимости по времени (SPA/Timing).
        """
        if k == 0 or P.is_infinity:
            return INFINITY
        if k < 0:
            return self.multiply_classic(-k, self.negate(P))

        result = INFINITY
        current = P
        while k > 0:
            if k & 1:
                result = self.add(result, current)
            current = self.double(current)
            k >>= 1
        return result

    def multiply(self, k: int, P: Point) -> Point:
        """Базовое скалярное умножение k * P."""
        return self.multiply_classic(k, P)
