# Модуль 1: кривая СТБ 34.101.45 (bign-curve256v1) в координатах Якоби.
# Точка (X, Y, Z): x = X/Z^2, y = Y/Z^3. Бесконечность: Z = 0.

P = 2**256 - 189
A = P - 3
B = 0x77CE6C1515F3A8EDD2C13AABE4D8FBBE4CF55069978B9253B22E7D6BD69C03F1
Q = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFD95C8ED60DFB4DFC7E5ABF99263D6607
GX = 0
GY = 0x6BF7FC3CFB16D69F5CE4C9A351D6835D78913966C408F6521E29CF1804516A93


class Point:
    __slots__ = ("X", "Y", "Z")

    def __init__(self, X, Y, Z):
        self.X, self.Y, self.Z = X, Y, Z

    @staticmethod
    def inf():
        return Point(1, 1, 0)

    @staticmethod
    def from_affine(x, y):
        return Point(x % P, y % P, 1)

    def is_inf(self):
        return self.Z == 0

    def to_affine(self):
        if self.Z == 0:
            return None
        zi = pow(self.Z, -1, P)     # единственная инверсия - в самом конце
        return self.X * zi * zi % P, self.Y * pow(zi, 3, P) % P

    def on_curve(self):
        x, y = self.to_affine()
        return (y * y - x**3 - A * x - B) % P == 0

    def double(self):
        X, Y, Z = self.X, self.Y, self.Z
        if Z == 0 or Y == 0:
            return Point.inf()
        S = 4 * X * Y * Y % P
        M = (3 * X * X + A * pow(Z, 4, P)) % P
        X3 = (M * M - 2 * S) % P
        Y3 = (M * (S - X3) - 8 * pow(Y, 4, P)) % P
        return Point(X3, Y3, 2 * Y * Z % P)

    def add(self, o):
        if self.Z == 0:
            return o
        if o.Z == 0:
            return self
        Z1s, Z2s = self.Z * self.Z % P, o.Z * o.Z % P
        U1, U2 = self.X * Z2s % P, o.X * Z1s % P
        S1, S2 = self.Y * Z2s * o.Z % P, o.Y * Z1s * self.Z % P
        H, R = (U2 - U1) % P, (S2 - S1) % P
        if H == 0:
            return self.double() if R == 0 else Point.inf()
        H2 = H * H % P
        H3 = H2 * H % P
        X3 = (R * R - H3 - 2 * U1 * H2) % P
        Y3 = (R * (U1 * H2 - X3) - S1 * H3) % P
        return Point(X3, Y3, H * self.Z * o.Z % P)


G = Point.from_affine(GX, GY)


def mul_naive(k, pt):
    # обычный Double-and-Add, только для сверки результата
    R = Point.inf()
    for bit in bin(k)[2:]:
        R = R.double()
        if bit == "1":
            R = R.add(pt)
    return R
