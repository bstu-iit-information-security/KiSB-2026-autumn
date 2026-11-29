# module3_ct.py
# Constant-time примитивы. Задача варианта 4: branchless CSWAP.


def ct_swap(bit, p0, p1):
    """Branchless обмен двух точек по секретному биту bit ∈ {0,1}.
    mask = 0 - bit  -> 0x00..00 (bit=0) или 0xFF..FF (bit=1)."""
    mask = (-bit) & ((1 << 256) - 1)
    X0, Y0, Z0, T0 = p0
    X1, Y1, Z1, T1 = p1
    dX = mask & (X0 ^ X1); X0 ^= dX; X1 ^= dX
    dY = mask & (Y0 ^ Y1); Y0 ^= dY; Y1 ^= dY
    dZ = mask & (Z0 ^ Z1); Z0 ^= dZ; Z1 ^= dZ
    dT = mask & (T0 ^ T1); T0 ^= dT; T1 ^= dT
    return (X0, Y0, Z0, T0), (X1, Y1, Z1, T1)


def ct_select(bit, p0, p1):
    """Branchless выбор: p1 если bit=1, иначе p0."""
    mask = (-bit) & ((1 << 256) - 1)
    X0, Y0, Z0, T0 = p0
    X1, Y1, Z1, T1 = p1
    return (
        X0 ^ (mask & (X0 ^ X1)),
        Y0 ^ (mask & (Y0 ^ Y1)),
        Z0 ^ (mask & (Z0 ^ Z1)),
        T0 ^ (mask & (T0 ^ T1)),
    )


def scalar_mult_ct(d, P_pt):
    """Constant-time Montgomery ladder на кривой Эдвардса.
    Два branchless CSWAP на бит: swap → (add, double) → swap back.
    Инвариант: R1 = R0 + P (в терминах группы), R0 = (префикс)*P.
    Вне зависимости от бита выполняется ровно 2 cswap + 1 add + 1 double."""
    from module1_curve import point_add, IDENTITY
    R0 = IDENTITY
    R1 = P_pt
    for i in range(255, -1, -1):
        bit = (d >> i) & 1
        R0, R1 = ct_swap(bit, R0, R1)   # swap если bit=1
        R1 = point_add(R0, R1)          # R1 = R0 + R1
        R0 = point_add(R0, R0)          # R0 = 2*R0
        R0, R1 = ct_swap(bit, R0, R1)   # swap обратно
    return R0