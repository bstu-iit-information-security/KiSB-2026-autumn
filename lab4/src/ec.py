p = 2**256 - 189    # модуль конечного поля
a = p - 3           # 1ый коэф кривой
b = 0x77CE6C1515F3A8EDD2C13AABE4D8FBBE4CF55069978B9253B22E7D6BD69C03F1      # 2ой коэф кривой
q = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFD95C8ED60DFB4DFC7E5ABF99263D6607      # порядок базовой точки G
G = (0, 0x6BF7FC3CFB16D69F5CE4C9A351D6835D78913966C408F6521E29CF1804516A93) # базовая точка ЭК


def on_curve(P):
    x, y = P

    return (y * y - (x**3 + a * x + b)) % p == 0


def add(P, Q):
    if P is None:
        return Q
    if Q is None:
        return P

    x1, y1 = P
    x2, y2 = Q

    if x1 == x2:
        if (y1 + y2) % p == 0:
            return None

        s = (3 * x1 * x1 + a) * pow(2 * y1, -1, p) % p
    else:
        s = (y2 - y1) * pow(x2 - x1, -1, p) % p

    x3 = (s * s - x1 - x2) % p
    y3 = (s * (x1 - x3) - y1) % p

    return (x3, y3)


def double(P):
    return add(P, P)


def mul(k, P):
    R = None

    for bit in bin(k)[2:]:
        R = double(R)

        if bit == "1":
            R = add(R, P)

    return R
