import itertools
import random
import math

# Лабораторная работа №2, вариант 3
# Часть 1 — код Хэмминга (dmin=3 или dmin=4).
# Часть 2 — итеративные коды для k=24 по таблице варианта 3.

DEFAULT_WORD = "101100101011001010110010"


def bits(value):
    value = value.strip()
    if not value or any(ch not in "01" for ch in value):
        raise ValueError("Нужно ввести непустую двоичную последовательность из 0 и 1.")
    return [int(ch) for ch in value]


def show_matrix(matrix):
    for row in matrix:
        print(" ".join(map(str, row)))


def hamming_parameters(k):
    r = 0
    while 2 ** r < k + r + 1:
        r += 1
    return r


def hamming_encode(message, dmin):
    """Систематическое кодирование Хэмминга; dmin=4 добавляет общий бит четности."""
    k = len(message)
    r = hamming_parameters(k)
    n = k + r
    code = [0] * n
    data_positions = [pos for pos in range(1, n + 1)
                      if pos & (pos - 1)]

    for pos, bit in zip(data_positions, message):
        code[pos - 1] = bit

    for parity_pos in (1 << i for i in range(r)):
        parity = 0
        for pos in range(1, n + 1):
            if pos & parity_pos:
                parity ^= code[pos - 1]
        code[parity_pos - 1] = parity

    if dmin == 4:
        code.append(sum(code) % 2)

    # H — проверочная матрица. Для расширенного кода добавляется строка общей четности.
    H = []
    for i in range(r):
        row = [((pos >> i) & 1) for pos in range(1, n + 1)]
        if dmin == 4:
            row.append(0)
        H.append(row)
    if dmin == 4:
        H.append([1] * (n + 1))

    return code, H, data_positions, r


def hamming_decode(received, dmin, r):
    """Декодирование. Для dmin=4 реализован SECDED: исправление 1, обнаружение 2 ошибок."""
    y = received[:]
    n = len(y) - (1 if dmin == 4 else 0)
    syndrome = 0
    for pos, bit in enumerate(y[:n], start=1):
        if bit:
            syndrome ^= pos

    overall = sum(y) % 2
    status = "ошибок не обнаружено"

    if dmin == 3:
        if syndrome:
            if syndrome <= n:
                y[syndrome - 1] ^= 1
                status = f"исправлена одиночная ошибка в позиции {syndrome}"
            else:
                status = "обнаружен ненулевой синдром вне допустимых позиций"
    else:
        if syndrome and overall:
            if syndrome <= n:
                y[syndrome - 1] ^= 1
                status = f"исправлена одиночная ошибка в позиции {syndrome}"
            else:
                status = "обнаружена ошибка, позиция не определена"
        elif not syndrome and overall:
            y[-1] ^= 1
            status = "исправлена ошибка общего бита четности"
        elif syndrome and not overall:
            status = "обнаружена двойная ошибка; исправление не выполнялось"

    return y, syndrome, status


def run_hamming():
    raw = input("Информационное слово (не менее 16 бит, Enter — пример): ").strip()
    message = bits(raw or DEFAULT_WORD)
    if len(message) < 16:
        raise ValueError("Длина информационного слова должна быть не меньше 16 бит.")

    dmin = int(input("Минимальное кодовое расстояние (3 или 4, Enter — 4): ") or "4")
    if dmin not in (3, 4):
        raise ValueError("Допустимы только dmin=3 или dmin=4.")

    code, H, data_positions, r = hamming_encode(message, dmin)
    n = len(code)
    print(f"\nk={len(message)}, r={r}, n={n}")
    print(f"Относительная избыточность: {(n-len(message))/len(message):.3f}")
    print(f"Скорость кода: {len(message)/n:.3f}")
    print("Проверочная матрица H:")
    show_matrix(H)
    print("Кодовое слово:", "".join(map(str, code)))

    print("\nПроверка передачи с 0, 1 и 2 ошибками:")
    for error_count in (0, 1, 2):
        received = code[:]
        positions = random.sample(range(n), error_count)
        for pos in positions:
            received[pos] ^= 1
        fixed, syndrome, status = hamming_decode(received, dmin, r)
        decoded = "".join(str(fixed[pos - 1]) for pos in data_positions)
        print(f"Ошибок внесено: {error_count}; позиции (с 1): "
              f"{[p+1 for p in positions]}; синдром: {syndrome}; {status}")
        print(f"Восстановлено исходное кодовое слово: {fixed == code}")
        print(f"Декодированные данные: {decoded}")


def run_hamming_matrices():
    print("Проверочные матрицы кодов Хэмминга для нескольких длин k:")
    for k in (4, 6, 8, 9, 10, 15, 16):
        r = hamming_parameters(k)
        n = k + r
        print(f"\nk={k}, r={r}, n={n}, dmin=3")
        H = [[(pos >> i) & 1 for pos in range(1, n + 1)]
             for i in range(r)]
        show_matrix(H)
        print(f"k={k}, r={r}, n={n+1}, dmin=4 (расширенный код)")
        H_ext = [row + [0] for row in H] + [[1] * (n + 1)]
        show_matrix(H_ext)


def build_iterative_code(message, shape, groups):
    """
    Строит двумерный или трехмерный итеративный код.
    Проверочные биты добавляются после информационной части.
    Группы: 2 — строки/столбцы; 3 — плюс диагонали;
    4 — плюс проверки по третьей координате; 5 — общий паритет.
    """
    capacity = math.prod(shape)
    if len(message) != 24 or capacity != 24:
        raise ValueError("Для варианта 3 требуется ровно 24 информационных бита и матрица на 24 ячейки.")

    code = message[:]
    checks = []

    def add_check(positions):
        parity_position = len(code)
        parity = 0
        for pos in positions:
            parity ^= code[pos]
        code.append(parity)
        checks.append(list(positions) + [parity_position])

    coords = list(itertools.product(*(range(size) for size in shape)))

    # Проверки по первым двум измерениям: строки и столбцы.
    for axis in (0, 1):
        lines = {}
        for index, coord in enumerate(coords):
            key = coord[:axis] + coord[axis + 1:]
            lines.setdefault(key, []).append(index)
        for line in lines.values():
            add_check(line)

    # Дополнительные диагональные проверки в каждой плоскости.
    if groups >= 3:
        rows, cols = shape[:2]
        layers = shape[2] if len(shape) == 3 else 1
        for layer in range(layers):
            for step in (1, -1):
                for start_row in range(rows):
                    for start_col in range(cols):
                        if start_row > 0 and 0 <= start_col - step < cols:
                            continue
                        line = []
                        row, col = start_row, start_col
                        while row < rows and 0 <= col < cols:
                            if len(shape) == 3:
                                line.append((row * cols + col) * layers + layer)
                            else:
                                line.append(row * cols + col)
                            row += 1
                            col += step
                        if len(line) > 1:
                            add_check(line)

    # Для трехмерной матрицы — паритеты вдоль третьего измерения.
    if len(shape) == 3 and groups >= 4:
        lines = {}
        for index, coord in enumerate(coords):
            lines.setdefault((coord[0], coord[1]), []).append(index)
        for line in lines.values():
            add_check(line)

    # Пятая группа — общий контрольный бит.
    if len(shape) == 3 and groups == 5:
        add_check(list(range(24)))

    return code, checks


def syndrome(received, checks):
    value = 0
    for bit_index, check in enumerate(checks):
        parity = 0
        for pos in check:
            parity ^= received[pos]
        if parity:
            value |= (1 << bit_index)
    return value


def make_error_lookup(code_length, checks, max_errors=3):
    """
    Таблица синдромов с приоритетом минимального числа ошибок.
    Если один синдром соответствует нескольким комбинациям одинакового
    минимального веса, он помечается как неоднозначный.
    """
    masks = [0] * code_length
    for check_index, check in enumerate(checks):
        for pos in check:
            masks[pos] |= 1 << check_index

    # Значение: (вес ошибки, комбинация позиций или None).
    lookup = {0: (0, ())}

    for weight in range(1, max_errors + 1):
        for combination in itertools.combinations(range(code_length), weight):
            syn = 0
            for pos in combination:
                syn ^= masks[pos]

            old = lookup.get(syn)
            if old is None:
                # Синдром ещё не встречался.
                lookup[syn] = (weight, combination)
            elif old[0] == weight:
                # Две разные комбинации одного минимального веса.
                lookup[syn] = (weight, None)
            # Если найденная комбинация имеет меньший вес, сохраняем её:
            # это стандартное декодирование по лидеру смежного класса.

    return lookup


def correct_iterative(received, checks, lookup):
    syn = syndrome(received, checks)
    item = lookup.get(syn)
    corrected = received[:]

    if syn == 0:
        return corrected, syn, "синдром нулевой"

    if item is None:
        return corrected, syn, "синдром не найден: исправление не выполнялось"

    weight, combination = item
    if combination is None:
        return corrected, syn, "синдром неоднозначен: исправление не выполнялось"

    for pos in combination:
        corrected[pos] ^= 1

    if syndrome(corrected, checks) == 0:
        return corrected, syn, f"исправлены позиции {[p + 1 for p in combination]}"

    return received[:], syn, "не удалось подтвердить исправление"


def run_iterative():
    # Четыре конфигурации строки варианта 3 таблицы 5.2.
    configurations = (
        (4, 6),
        (3, 8),
        (3, 2, 4),
        (6, 2, 2),
    )
    print("Конфигурации варианта 3 (k=24):")
    for number, shape in enumerate(configurations, start=1):
        print(f"{number}. {' × '.join(map(str, shape))}")

    choice = int(input("Выбери конфигурацию 1–4 (Enter — 3 × 2 × 4): ") or "3")
    if choice not in range(1, 5):
        raise ValueError("Номер конфигурации должен быть от 1 до 4.")
    shape = configurations[choice - 1]

    allowed_groups = (2, 3) if len(shape) == 2 else (2, 3, 4, 5)
    groups = int(input(f"Количество групп паритетов {allowed_groups} (Enter — {allowed_groups[0]}): ")
                 or str(allowed_groups[0]))
    if groups not in allowed_groups:
        raise ValueError("Для выбранной конфигурации указано недопустимое количество групп.")

    raw = input("Информационное слово из 24 бит (Enter — пример): ").strip()
    message = bits(raw or DEFAULT_WORD)
    if len(message) != 24:
        raise ValueError("Для варианта 3 информационное слово должно содержать ровно 24 бита.")

    code, checks = build_iterative_code(message, shape, groups)
    print(f"\nИнформационное слово: {''.join(map(str, message))}")
    print(f"Структура матрицы: {' × '.join(map(str, shape))}")
    print(f"Количество групп паритетов: {groups}")
    print(f"Количество проверочных битов: {len(code)-len(message)}")
    print(f"Длина кодового слова: {len(code)}")
    print(f"Скорость кода: {len(message)/len(code):.3f}")
    print("Кодовое слово:", "".join(map(str, code)))

    lookup = make_error_lookup(len(code), checks, max_errors=3)

    error_count = int(input(f"Сколько ошибок внести (0–{len(code)}, Enter — 1): ") or "1")
    if not 0 <= error_count <= len(code):
        raise ValueError("Количество ошибок выходит за допустимые пределы.")
    received = code[:]
    positions = random.sample(range(len(received)), error_count)
    for pos in positions:
        received[pos] ^= 1

    corrected, syn, status = correct_iterative(received, checks, lookup)
    print(f"\nОшибочные позиции (с 1): {[p+1 for p in positions]}")
    print(f"Синдром: {syn}")
    print("Принятое слово:       ", "".join(map(str, received)))
    print("После декодирования:  ", "".join(map(str, corrected)))
    print("Результат:", status)
    print("Совпадает с исходным кодовым словом:", corrected == code)
    if corrected == code:
        print("Информационная часть:", "".join(map(str, corrected[:24])))

    print("\nСтатистическая проверка: по 100 случайных комбинаций ошибок.")
    successes = {}
    for weight in (1, 2, 3):
        successes[weight] = 0
        for _ in range(100):
            trial = code[:]
            for pos in random.sample(range(len(trial)), weight):
                trial[pos] ^= 1
            fixed, _, _ = correct_iterative(trial, checks, lookup)
            successes[weight] += (fixed == code)
    print(f"N1={successes[1]}/100; N2={successes[2]}/100; N3={successes[3]}/100")
    print("N2/N1 =", f"{successes[2]/successes[1]:.3f}" if successes[1] else "не определяется")
    print("N3/N1 =", f"{successes[3]/successes[1]:.3f}" if successes[1] else "не определяется")


def main():
    print("Лабораторная работа №2 — вариант 3")
    print("1. Кодирование/декодирование кодом Хэмминга")
    print("2. Проверочные матрицы Хэмминга")
    print("3. Итеративный код (таблица 5.2, k=24)")
    choice = input("Выберите пункт: ").strip()
    if choice == "1":
        run_hamming()
    elif choice == "2":
        run_hamming_matrices()
    elif choice == "3":
        run_iterative()
    else:
        print("Нужно выбрать 1, 2 или 3.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, IndexError) as error:
        print("Ошибка:", error)
