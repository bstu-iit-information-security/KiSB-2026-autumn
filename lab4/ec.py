"""Модуль 1. Арифметика эллиптической кривой над GF(p), аффинные координаты."""


class Curve:
    def __init__(self, p, a, b, gx, gy, q):
        self.p = int(p, 16)
        self.a = int(a, 16)
        self.b = int(b, 16)
        self.q = int(q, 16)
        self.G = Point(int(gx, 16), int(gy, 16))


class Point:
    # inf = 1 для бесконечно удалённой точки O
    __slots__ = ("x", "y", "inf")

    def __init__(self, x=0, y=0, inf=0):
        self.x = x
        self.y = y
        self.inf = inf

    def __eq__(self, other):
        return (self.x, self.y, self.inf) == (other.x, other.y, other.inf)


INF = Point(0, 0, 1)


def inv(a, p):
    # обратный элемент по малой теореме Ферма
    return pow(a, p - 2, p)


def neg(c, P):
    return INF if P.inf else Point(P.x, (-P.y) % c.p)


def add(c, P, Q):
    if P.inf:
        return Q
    if Q.inf:
        return P
    if P.x == Q.x:
        if (P.y + Q.y) % c.p == 0:
            return INF
        return double(c, P)
    s = (Q.y - P.y) * inv(Q.x - P.x, c.p) % c.p
    x3 = (s * s - P.x - Q.x) % c.p
    return Point(x3, (s * (P.x - x3) - P.y) % c.p)


def double(c, P):
    if P.inf or P.y == 0:
        return INF
    s = (3 * P.x * P.x + c.a) * inv(2 * P.y, c.p) % c.p
    x3 = (s * s - 2 * P.x) % c.p
    return Point(x3, (s * (P.x - x3) - P.y) % c.p)


def multiply(c, k, P):
    # классический double-and-add (для публичных данных)
    R = INF
    for bit in bin(k)[2:]:
        R = double(c, R)
        if bit == "1":
            R = add(c, R, P)
    return R
