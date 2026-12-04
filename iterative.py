"""Код с проверками по строкам, столбцам, диагоналям и слоям."""

import argparse
from collections import defaultdict
from itertools import combinations, groupby
from math import prod
from random import Random

from hamming import as_bits, flip, syndrome


class IterativeCode:
    def __init__(self, rows, cols, layers, directions):
        two_dimensional = layers == 1
        if min(rows, cols, layers) < 1 or not 2 <= directions <= (3 if two_dimensional else 5):
            raise ValueError("Нужны положительные размеры и 2–3 (2D) или 2–5 (3D) групп")
        checks = defaultdict(list)
        self.k = rows * cols * layers
        for z in range(layers):
            for row in range(rows):
                for col in range(cols):
                    index = (z * rows + row) * cols + col
                    checks["H", z, row].append(index)
                    checks["V", z, col].append(index)
                    if directions >= 3:
                        diagonal = (row + col) if two_dimensional else (row + col) % cols
                        checks["D+", z, diagonal].append(index)
                    if directions >= 4:
                        checks["D-", z, (col - row) % cols].append(index)
                    if directions >= 5:
                        checks["Z", row, col].append(index)
        if two_dimensional:
            checks["HV",] = range(self.k)
        order = {"H": 0, "V": 1, "D+": 2, "D-": 3, "Z": 4, "HV": 5}
        self.checks = tuple(sorted(checks, key=lambda check: (order[check[0]], check[1:])))
        self.r = len(self.checks)
        data_columns = [0] * self.k
        for row, check in enumerate(self.checks):
            for index in checks[check]:
                data_columns[index] |= 1 << row
        self.columns = (*data_columns, *(1 << row for row in range(self.r)))

        # Для синдрома оставляем единственный шаблон минимального веса.
        # None означает несколько равноценных шаблонов.
        singles = self._patterns((index,) for index in range(self.n))
        pairs = self._patterns(combinations(range(self.n), 2))
        self._corrections = pairs | singles

    @property
    def n(self):
        return self.k + self.r

    def _patterns(self, patterns):
        result = {}
        for positions in patterns:
            value = 0
            for position in positions:
                value ^= self.columns[position]
            if value:
                result[value] = None if value in result else positions
        return result

    def encode(self, data):
        if len(data) != self.k or set(data) - {"0", "1"}:
            raise ValueError(f"Ожидалось двоичное слово из {self.k} бит")
        return data + as_bits(syndrome(data, self.columns[:self.k]), self.r)

    def decode(self, received):
        if len(received) != self.n or set(received) - {"0", "1"}:
            raise ValueError(f"Ожидалось кодовое слово из {self.n} бит")
        value = syndrome(received, self.columns)
        positions = self._corrections.get(value) if value else ()
        corrected = flip(received, positions) if positions else received
        return value, positions, corrected


def experiment(code, sent, count, trials, rng):
    detected = right_count = restored = 0
    for _ in range(trials):
        corrupted = flip(sent, rng.sample(range(code.n), count))
        value, positions, corrected = code.decode(corrupted)
        detected += value != 0
        right_count += positions is not None and len(positions) == count
        restored += corrected == sent
    return detected, right_count, restored


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bits", help="информационное слово")
    parser.add_argument("rows", type=int)
    parser.add_argument("cols", type=int)
    parser.add_argument("--layers", type=int, default=1)
    parser.add_argument("--groups", type=int, choices=(2, 3, 4, 5))
    parser.add_argument("--errors", type=int, default=1, help="кратность в показанном опыте")
    parser.add_argument("--trials", type=int, default=500, help="число опытов на каждую кратность")
    parser.add_argument("--seed", type=int, default=6)
    args = parser.parse_args()
    if args.trials < 1 or len(args.bits) != prod((args.rows, args.cols, args.layers)):
        parser.error("Число опытов должно быть положительным, а длина слова — равна объёму матрицы")
    groups = (args.groups,) if args.groups else range(2, 4 if args.layers == 1 else 6)
    try:
        for directions in groups:
            code = IterativeCode(args.rows, args.cols, args.layers, directions)
            sent = code.encode(args.bits)
            if not 1 <= args.errors <= code.n:
                raise ValueError(f"Кратность должна быть от 1 до {code.n}")
            rng = Random(args.seed)
            errors = sorted(rng.sample(range(code.n), args.errors))
            received = flip(sent, errors)
            value, positions, corrected = code.decode(received)
            print(f"Групп = {directions}, k = {code.k}, r = {code.r}, n = {code.n}, "
                  f"r/n = {code.r / code.n:.3f}, k/n = {code.k / code.n:.3f}")
            print(f"Xk = {args.bits}")
            for z in range(args.layers):
                print(f"Слой {z + 1}")
                for row in range(args.rows):
                    offset = (z * args.rows + row) * args.cols
                    print(" ".join(args.bits[offset:offset + args.cols]))
            for name, checks in groupby(zip(code.checks, sent[code.k:]), key=lambda item: item[0][0]):
                print(f"{name} = " + "".join(bit for _, bit in checks))
            print(f"Xr = {sent[code.k:]}\nXn = {sent}\nYn = {received}")
            print(f"Внесённые позиции = {[i + 1 for i in errors]}")
            print(f"S = {as_bits(value, code.r)}")
            if positions is None:
                print("Синдром ненулевой, единственное исправление не найдено.")
            else:
                print(f"Определённые позиции = {[i + 1 for i in positions]}")
            print(f"Yn' = {corrected}, совпадение с Xn: {corrected == sent}")
            print("Кратность | N1 | Ненулевой S | N2/N1 | N3/N1")
            for count in range(1, min(max(4, args.errors), code.n) + 1):
                detected, right_count, restored = experiment(code, sent, count, args.trials, rng)
                print(f"{count} | {args.trials} | {detected}/{args.trials} | "
                      f"{right_count}/{args.trials} | {restored}/{args.trials}")
            print()
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
