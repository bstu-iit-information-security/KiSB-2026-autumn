from ec_algebra import Point, infinity, add, double, to_affine

WINDOW = 4
TABLE_SIZE = 1 << WINDOW          
FIELD_BITS = 256                  

OPS = {"dbl": 0, "add": 0, "lookup_entries": 0}


def reset_ops():
    OPS["dbl"] = OPS["add"] = OPS["lookup_entries"] = 0


def ct_mask(bit):
    return 0 - bit


def ct_nonzero(x):
    return ((x | -x) >> FIELD_BITS) & 1


def ct_is_zero(x):
    return 1 ^ ct_nonzero(x)


def ct_eq(a, b):
    return ct_is_zero(a ^ b)


def ct_select_int(mask, a, b):
    return b ^ ((a ^ b) & mask)


def ct_select_point(mask, P, Q):
    return Point(ct_select_int(mask, P.X, Q.X),
                 ct_select_int(mask, P.Y, Q.Y),
                 ct_select_int(mask, P.Z, Q.Z))


def secure_compare(A, B):
    if isinstance(A, int) and isinstance(B, int):
        return ct_eq(A, B)
    if len(A) != len(B):
        return 0
    acc = 0
    for x, y in zip(A, B):
        acc |= x ^ y
    return ct_is_zero(acc)


def ct_add(P1, P2, curve):
    p = curve.p
    Z1Z1 = P1.Z * P1.Z % p
    Z2Z2 = P2.Z * P2.Z % p
    U1 = P1.X * Z2Z2 % p
    U2 = P2.X * Z1Z1 % p
    S1 = P1.Y * P2.Z % p * Z2Z2 % p
    S2 = P2.Y * P1.Z % p * Z1Z1 % p
    H = (U2 - U1) % p
    R = (S2 - S1) % p
    HH = H * H % p
    HHH = H * HH % p
    V = U1 * HH % p
    X3 = (R * R - HHH - 2 * V) % p
    Y3 = (R * (V - X3) - S1 * HHH) % p
    Z3 = H * P1.Z % p * P2.Z % p
    gen = Point(X3, Y3, Z3)

    dbl = double(P1, curve)                      

    z1_zero = ct_is_zero(P1.Z)
    z2_zero = ct_is_zero(P2.Z)
    same = ct_is_zero(H) & ct_is_zero(R) & (1 ^ z1_zero) & (1 ^ z2_zero)

    res = ct_select_point(ct_mask(same), dbl, gen)
    res = ct_select_point(ct_mask(z2_zero), P1, res)
    res = ct_select_point(ct_mask(z1_zero), P2, res)
    return res


def build_table(P, curve):
    table = [0] * (3 * TABLE_SIZE)              
    cur = infinity()                              
    for i in range(TABLE_SIZE):
        table[3 * i] = cur.X
        table[3 * i + 1] = cur.Y
        table[3 * i + 2] = cur.Z
        cur = add(cur, P, curve)
    return table


def ct_lookup(table, index):
    rx = ry = rz = 0
    for i in range(TABLE_SIZE):
        mask = ct_mask(ct_eq(i, index))
        rx ^= table[3 * i] & mask
        ry ^= table[3 * i + 1] & mask
        rz ^= table[3 * i + 2] & mask
        OPS["lookup_entries"] += 1
    return Point(rx, ry, rz)


def secure_multiply(k, P, curve, table=None):
    if not 0 <= k < (1 << curve.nbits):
        raise ValueError("скаляр вне диапазона [0, 2^256)")
    if table is None:
        table = build_table(P, curve)
    nwin = (curve.nbits + WINDOW - 1) // WINDOW   
    R = infinity()
    for j in range(nwin - 1, -1, -1):
        for _ in range(WINDOW):
            R = double(R, curve)
            OPS["dbl"] += 1
        digit = (k >> (WINDOW * j)) & (TABLE_SIZE - 1)   
        T = ct_lookup(table, digit)
        R = ct_add(R, T, curve)
        OPS["add"] += 1
    return R


def secure_multiply_affine(k, P, curve):
    return to_affine(secure_multiply(k, P, curve), curve)
