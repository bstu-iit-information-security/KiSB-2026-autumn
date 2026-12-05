p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
a = 0
b = 7
q = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798, 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8, 0)
O = (0, 0, 1)


def on_curve(P):
    x, y, _ = P
    return (y * y - x**3 - a * x - b) % p == 0


def neg(P):
    return (P[0], (-P[1]) % p, P[2])


def add(P, Q):
    if P[2]:
        return Q
    if Q[2]:
        return P
    x1, y1, _ = P
    x2, y2, _ = Q
    if x1 == x2:
        if (y1 + y2) % p == 0:
            return O
        s = (3 * x1 * x1 + a) * pow(2 * y1, -1, p) % p
    else:
        s = (y2 - y1) * pow(x2 - x1, -1, p) % p
    x3 = (s * s - x1 - x2) % p
    return (x3, (s * (x1 - x3) - y1) % p, 0)


def dbl(P):
    return add(P, P)


def mul_plain(k, P):
    R = O
    for bit in bin(k)[2:]:
        R = dbl(R)
        if bit == "1":
            R = add(R, P)
    return R
