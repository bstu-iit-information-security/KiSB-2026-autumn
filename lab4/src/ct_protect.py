"""
Модуль 3. Constant-time защита. Вариант 4: branchless CSWAP при скалярном умножении.

Все функции ниже не содержат `if`/`while`/тернарных операторов, зависящих
от секретных данных. Выбор/обмен делается арифметикой с масками.

Примечание: в Python (-1) & x == x для любого x >= 0, поэтому mask = -b даёт
"все единицы" при b = 1 и 0 при b = 0 (аналог 0 - b для беззнаковых машинных слов).
"""
from ec_algebra import Point, P, add, BASE

SCALAR_BITS = 256        # фиксированное число итераций (скаляр Ed25519 < 2^255)


def ct_mask(b):
    """b in {0,1} -> 0x00..00 или 0xFF..FF."""
    return -b

def ct_swap(b, x, y):
    """Условный обмен двух чисел: dummy = mask & (x ^ y); x ^= dummy; y ^= dummy."""
    dummy = ct_mask(b) & (x ^ y)
    return x ^ dummy, y ^ dummy

def ct_swap_points(b, P1, P2):
    """CSWAP для проективных точек: обмен X, Y, Z без ветвления."""
    m = ct_mask(b)
    dx = m & (P1.X ^ P2.X)
    dy = m & (P1.Y ^ P2.Y)
    dz = m & (P1.Z ^ P2.Z)
    return (Point(P1.X ^ dx, P1.Y ^ dy, P1.Z ^ dz),
            Point(P2.X ^ dx, P2.Y ^ dy, P2.Z ^ dz))

def ct_select(b, x, y):
    """b ? x : y  без ветвления."""
    m = ct_mask(b)
    return (x & m) | (y & ~m)

def ct_is_zero(x, bits=256):
    """1, если x == 0, иначе 0 (без ветвления). x < 2^bits."""
    return ((x - 1) >> bits) & 1               # для x >= 0: x - 1 < 0  <=>  x == 0

def ct_eq(a, b):
    """XOR-аккумулятор: 1 если a == b, иначе 0."""
    return ct_is_zero(a ^ b)

def ct_point_eq(P1, P2):
    """Сравнение точек (проективных) через перекрёстные произведения, без early exit."""
    t = ((P1.X * P2.Z - P2.X * P1.Z) % P) | ((P1.Y * P2.Z - P2.Y * P1.Z) % P)
    return ct_is_zero(t)

# Constant-time аналоги модульного сложения/вычитания (приведение без while)
def ct_fe_add(a, b):
    x = a + b
    carry = ((P - 1 - x) >> 255) & 1          # 1, если x >= p
    return x - (P & ct_mask(carry))

def ct_fe_sub(a, b):
    x = a - b
    borrow = (x >> 255) & 1                   # 1, если x < 0
    return x + (P & ct_mask(borrow))


def secure_multiply(k, P1):
    """
    Лестница Монтгомери с branchless CSWAP.

    Инвариант: R1 = R0 + P1.
    Для КАЖДОГО из 256 бит выполняется ровно: 2 CSWAP, 1 сложение, 1 удвоение
    (единая формула), независимо от значения бита.
    """
    R0 = Point.neutral()
    R1 = P1.copy()
    for i in range(SCALAR_BITS - 1, -1, -1):
        b = (k >> i) & 1                       # секретный бит -- только как маска
        R0, R1 = ct_swap_points(b, R0, R1)
        R1 = add(R0, R1)                       # сложение
        R0 = add(R0, R0)                       # удвоение (та же формула)
        R0, R1 = ct_swap_points(b, R0, R1)
    return R0

def secure_base_multiply(k):
    return secure_multiply(k, BASE)
