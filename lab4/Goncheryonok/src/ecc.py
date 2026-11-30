# ecc.py
class Point:
    def __init__(self, X, Y, Z):
        self.X = X
        self.Y = Y
        self.Z = Z

    def is_infinity(self):
        return self.Z == 0

    def to_affine(self, p):
        if self.is_infinity():
            return (None, None)
        z_inv = pow(self.Z, -1, p)
        z_inv2 = (z_inv * z_inv) % p
        x = (self.X * z_inv2) % p
        y = (self.Y * z_inv2 * z_inv) % p
        return (x, y)

    def __eq__(self, other):
        if isinstance(other, Point):
            return self.X == other.X and self.Y == other.Y and self.Z == other.Z
        return NotImplemented

    def __repr__(self):
        return f"Point({hex(self.X)[:10]}..., {hex(self.Y)[:10]}..., {hex(self.Z)[:10]}...)"


class Curve:
    def __init__(self, p, a, b, G_affine, q):
        self.p = p
        self.a = a
        self.b = b
        self.q = q
        self.G = Point(G_affine[0], G_affine[1], 1)

    def add(self, P1: Point, P2: Point) -> Point:
        if P1.is_infinity(): return P2
        if P2.is_infinity(): return P1

        p = self.p
        U1 = (P1.X * P2.Z * P2.Z) % p
        U2 = (P2.X * P1.Z * P1.Z) % p
        S1 = (P1.Y * P2.Z * P2.Z * P2.Z) % p
        S2 = (P2.Y * P1.Z * P1.Z * P1.Z) % p

        if U1 == U2:
            if S1 != S2:
                return Point(0, 1, 0)  # Infinity
            return self.double(P1)

        H = (U2 - U1) % p
        R = (S2 - S1) % p
        H2 = (H * H) % p
        H3 = (H2 * H) % p

        X3 = (R * R - H3 - 2 * U1 * H2) % p
        Y3 = (R * (U1 * H2 - X3) - S1 * H3) % p
        Z3 = (H * P1.Z * P2.Z) % p

        return Point(X3, Y3, Z3)

    def double(self, P: Point) -> Point:
        if P.is_infinity() or P.Y == 0:
            return Point(0, 1, 0)

        p = self.p
        Y2 = (P.Y * P.Y) % p
        S = (4 * P.X * Y2) % p
        M = (3 * P.X * P.X + self.a * P.Z ** 4) % p
        X3 = (M * M - 2 * S) % p
        Y3 = (M * (S - X3) - 8 * Y2 * Y2) % p
        Z3 = (2 * P.Y * P.Z) % p

        return Point(X3, Y3, Z3)

    def multiply(self, k: int, P: Point) -> Point:
        result = Point(0, 1, 0)
        addend = P
        while k:
            if k & 1:
                result = self.add(result, addend)
            addend = self.double(addend)
            k >>= 1
        return result