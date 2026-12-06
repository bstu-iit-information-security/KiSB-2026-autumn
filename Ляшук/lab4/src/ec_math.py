# ec_math.py
# Модуль 1: Алгебра эллиптических кривых (Ed25519, проективные координаты Эдвардса)

P = 2**255 - 19
A = P - 1  # -1 mod p
D = (-121665 * pow(121666, -1, P)) % P
L = 2**252 + 27742317777372353535851937790883648493

BX = 15112221349535400772501151409588531511454012693041857206046113283949847762202
BY = 46316835694926478169428394003475163141307993866256225615783033603165251855960


class Point:
    """Точка кривой Эдвардса в проективных координатах (X : Y : Z)."""
    __slots__ = ("X", "Y", "Z")

    def __init__(self, X: int, Y: int, Z: int):
        self.X = X % P
        self.Y = Y % P
        self.Z = Z % P


IDENTITY = Point(0, 1, 1)
BASE = Point(BX, BY, 1)


def mod_inv(x: int) -> int:
    """Модульная инверсия через малую теорему Ферма: x^(p-2) mod p (публичный показатель)."""
    return pow(x % P, P - 2, P)


def to_affine(Q: Point) -> tuple[int, int]:
    """Перевод из проективных координат (X, Y, Z) в аффинные (x, y)."""
    if Q.Z % P == 0:
        raise ValueError("Некорректная проективная точка: Z == 0")
    z_inv = mod_inv(Q.Z)
    x = (Q.X * z_inv) % P
    y = (Q.Y * z_inv) % P
    return x, y


def is_on_curve(Q: Point) -> bool:
    """
    Однородная проверка принадлежности кривой без модульной инверсии:
    a*X^2*Z^2 + Y^2*Z^2 == Z^4 + d*X^2*Y^2 (mod p)
    """
    if Q.Z % P == 0:
        return False

    x2 = (Q.X * Q.X) % P
    y2 = (Q.Y * Q.Y) % P
    z2 = (Q.Z * Q.Z) % P
    z4 = (z2 * z2) % P

    left = (A * x2 * z2 + y2 * z2) % P
    right = (z4 + D * x2 * y2) % P
    return left == right


def point_equal(P1: Point, P2: Point) -> bool:
    """Проверка равенства двух точек в проективных координатах без деления."""
    return (
        (P1.X * P2.Z - P2.X * P1.Z) % P == 0
        and (P1.Y * P2.Z - P2.Y * P1.Z) % P == 0
    )


def add(P1: Point, P2: Point) -> Point:
    """
    Единая математическая формула сложения и удвоения точек (Unified Addition Formula)
    на скрученной кривой Эдвардса в проективных координатах (X, Y, Z).
    Работает без ветвлений как для P1 != P2, так и для P1 == P2.
    """
    AA = (P1.Z * P2.Z) % P
    BB = (AA * AA) % P

    C = (P1.X * P2.X) % P
    DD = (P1.Y * P2.Y) % P

    E = (D * C * DD) % P
    F = (BB - E) % P
    G = (BB + E) % P

    H = ((P1.X + P1.Y) * (P2.X + P2.Y) - C - DD) % P

    X3 = (AA * H * F) % P
    Y3 = (AA * (DD - A * C) * G) % P
    Z3 = (F * G) % P

    return Point(X3, Y3, Z3)


def double(Q: Point) -> Point:
    """Удвоение точки через ту же единую формулу сложения."""
    return add(Q, Q)


def scalar_mult_public(k: int, Q: Point) -> Point:
    """Классическое скалярное умножение (используется только для публичных данных при verify)."""
    if k < 0:
        raise ValueError("Скаляр должен быть неотрицательным")

    result = IDENTITY
    current = Q

    while k > 0:
        if k & 1:
            result = add(result, current)
        current = double(current)
        k >>= 1

    return result


def sqrt_mod(u: int) -> int | None:
    """Извлечение квадратного корня по модулю p = 2^255 - 19."""
    x = pow(u, (P + 3) // 8, P)
    if (x * x - u) % P != 0:
        x = (x * pow(2, (P - 1) // 4, P)) % P
    if (x * x - u) % P != 0:
        return None
    return x


def encode_point(Q: Point) -> bytes:
    """Кодирование точки в 32-байтовый формат Ed25519 (little-endian)."""
    x, y = to_affine(Q)
    result = bytearray(y.to_bytes(32, "little"))
    result[31] |= (x & 1) << 7
    return bytes(result)


def decode_point(data: bytes) -> Point:
    """Декодирование 32-байтового представления точки с проверкой кривой и подгруппы."""
    if len(data) != 32:
        raise ValueError("Точка должна содержать 32 байта")

    raw = bytearray(data)
    sign = raw[31] >> 7
    raw[31] &= 0x7F

    y = int.from_bytes(raw, "little")
    if y >= P:
        raise ValueError("Некорректная координата y")

    y2 = (y * y) % P
    numerator = (y2 - 1) % P
    denominator = (D * y2 + 1) % P

    x2 = (numerator * mod_inv(denominator)) % P
    x = sqrt_mod(x2)
    if x is None:
        raise ValueError("Точка не принадлежит кривой")

    if (x & 1) != sign:
        x = P - x

    Q = Point(x, y, 1)
    if not is_on_curve(Q):
        raise ValueError("Точка не принадлежит кривой")

    if not point_equal(scalar_mult_public(L, Q), IDENTITY):
        raise ValueError("Точка не принадлежит основной подгруппе")

    return Q


def point_to_hex(Q: Point) -> tuple[str, str]:
    """Возвращает аффинные координаты (x, y) точки в виде 64-символьных hex-строк (little-endian)."""
    x, y = to_affine(Q)
    return x.to_bytes(32, "little").hex(), y.to_bytes(32, "little").hex()