"""Модуль 1. GF(p), аффинная арифметика Вейерштрасса (256 бит)."""

class Point(bytes):
    """Непрерывная полезная нагрузка: x[32] | y[32] | inf[1]."""
    __slots__ = ()

    def __new__(cls, x=0, y=0, inf=0):
        return bytes.__new__(cls, x.to_bytes(32, 'big') +
                             y.to_bytes(32, 'big') + bytes((inf,)))

    @property
    def x(self): return int.from_bytes(self[:32], 'big')
    @property
    def y(self): return int.from_bytes(self[32:64], 'big')
    @property
    def inf(self): return self[64]

    def hex(self):
        return 'O' if self.inf else f'x={self.x:064X}\ny={self.y:064X}'


O = Point(0, 0, 1)


class Curve:
    def __init__(self, p, a, b, gx, gy, q):
        self.p, self.a, self.b, self.q = map(lambda v: int(v, 16), (p, a, b, q))
        self.G = Point(int(gx, 16), int(gy, 16))
        if (4 * self.a**3 + 27 * self.b**2) % self.p == 0:
            raise ValueError('Singular curve')
        if not self.on_curve(self.G) or self.multiply(self.q, self.G) != O:
            raise ValueError('Invalid base point')

    def add_mod(self, x, y): return (x + y) % self.p
    def sub_mod(self, x, y): return (x - y) % self.p
    def mul_mod(self, x, y): return x * y % self.p

    def inv(self, x):
        x %= self.p
        if not x:
            raise ValueError('Inverse of zero')
        return pow(x, self.p - 2, self.p)

    def on_curve(self, P):
        if P.inf:
            return P == O
        x, y = P.x, P.y
        return 0 <= x < self.p and 0 <= y < self.p and (
            y*y - x*x*x - self.a*x - self.b) % self.p == 0

    def valid_public(self, P):
        return not P.inf and self.on_curve(P) and self.multiply(self.q, P) == O

    def neg(self, P):
        return O if P.inf else Point(P.x, -P.y % self.p)

    def double(self, P):
        if P.inf or P.y == 0:
            return O
        x, y = P.x, P.y
        s = (3*x*x + self.a) * self.inv(2*y) % self.p
        X = (s*s - 2*x) % self.p
        return Point(X, (s*(x-X) - y) % self.p)

    def add(self, P, Q):
        if P.inf: return Q
        if Q.inf: return P
        x, y, X, Y = P.x, P.y, Q.x, Q.y
        if x == X:
            return O if (y + Y) % self.p == 0 else self.double(P)
        s = (Y-y) * self.inv(X-x) % self.p
        u = (s*s - x - X) % self.p
        return Point(u, (s*(x-u) - y) % self.p)

    def multiply(self, k, P):
        """Double-and-Add для публичных скаляров."""
        if k < 0: raise ValueError('Negative scalar')
        R = O
        for i in range(k.bit_length()-1, -1, -1):
            R = self.double(R)
            if (k >> i) & 1:
                R = self.add(R, P)
        return R


# ГОСТ Р 34.10-2012, приложение А / RFC 7091, раздел 7.1.
GOST_256_TEST = Curve(
    p='8000000000000000000000000000000000000000000000000000000000000431',
    a='7', b='5FBFF498AA938CE739B8E022FBAFEF40563F6E6A3472FC2A514C0CE9DAE23B7E',
    gx='2', gy='08E2A8A0E65147D4BD6316030E16D19C85C97F0A9CA267122B96ABBCEA7E8FC8',
    q='8000000000000000000000000000000150FE8A1892976154C59CFC193ACCF5B3')
