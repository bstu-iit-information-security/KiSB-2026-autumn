# Лабораторная работа №5. Итеративные коды. Вариант 3
# Python 3.10+
from itertools import combinations
from time import perf_counter
import random
 
K = 24
 
# Вариант 3, таблица 5.2:
# (k1, k2, z, максимальное число групп паритетов)
CONFIGS = [
    ("4x6, 2D", 4, 6, 1, (2, 3)),
    ("3x8, 2D", 3, 8, 1, (2, 3)),
    ("3x3x4, 3D", 3, 3, 4, (2, 3, 4, 5)),
    ("6x2x2, 3D", 6, 2, 2, (2, 3, 4, 5)),
]
 
def normalize_message(s):
    s = ''.join(ch for ch in s if ch in '01')
    if len(s) != K:
        raise ValueError(f"Нужно ввести ровно {K} двоичных бит.")
    return [int(x) for x in s]
 
def make_cells(k1, k2, z):
    """Индексы информационных ячеек в 2D/3D структуре.
       Для 3x3x4 имеется 36 ячеек: оставшиеся после 24 бит заполняются нулями."""
    if z == 1:
        return [(i, j, 0) for i in range(k1) for j in range(k2)]
    return [(i, j, t) for i in range(k1) for j in range(k2) for t in range(z)]
 
def line_families(cells, k1, k2, z):
    """Возвращает семейства проверок. Каждая проверка — множество ячеек."""
    # Семейство 1: строки (вдоль первой координаты)
    f1 = [[c for c in cells if c[1] == j and c[2] == t]
          for j in range(k2) for t in range(z)]
    # Семейство 2: столбцы (вдоль второй координаты)
    f2 = [[c for c in cells if c[0] == i and c[2] == t]
          for i in range(k1) for t in range(z)]
    families = [f1, f2]
    if z > 1:
        # Семейство 3: линии вдоль третьей координаты
        f3 = [[c for c in cells if c[0] == i and c[1] == j]
              for i in range(k1) for j in range(k2)]
        families.append(f3)
 
    # Дополнительные диагональные проверки в каждом слое.
    # Они включаются как 4-я и 5-я группы, если они запрошены.
    d1, d2 = [], []
    for t in range(z):
        for delta in range(-(k1 - 1), k2):
            line = [c for c in cells if c[2] == t and c[1] - c[0] == delta]
            if len(line) >= 2:
                d1.append(line)
        for total in range(k1 + k2 - 1):
            line = [c for c in cells if c[2] == t and c[0] + c[1] == total]
            if len(line) >= 2:
                d2.append(line)
    families.extend([d1, d2])
    return families
 
def build_checks(k1, k2, z, group_count):
    cells = make_cells(k1, k2, z)
    families = line_families(cells, k1, k2, z)
    checks = []
    for family_no in range(group_count):
        for line_no, line in enumerate(families[family_no]):
            checks.append((family_no + 1, line_no, line))
    return cells, checks
 
def encode(message, k1, k2, z, group_count):
    cells, checks = build_checks(k1, k2, z, group_count)
    data = {cell: 0 for cell in cells}
    for cell, bit in zip(cells, message):
        data[cell] = bit
    parity = []
    for family, line_no, line in checks:
        parity.append(sum(data[c] for c in line) % 2)
    return data, parity, checks, cells
 
def syndrome(data, parity, checks):
    result = []
    for p, (_, _, line) in zip(parity, checks):
        result.append((sum(data[c] for c in line) + p) % 2)
    return tuple(result)
 
def inject_errors(data, parity, positions, checks):
    d = data.copy()
    p = parity.copy()
    # Нумерация позиций: сначала информационные ячейки, затем проверочные биты.
    cells = list(data)
    for pos in positions:
        if pos < len(cells):
            d[cells[pos]] ^= 1
        else:
            q = pos - len(cells)
            if 0 <= q < len(p):
                p[q] ^= 1
    return d, p
 
def correct_single_error(data, parity, checks):
    s = syndrome(data, parity, checks)
    failed = {i for i, bit in enumerate(s) if bit}
    if not failed:
        return data.copy(), parity.copy(), "Ошибок не обнаружено", False
 
    cells = list(data)
    candidates = []
    # Ошибка в информационном бите: должны сработать все проверки,
    # в линии которых находится соответствующая ячейка.
    for pos, cell in enumerate(cells):
        expected = {i for i, (_, _, line) in enumerate(checks) if cell in line}
        if expected == failed:
            candidates.append(("data", pos, cell))
    # Ошибка в проверочном бите влияет ровно на одну проверку.
    for pos in range(len(parity)):
        if failed == {pos}:
            candidates.append(("parity", pos, None))
 
    if len(candidates) != 1:
        return data.copy(), parity.copy(), (
            "Ошибка обнаружена, но однозначно исправить её нельзя "
            f"(число кандидатов: {len(candidates)})"
        ), False
 
    kind, pos, cell = candidates[0]
    d, p = data.copy(), parity.copy()
    if kind == "data":
        d[cell] ^= 1
        msg = f"Исправлена информационная ошибка в позиции {pos + 1}"
    else:
        p[pos] ^= 1
        msg = f"Исправлена ошибка проверочного бита №{pos + 1}"
    return d, p, msg, True
 
def run_configuration(message, cfg, errors_to_test=2):
    name, k1, k2, z, group_counts = cfg
    print(f"\n========== {name} ==========")
    for group_count in group_counts:
        run_one_group_count(message, name, k1, k2, z, group_count, errors_to_test)
 
def run_one_group_count(message, name, k1, k2, z, group_count, errors_to_test):
    data, parity, checks, cells = encode(message, k1, k2, z, group_count)
    total_len = len(cells) + len(parity)
    print(f"\n--- Число групп паритетов: {group_count} ---")
    print(f"Информационная длина: {K}; ячеек структуры: {len(cells)}")
    if len(cells) > K:
        print(f"Дополнение структуры нулями: {len(cells) - K}")
    print(f"Число проверочных битов: {len(parity)}")
    print("Проверочные биты:", ''.join(map(str, parity)))
    print("Длина кодового слова:", total_len)
 
    tests = [0, min(5, total_len - 1), total_len - 1]
    for pos in sorted(set(tests)):
        bad_data, bad_parity = inject_errors(data, parity, [pos], checks)
        fixed_data, fixed_parity, result, corrected = correct_single_error(
            bad_data, bad_parity, checks)
        restored = (fixed_data == data and fixed_parity == parity)
        print(f"Ошибка в позиции {pos + 1}: {result}; восстановление: "
              f"{'да' if restored else 'нет'}")
 
    counts = {1: [0, 0], 2: [0, 0]}
    start = perf_counter()
    for weight in range(1, errors_to_test + 1):
        for positions in combinations(range(total_len), weight):
            bd, bp = inject_errors(data, parity, positions, checks)
            syn = syndrome(bd, bp, checks)
            if any(syn):
                counts[weight][0] += 1
            fd, fp, _, corrected = correct_single_error(bd, bp, checks)
            if corrected and fd == data and fp == parity:
                counts[weight][1] += 1
    elapsed = perf_counter() - start
    for weight, (detected, fixed) in counts.items():
        print(f"{weight} ошибка(и): обнаружено {detected}, "
              f"исправлено корректно {fixed}")
    print(f"Время анализа: {elapsed:.6f} с")
    print(f"Проверок сформировано: {len(checks)}")
    return data, parity, checks
 
def main():
    print("Итеративное кодирование данных — лабораторная работа №5, вариант 3")
    print("Введите 24-битное информационное слово.")
    message = normalize_message(input("Xk = ").strip())
    print("Исходное слово:", ''.join(map(str, message)))
    for cfg in CONFIGS:
        run_configuration(message, cfg)
 
if __name__ == "__main__":
    main()
