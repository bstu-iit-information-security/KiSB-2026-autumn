# Модуль 1: Алгебра эллиптической кривой (Вейерштрасс, аффинные координаты)
# Кривая secp256k1 (параметры заданы в hex напрямую)

P_MOD = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
A_COEF = 0x0
B_COEF = 0x7
G_X = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
G_Y = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
Q_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141


class Point:
    # Фиксированная структура без вложенных динамических контейнеров
    __slots__ = ("x", "y", "inf")

    def __init__(self, x: int, y: int, inf: bool = False):
        self.x = x
        self.y = y
        self.inf = inf

    def __repr__(self):
        if self.inf:
            return "Point(INF)"
        return f"Point(x={self.x:064x}, y={self.y:064x})"

    def __eq__(self, other):
        if not isinstance(other, Point):
            return False
        if self.inf and other.inf:
            return True
        if self.inf or other.inf:
            return False
        return self.x == other.x and self.y == other.y


INF = Point(0, 0, True)
G_POINT = Point(G_X, G_Y, False)


def mod_inv(a: int, p: int = P_MOD) -> int:
    # Обратный элемент по модулю p
    a %= p
    if a == 0:
        raise ZeroDivisionError("Обратного элемента нет")
    return pow(a, p - 2, p)


def is_on_curve(pt: Point, a: int = A_COEF, b: int = B_COEF, p: int = P_MOD) -> bool:
    if pt.inf:
        return True
    left = (pt.y * pt.y) % p
    right = (pt.x * pt.x * pt.x + a * pt.x + b) % p
    return left == right


def point_double(pt: Point, a: int = A_COEF, p: int = P_MOD) -> Point:
    if pt.inf or pt.y == 0:
        return INF
    s = ((3 * pt.x * pt.x + a) * mod_inv(2 * pt.y, p)) % p
    x3 = (s * s - 2 * pt.x) % p
    y3 = (s * (pt.x - x3) - pt.y) % p
    return Point(x3, y3, False)


def point_add(p1: Point, p2: Point, a: int = A_COEF, p: int = P_MOD) -> Point:
    if p1.inf:
        return p2
    if p2.inf:
        return p1
    if p1.x == p2.x:
        if (p1.y + p2.y) % p == 0:
            return INF
        return point_double(p1, a, p)
    s = ((p2.y - p1.y) * mod_inv(p2.x - p1.x, p)) % p
    x3 = (s * s - p1.x - p2.x) % p
    y3 = (s * (p1.x - x3) - p1.y) % p
    return Point(x3, y3, False)


def point_neg(pt: Point, p: int = P_MOD) -> Point:
    if pt.inf:
        return INF
    return Point(pt.x, (-pt.y) % p, False)


def scalar_mul_basic(k: int, pt: Point, a: int = A_COEF, p: int = P_MOD) -> Point:
    # Классический Double-and-Add (для сравнения с Constant-time WNAF)
    if k == 0 or pt.inf:
        return INF
    if k < 0:
        k = -k
        pt = point_neg(pt, p)
    result = INF
    addend = pt
    while k > 0:
        if k & 1:
            result = point_add(result, addend, a, p)
        addend = point_double(addend, a, p)
        k >>= 1
    return result