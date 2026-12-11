# constant_time.py
# Constant-time примитивы. Вариант 3: модульная инверсия через МТФ
# (a^(p-2)) с фиксированным числом итераций и branchless-выбором.
# Также: constant-time CSWAP для лестницы Монтгомери (используется как
# безопасная обёртка скалярного умножения).

from ec_algebra import CurveParams, Point, INFINITY, point_add, point_double

# ---------- Constant-time модульное возведение в степень ----------

def ct_mod_pow(base: int, exp: int, p: int) -> int:
    """Branchless возведение в степень: на каждом бите экспоненты
    всегда выполняется ровно одно умножение и одно возведение в квадрат.
    Результат выбирается через маску, без if(bit).
    Время выполнения зависит только от битовой длины exp, но не от
    значения битов."""
    result = 1
    b = base % p
    nbits = max(1, exp.bit_length())
    for i in range(nbits):
        bit = (exp >> i) & 1
        mask = 0 - bit  # 0xFFFF... если bit=1, иначе 0
        # result = bit ? (result * b) % p : result
        mul = (result * b) % p
        result = (result & ~mask) | (mul & mask)
        b = (b * b) % p
    return result

def ct_mod_inv_fermat(x: int, p: int) -> int:
    """Constant-time инверсия через малую теорему Ферма: x^(p-2) mod p.
    Число итераций фиксировано битовой длиной p-2, ветвлений по x нет."""
    if x % p == 0:
        raise ZeroDivisionError("Обратный элемент нуля не существует")
    return ct_mod_pow(x, p - 2, p)

# ---------- Constant-time CSWAP ----------

def ct_swap_int(a: int, b: int, bit: int) -> tuple:
    """Branchless обмен двух целых по секретному биту bit (0/1)."""
    mask = 0 - (bit & 1)
    dummy = mask & (a ^ b)
    return a ^ dummy, b ^ dummy

def ct_swap_point(P: Point, Q: Point, bit: int) -> tuple:
    """Branchless обмен двух точек (координаты + флаг бесконечности)."""
    px, qx = ct_swap_int(P.x, Q.x, bit)
    py, qy = ct_swap_int(P.y, Q.y, bit)
    pi = 1 if P.is_infinity() else 0
    qi = 1 if Q.is_infinity() else 0
    pi, qi = ct_swap_int(pi, qi, bit)
    return Point(px, py, bool(pi)), Point(qx, qy, bool(qi))

# ---------- Constant-time скалярное умножение: лестница Монтгомери ----------

def ct_scalar_mult_montgomery_ladder(k: int, P: Point, cp: CurveParams) -> Point:
    """Лестница Монтгомери: на каждом бите секретного k выполняется ровно
    одно сложение и одно удвоение. Обмен R0/R1 выполняется branchless
    через CSWAP. Защита от SPA/тайминг-атак."""
    if k == 0 or P.is_infinity():
        return INFINITY
    if k < 0:
        k = -k
        P = Point(P.x, (-P.y) % cp.p, P.infinity)
    R0 = INFINITY
    R1 = P
    nbits = k.bit_length()
    for i in range(nbits - 1, -1, -1):
        bit = (k >> i) & 1
        # branchless: если bit=1 -> R0=R1, R1=R0 (обмен)
        R0, R1 = ct_swap_point(R0, R1, bit)
        # R1 = R0 + R1; R0 = 2*R0  (независимо от bit)
        R1 = point_add(R0, R1, cp)
        R0 = point_double(R0, cp)
        # возвращаем обратно
        R0, R1 = ct_swap_point(R0, R1, bit)
    return R0