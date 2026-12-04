"""Лабораторная №2: код Хемминга и итеративные коды."""
import argparse
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from random import Random


def syndrome(word, columns):
    value = 0
    for bit, column in enumerate(columns):
        if word >> bit & 1:
            value ^= column
    return value


def bits(word, length):
    """Биты в порядке столбцов матрицы, начиная с позиции 1."""
    return format(word, f"0{length}b")[::-1]


def hamming_columns(k):
    parity = 2
    while (1 << parity) < k + parity + 1:
        parity += 1
    data = [j for j in range(1, k + parity + 1) if j.bit_count() > 1]
    core = data + [1 << j for j in range(parity)]
    overall = 1 << parity
    return [column | overall for column in core] + [overall]


def encode_hamming(data, k, columns):
    checks = syndrome(data, columns) & ((1 << (len(columns) - k - 1)) - 1)
    word = data | (checks << k)
    return word | ((word.bit_count() & 1) << (len(columns) - 1))


def decode_hamming(word, columns):
    digest = syndrome(word, columns)
    if not digest:
        return word, 0, "ошибок не обнаружено"
    if digest in columns:
        error = 1 << columns.index(digest)
        return word ^ error, error, "исправлена одиночная ошибка"
    return word, 0, "обнаружена неисправимая ошибка"


def inject(word, count, length, rng):
    positions = sorted(rng.sample(range(length), count))
    error = sum(1 << pos for pos in positions)
    return word ^ error, positions


def demo_hamming(text, rng):
    raw = "".join(f"{byte:08b}" for byte in text.encode("utf-8"))
    if len(raw) < 16:
        raise ValueError("Исходное сообщение должно содержать не менее 16 бит")
    k = len(raw)
    data = int(raw[::-1], 2)
    columns = hamming_columns(k)
    n, r = len(columns), len(columns) - k
    word = encode_hamming(data, k, columns)
    print(f"Текст: {text!r}\nk={k}, r={r}, n={n}, d_min=4")
    print("H:")
    for row in range(r):
        print(" ".join(str(column >> row & 1) for column in columns))
    print(f"X_k={raw}\nX_r={bits(word >> k, r)}\nX_n={bits(word, n)}")
    for count in range(3):
        received, positions = inject(word, count, n, rng)
        fixed, error, status = decode_hamming(received, columns)
        parity = encode_hamming(received & ((1 << k) - 1), k, columns)
        print(f"Ошибок: {count}; позиции: {[i + 1 for i in positions]}")
        print(f"Y_k={bits(received & ((1 << k) - 1), k)}")
        print(f"Y_r={bits(received >> k, r)}; Y_r'={bits(parity >> k, r)}")
        print(f"S={bits(syndrome(received, columns), r)}; E={bits(error, n)}")
        print(f"Y_n={bits(received, n)}; результат={bits(fixed, n)}; {status}")


CONFIGS = ((4, 5, 1), (2, 10, 1), (2, 5, 2), (2, 2, 5))


def iterative_columns(rows, cols, depth, groups):
    """Столбцы H=[A|I] для выбранных групп проверок."""
    cells = [(x, y, z) for z in range(depth) for y in range(rows) for x in range(cols)]
    families = (
        lambda x, y, z: (y, z),
        lambda x, y, z: (x, z),
        lambda x, y, z: ((x - y) % cols, z),
        lambda x, y, z: ((x + y) % cols, z),
        lambda x, y, z: (x, y),
    )
    columns = [0] * len(cells)
    index = 0
    for key in families[:groups]:
        lines = defaultdict(list)
        for pos, cell in enumerate(cells):
            lines[key(*cell)].append(pos)
        for line in sorted(lines):
            for pos in lines[line]:
                columns[pos] |= 1 << index
            index += 1
    return columns + [1 << j for j in range(index)]


def error_table(columns, limit=4):
    """Для каждого синдрома хранит единственный лидер минимального веса."""
    leaders = {0: (0, 0)}
    for weight in range(1, limit + 1):
        for positions in combinations(range(len(columns)), weight):
            digest = 0
            error = 0
            for pos in positions:
                digest ^= columns[pos]
                error |= 1 << pos
            if digest not in leaders:
                leaders[digest] = (weight, error)
            elif leaders[digest][0] == weight:
                leaders[digest] = (weight, None)
    return leaders


def experiment(data, trials, rng):
    for rows, cols, depth in CONFIGS:
        for groups in range(2, 4 if depth == 1 else 6):
            columns = iterative_columns(rows, cols, depth, groups)
            n = len(columns)
            leaders = error_table(columns)
            word = data | (syndrome(data, columns[:20]) << 20)
            dims = "×".join(map(str, (rows, cols) if depth == 1 else (rows, cols, depth)))
            print(f"{dims}, групп={groups}, r={n - 20}, n={n}, X_n={bits(word, n)}")
            for weight in range(1, 5):
                detected = identified = corrected = 0
                for _ in range(trials):
                    received, _ = inject(word, weight, n, rng)
                    digest = syndrome(received, columns)
                    estimate, error = leaders.get(digest, (None, None))
                    detected += bool(digest)
                    identified += estimate == weight
                    corrected += error is not None and received ^ error == word
                print(f"{dims};{groups};{weight};{detected};{identified};{corrected};{trials}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    hamming = commands.add_parser("hamming")
    hamming.add_argument("file", type=Path)
    hamming.add_argument("--seed", type=int, default=66)
    iterative = commands.add_parser("iterative")
    iterative.add_argument("data", help="информационное слово из 20 битов")
    iterative.add_argument("--trials", type=int, default=500)
    iterative.add_argument("--seed", type=int, default=66)
    args = parser.parse_args()
    try:
        if args.command == "hamming":
            demo_hamming(args.file.read_text(encoding="utf-8"), Random(args.seed))
        else:
            if len(args.data) != 20 or set(args.data) - {"0", "1"}:
                parser.error("Нужно ровно 20 двоичных символов")
            if args.trials < 1:
                parser.error("Число испытаний должно быть положительным")
            experiment(int(args.data[::-1], 2), args.trials, Random(args.seed))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
