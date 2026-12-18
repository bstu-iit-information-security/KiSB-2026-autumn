"""
Модуль 3: Constant-Time защита и оптимизация памяти.
Реализует:
- branchless условный обмен точек (CSWAP);
- Constant-time сравнение значений (XOR-аккумулятор без early exit);
- защищённое скалярное умножение (лестница Монтгомери + unified_add).
"""

from ed25519_curve import Point, INFINITY, P, unified_add


def cswap(swap: int, p0: Point, p1: Point) -> tuple[Point, Point]:
    """
    Branchless условный обмен двух точек по секретному биту swap (0 или 1).
    Не использует оператор if.
    """
    mask = -swap  # 0x0000...0000 при swap=0, -1 (все единицы в доп. коде) при swap=1

    dx = mask & (p0.X ^ p1.X)
    dy = mask & (p0.Y ^ p1.Y)
    dz = mask & (p0.Z ^ p1.Z)

    return (
        Point(p0.X ^ dx, p0.Y ^ dy, p0.Z ^ dz),
        Point(p1.X ^ dx, p1.Y ^ dy, p1.Z ^ dz),
    )


def ct_equal(a: int, b: int, byte_len: int = 32) -> bool:
    """Constant-time сравнение двух чисел через XOR-аккумулятор."""
    ba = (a % P).to_bytes(byte_len, "big")
    bb = (b % P).to_bytes(byte_len, "big")
    diff = 0
    for x, y in zip(ba, bb):
        diff |= x ^ y
    return diff == 0


def secure_multiply(k: int, point: Point, bits: int = 255) -> Point:
    """
    Constant-time скалярное умножение методом лестницы Монтгомери
    с использованием единой формулы сложения unified_add и CSWAP.
    На каждый бит скаляра всегда выполняется ровно 1 сложение и 1 удвоение.
    """
    r0 = INFINITY
    r1 = point

    for i in range(bits - 1, -1, -1):
        bit = (k >> i) & 1
        r0, r1 = cswap(bit, r0, r1)
        r1 = unified_add(r0, r1)
        r0 = unified_add(r0, r0)
        r0, r1 = cswap(bit, r0, r1)

    return r0