class Curve:
    __slots__ = ("p", "a", "b", "q", "Gx", "Gy", "nbits")

    def __init__(self, p_hex, a_hex, b_hex, q_hex, gx_hex, gy_hex):
        self.p = int(p_hex, 16)
        self.a = int(a_hex, 16)
        self.b = int(b_hex, 16)
        self.q = int(q_hex, 16)
        self.Gx = int(gx_hex, 16)
        self.Gy = int(gy_hex, 16)
        self.nbits = self.q.bit_length()         
        if (4 * pow(self.a, 3, self.p) + 27 * self.b * self.b) % self.p == 0:
            raise ValueError("сингулярная кривая")


BIGN256 = Curve(
    p_hex="ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff43",
    a_hex="ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff40",
    b_hex="77ce6c1515f3a8edd2c13aabe4d8fbbe4cf55069978b9253b22e7d6bd69c03f1",
    q_hex="ffffffffffffffffffffffffffffffffd95c8ed60dfb4dfc7e5abf99263d6607",
    gx_hex="0000000000000000000000000000000000000000000000000000000000000000",
    gy_hex="6bf7fc3cfb16d69f5ce4c9a351d6835d78913966c408f6521e29cf1804516a93",
)


class Point:
    __slots__ = ("X", "Y", "Z")

    def __init__(self, X, Y, Z):
        self.X = X
        self.Y = Y
        self.Z = Z

    def is_infinity(self):
        return self.Z == 0

    def __repr__(self):
        return f"Point(X={self.X:x}, Y={self.Y:x}, Z={self.Z:x})"


def infinity():
    return Point(1, 1, 0)


def from_affine(x, y):
    return Point(x, y, 1)


def generator(curve):
    return from_affine(curve.Gx, curve.Gy)


def f_inv(x, p):
    return pow(x, p - 2, p)


def to_affine(P, curve):
    if P.Z == 0:
        return None
    p = curve.p
    zi = f_inv(P.Z, p)
    zi2 = zi * zi % p
    return (P.X * zi2 % p, P.Y * zi2 % p * zi % p)


def on_curve_affine(x, y, curve):
    p = curve.p
    return (y * y - (x * x * x + curve.a * x + curve.b)) % p == 0


def on_curve(P, curve):
    if P.Z == 0:
        return True
    p = curve.p
    z2 = P.Z * P.Z % p
    z4 = z2 * z2 % p
    z6 = z4 * z2 % p
    return (P.Y * P.Y - (P.X ** 3 + curve.a * P.X * z4 + curve.b * z6)) % p == 0


def double(P, curve):
    p = curve.p
    X, Y, Z = P.X, P.Y, P.Z
    YY = Y * Y % p
    S = 4 * X * YY % p
    Z2 = Z * Z % p
    M = (3 * X * X + curve.a * Z2 * Z2) % p
    X3 = (M * M - 2 * S) % p
    Y3 = (M * (S - X3) - 8 * YY * YY) % p
    Z3 = 2 * Y * Z % p
    return Point(X3, Y3, Z3)


def add(P1, P2, curve):
    if P1.Z == 0:
        return Point(P2.X, P2.Y, P2.Z)
    if P2.Z == 0:
        return Point(P1.X, P1.Y, P1.Z)
    p = curve.p
    Z1Z1 = P1.Z * P1.Z % p
    Z2Z2 = P2.Z * P2.Z % p
    U1 = P1.X * Z2Z2 % p
    U2 = P2.X * Z1Z1 % p
    S1 = P1.Y * P2.Z % p * Z2Z2 % p
    S2 = P2.Y * P1.Z % p * Z1Z1 % p
    H = (U2 - U1) % p
    R = (S2 - S1) % p
    if H == 0:
        if R == 0:
            return double(P1, curve)       
        return infinity()                  
    HH = H * H % p
    HHH = H * HH % p
    V = U1 * HH % p
    X3 = (R * R - HHH - 2 * V) % p
    Y3 = (R * (V - X3) - S1 * HHH) % p
    Z3 = H * P1.Z % p * P2.Z % p
    return Point(X3, Y3, Z3)


def neg(P, curve):
    return Point(P.X, (-P.Y) % curve.p, P.Z)


def equal(P1, P2, curve):
    if P1.Z == 0 or P2.Z == 0:
        return P1.Z == 0 and P2.Z == 0
    p = curve.p
    Z1Z1 = P1.Z * P1.Z % p
    Z2Z2 = P2.Z * P2.Z % p
    return ((P1.X * Z2Z2 - P2.X * Z1Z1) % p == 0 and
            (P1.Y * P2.Z * Z2Z2 - P2.Y * P1.Z * Z1Z1) % p == 0)


def multiply(k, P, curve):
    R = infinity()
    Q = Point(P.X, P.Y, P.Z)
    while k > 0:
        if k & 1:
            R = add(R, Q, curve)
        Q = double(Q, curve)
        k >>= 1
    return R
