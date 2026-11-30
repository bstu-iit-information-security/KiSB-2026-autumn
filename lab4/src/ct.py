"""Модуль 3. Constant-time защита: CSWAP, сравнение точек, лестница Монтгомери."""
from curve import P, Point, identity, add, double

BITS = 256
MASK = (1 << BITS) - 1


def cswap(bit, P1, P2):
    """Branchless обмен точек по секретному биту: mask = 0 - bit, без if."""
    mask = (0 - bit) & MASK
    dX = mask & (P1.X ^ P2.X)
    dY = mask & (P1.Y ^ P2.Y)
    dZ = mask & (P1.Z ^ P2.Z)
    return (Point(P1.X ^ dX, P1.Y ^ dY, P1.Z ^ dZ),
            Point(P2.X ^ dX, P2.Y ^ dY, P2.Z ^ dZ))


def ct_is_zero(acc):
    """1, если acc == 0, иначе 0 (acc < 2^256), без ветвлений."""
    nonzero = ((acc | ((0 - acc) & MASK)) >> (BITS - 1)) & 1
    return 1 ^ nonzero


def ct_point_eq(P1, P2):
    """Сравнение проективных точек: X1*Z2 = X2*Z1 и Y1*Z2 = Y2*Z1, XOR-аккумулятор без early exit."""
    dx = (P1.X * P2.Z - P2.X * P1.Z) % P
    dy = (P1.Y * P2.Z - P2.Y * P1.Z) % P
    return ct_is_zero(dx | dy)


def montgomery_ladder(k, P1):
    """Лестница Монтгомери с CSWAP: ровно 256 итераций, по одному add и double на бит."""
    R0, R1 = identity(), P1
    for i in range(BITS - 1, -1, -1):
        bit = (k >> i) & 1
        R0, R1 = cswap(bit, R0, R1)
        R1 = add(R0, R1)
        R0 = double(R0)
        R0, R1 = cswap(bit, R0, R1)
    return R0


def secure_multiply(k, P1):
    """Обёртка для секретных скаляров d, k, r."""
    return montgomery_ladder(k, P1)
