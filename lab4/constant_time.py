# Модуль 3: Constant-Time оптимизация (WNAF + Constant-time LUT, вариант 7)

from ec_math import Point, INF, G_POINT, P_MOD, point_add, point_double, point_neg


def build_wnaf_table(base: Point, w: int = 4):
    """
    Предвычисление таблицы нечётных кратных для WNAF:
    table[0] = INF (для цифры 0)
    table[1] = 1*G, table[2] = 3*G, ..., table[2^(w-1)] = (2^(w-1)-1)*G
    """
    table = [INF]
    two_g = point_double(base)
    cur = base
    count = 1 << (w - 1)
    for _ in range(count):
        table.append(cur)
        cur = point_add(cur, two_g)
    return table


def wnaf_digits_fixed(scalar: int, w: int = 4, total_bits: int = 256):
    """
    Перевод скаляра в WNAF фиксированной длины (total_bits), без ветвлений,
    чтобы время не зависело от старших нулей или значений битов.
    Цифры в диапазоне {0, +-1, +-3, ... +-(2^(w-1)-1)}.
    """
    digits = []
    d = scalar
    half = 1 << (w - 1)
    mod_w = 1 << w

    for _ in range(total_bits):
        window = d & (mod_w - 1)
        is_odd = d & 1
        is_neg = (1 if window >= half else 0) & is_odd
        # без if: если бит 0 -> 0, если 1 -> window или window - 2^w
        di = is_odd * window - is_neg * mod_w
        d = (d - di) >> 1
        digits.append(di)

    return digits


def ct_lut_lookup(table, target_idx: int, sign_bit: int) -> Point:
    """
    Constant-time доступ к таблице предвычисленных точек.
    Проходим по всей таблице, выбирая нужную точку побитовой маской (без индексации по секрету).
    Затем так же без ветвлений применяем знак (условное отрицание координаты y).
    """
    rx = 0
    ry = 0
    rinf = 0

    for i, pt in enumerate(table):
        mask = -int(i == target_idx)  # 0 или -1 (все единицы в two's complement)
        rx ^= (pt.x & mask)
        ry ^= (pt.y & mask)
        rinf ^= ((1 if pt.inf else 0) & mask)

    # Constant-time условное отрицание y: если sign_bit == 1, y -> P_MOD - y
    neg_y = (P_MOD - ry) % P_MOD
    sign_mask = -int(sign_bit)
    ry = ry ^ ((ry ^ neg_y) & sign_mask)

    return Point(rx, ry, bool(rinf))


def scalar_mul_wnaf_ct(scalar: int, base: Point = G_POINT, w: int = 4) -> Point:
    """
    Скалярное умножение Q = scalar * base методом WNAF
    с Constant-time доступом к предвычисленной таблице.
    Выполняется фиксированное число итераций (256), без ранних выходов.
    """
    if scalar == 0:
        return INF

    # Отрицательный скаляр (на всякий случай) обрабатываем без ветвления
    neg = 1 if scalar < 0 else 0
    d = scalar if scalar >= 0 else -scalar

    table = build_wnaf_table(base, w)
    digits = wnaf_digits_fixed(d, w=w, total_bits=256)

    r = INF
    # Идём от старших разрядов к младшим
    for di in reversed(digits):
        r = point_double(r)

        sign = 1 if di < 0 else 0
        abs_di = di * (1 - 2 * sign)
        idx = (abs_di + 1) // 2

        q = ct_lut_lookup(table, idx, sign)
        r = point_add(r, q)

    if neg:
        r = point_neg(r)
    return r