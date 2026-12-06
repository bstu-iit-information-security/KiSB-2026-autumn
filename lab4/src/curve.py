"""Short Weierstrass curve in Jacobian coordinates, RFC 7091 §7."""
from dataclasses import dataclass

P = int("8000000000000000000000000000000000000000000000000000000000000431", 16)
A = int("07", 16)
B = int("5FBFF498AA938CE739B8E022FBAFEF40563F6E6A3472FC2A514C0CE9DAE23B7E", 16)
Q = int("8000000000000000000000000000000150FE8A1892976154C59CFC193ACCF5B3", 16)


@dataclass(frozen=True, slots=True)
class Point:
    x: int
    y: int
    z: int = 1

    def affine(self):
        if self.z == 0:
            raise ValueError("У бесконечно удалённой точки нет аффинных координат")
        inv = pow(self.z, -1, P)
        return self.x * inv**2 % P, self.y * inv**3 % P


INFINITY = Point(0, 1, 0)
G = Point(int("02", 16),
          int("8E2A8A0E65147D4BD6316030E16D19C85C97F0A9CA267122B96ABBCEA7E8FC8", 16))


def from_affine(x, y):
    if not (0 <= x < P and 0 <= y < P) or (y*y - x*x*x - A*x - B) % P:
        raise ValueError("Координаты не задают точку кривой")
    point = Point(x, y)
    if multiply(Q, point).z:
        raise ValueError("Точка не принадлежит подгруппе порядка q")
    return point


def select(left, right, flag):
    """Select right when flag is true, with an arithmetic mask."""
    mask = -int(flag)
    return Point(left.x ^ ((left.x ^ right.x) & mask),
                 left.y ^ ((left.y ^ right.y) & mask),
                 left.z ^ ((left.z ^ right.z) & mask))


def double(point):
    x, y, z = point.x, point.y, point.z
    s = 4*x*y*y % P
    m = (3*x*x + A*pow(z, 4, P)) % P
    new_x = (m*m - 2*s) % P
    result = Point(new_x, (m*(s-new_x) - 8*pow(y, 4, P)) % P, 2*y*z % P)
    return select(result, INFINITY, result.z == 0)


def add(left, right):
    u1 = left.x * right.z**2 % P
    u2 = right.x * left.z**2 % P
    s1 = left.y * right.z**3 % P
    s2 = right.y * left.z**3 % P
    h, delta = (u2-u1) % P, (s2-s1) % P
    h2, h3 = h*h % P, pow(h, 3, P)
    x = (delta*delta - h3 - 2*u1*h2) % P
    y = (delta*(u1*h2-x) - s1*h3) % P
    result = Point(x, y, h*left.z*right.z % P)
    result = select(result, INFINITY, h == 0)
    result = select(result, double(left), (h == 0) & (delta == 0))
    result = select(result, left, right.z == 0)
    return select(result, right, left.z == 0)


def multiply(scalar, point):
    if scalar < 0:
        raise ValueError("Скаляр должен быть неотрицательным")
    result = INFINITY
    for bit in range(scalar.bit_length()-1, -1, -1):
        result = double(result)
        if scalar >> bit & 1:
            result = add(result, point)
    return result
