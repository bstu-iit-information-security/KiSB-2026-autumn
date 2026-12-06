"""Лабораторная работа №2, вариант 5. Только стандартная библиотека."""
import argparse
import random
from collections import defaultdict
from itertools import combinations
from pathlib import Path


def binary(data):
    return ''.join(f'{byte:08b}' for byte in data)


def xor(values):
    result = 0
    for value in values:
        result ^= value
    return result


def syndrome(word, columns):
    return xor(c for b, c in zip(word, columns) if b == '1')


def flip(word, positions):
    result = list(word)
    for i in positions:
        result[i] = str(1 - int(result[i]))
    return ''.join(result)


def matrix(columns, r):
    for i in range(r):
        print(''.join(str(c >> i & 1) for c in columns))


def hamming(data, extended=False):
    k, r = len(data), 1
    while 2**r < k + r + 1:
        r += 1
    # H = [P^T | I], информационные столбцы не единичные.
    cols = sorted((i for i in range(1, 2**r) if i.bit_count() > 1),
                  key=lambda i: (i.bit_count(), i))[:k]
    cols += [1 << i for i in range(r)]
    parity = syndrome(data, cols[:k])
    code = data + ''.join(str(parity >> i & 1) for i in range(r))
    if extended:
        code += str(code.count('1') % 2)
        cols = [c | (1 << r) for c in cols] + [1 << r]
        r += 1
    return code, cols, r


def hamming_decode(word, cols, extended):
    s = syndrome(word, cols)
    if s == 0:
        return word, (), 'синдром 0'
    if extended and not (s & (1 << (max(cols).bit_length() - 1))):
        return word, None, 'обнаружена двойная ошибка'
    if s in cols:
        pos = (cols.index(s),)
        return flip(word, pos), pos, 'исправление одного бита'
    return word, None, 'ошибка без однозначной позиции'


def parity_groups(rows, cols, layers, count):
    groups = [defaultdict(list) for _ in range(count)]
    for z in range(layers):
        for i in range(rows):
            for j in range(cols):
                pos = (z * rows + i) * cols + j
                # В 2D обычные диагонали; в 3D объединённые циклические.
                d1 = i + j if layers == 1 else (i + j) % max(rows, cols)
                d2 = (j - i) % max(rows, cols)
                keys = [(z, i), (z, j), (z, d1), (z, d2), (i, j)]
                for group, key in zip(groups, keys):
                    group[key].append(pos)
    return [indices for group in groups for indices in group.values()]


def iterative(data, rows, cols, layers, count):
    groups = parity_groups(rows, cols, layers, count)
    checks = [sum(int(data[i]) for i in g) % 2 for g in groups]
    columns = [0] * len(data)
    for j, group in enumerate(groups):
        for i in group:
            columns[i] |= 1 << j
    columns += [1 << j for j in range(len(groups))]
    return data + ''.join(map(str, checks)), columns


def leaders(columns, radius=3):
    # Таблица минимальных синдромов. None: несколько равных лидеров.
    table = {0: (0, ())}
    for weight in range(1, radius + 1):
        for positions in combinations(range(len(columns)), weight):
            s = xor(columns[i] for i in positions)
            if s not in table:
                table[s] = (weight, positions)
            elif table[s][0] == weight:
                table[s] = (weight, None)
    return table


def iterative_decode(word, columns, table):
    weight, positions = table.get(syndrome(word, columns), (None, None))
    return (flip(word, positions) if positions is not None else word,
            weight, positions)


def experiment(code, columns, table, trials, errors, rng):
    detected = identified = corrected = 0
    for _ in range(trials):
        positions = rng.sample(range(len(code)), errors)
        received = flip(code, positions)
        result, weight, _ = iterative_decode(received, columns, table)
        detected += syndrome(received, columns) != 0
        identified += weight == errors
        corrected += result == code
    return detected, identified, corrected


def main():
    parser = argparse.ArgumentParser(description='ЛР №2, вариант 5')
    parser.add_argument('--file', type=Path, help='текстовый файл UTF-8')
    parser.add_argument('--bits', default='0111011110' * 4,
                        help='40 бит для итеративного кода')
    parser.add_argument('--trials', type=int, default=100)
    parser.add_argument('--errors', type=int, default=3)
    parser.add_argument('--seed', type=int, default=5)
    args = parser.parse_args()
    if len(args.bits) != 40 or set(args.bits) - {'0', '1'}:
        parser.error('--bits: требуется ровно 40 двоичных символов')
    if args.trials < 1 or not 1 <= args.errors <= 53:
        parser.error('trials >= 1, errors от 1 до 53')
    raw = args.file.read_bytes() if args.file else b'TEST 2026'
    if len(raw) < 6:
        parser.error('текст должен содержать не менее 48 бит')
    data = binary(raw)
    rng = random.Random(args.seed)
    print('Лабораторная работа №2, вариант 5')
    print('\nЧасть 1. Код Хемминга')
    print('Сообщение:', raw.decode('utf-8', errors='replace'))
    print('Xk:', data)
    for extended in (False, True):
        code, columns, r = hamming(data, extended)
        print(f'\nd_min={3 + extended}; k={len(data)}, r={r}, n={len(code)}')
        print('H:')
        matrix(columns, r)
        print('Xr:', code[len(data):], '\nXn:', code)
        assert syndrome(code, columns) == 0
        for i in range(len(code)):
            assert hamming_decode(flip(code, [i]), columns, extended)[0] == code
        if extended:
            for pair in combinations(range(len(code)), 2):
                assert hamming_decode(flip(code, pair), columns, True)[1] is None
        for errors in (0, 1, 2):
            positions = rng.sample(range(len(code)), errors)
            received = flip(code, positions)
            result, found, status = hamming_decode(received, columns, extended)
            vector = flip('0' * len(code), found) if found is not None else 'не определён'
            print(f'Ошибок={errors}; позиции={[p+1 for p in positions]}')
            print('Yn:', received, '\nYr:', received[len(data):])
            recomputed = hamming(received[:len(data)], extended)[0]
            print("Yr':", recomputed[len(data):])
            print('S:', format(syndrome(received, columns), f'0{r}b')[::-1])
            print('En:', vector, '\nYn\':', result)
            print(status, '; восстановлено:', result == code)
    print('\nЧасть 2. Итеративные коды')
    print('Xk:', args.bits)
    print('Размер; групп; r; n; ошибок; обнаружено; кратность; исправлено')
    for rows, cols, z in [(5, 8, 1), (4, 10, 1), (5, 4, 2), (2, 10, 2)]:
        size = f'{rows}x{cols}' + (f'x{z}' if z > 1 else '')
        for count in range(2, 4 if z == 1 else 6):
            code, columns = iterative(args.bits, rows, cols, z, count)
            table = leaders(columns)
            assert syndrome(code, columns) == 0
            for i in range(len(code)):
                assert iterative_decode(flip(code, [i]), columns, table)[0] == code
            print(f'\n{size}, групп={count}, Xn={code}')
            for errors in sorted({1, 2, 3, args.errors}):
                d, m, c = experiment(code, columns, table, args.trials, errors, rng)
                print(f'{size}; {count}; {len(code)-40}; {len(code)}; {errors}; '
                      f'{d}/{args.trials}; {m}/{args.trials}; {c}/{args.trials}')
            positions = rng.sample(range(len(code)), args.errors)
            received = flip(code, positions)
            result, weight, found = iterative_decode(received, columns, table)
            print('Ошибки:', [i+1 for i in positions], 'найдены:',
                  [i+1 for i in found] if found is not None else 'неоднозначно')
            print('Yn:', received, '\nYn\':', result)
            print('S:', format(syndrome(received, columns),
                               f'0{len(code)-40}b')[::-1])
    print('\nСамопроверка: все одиночные ошибки и двойные SECDED — OK')


if __name__ == '__main__':
    main()
