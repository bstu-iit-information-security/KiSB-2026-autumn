"""Код Хемминга с d_min = 4. Вход — байты текстового файла."""

import argparse
from pathlib import Path
from random import Random


def parity_columns(k):
    """Столбцы H = [P | I], упакованные в целые числа."""
    r = 2
    while (1 << r) < k + r + 1:
        r += 1
    candidates = sorted(range(1, 1 << r), key=lambda item: (item.bit_count(), item))
    data_columns = [item for item in candidates if item.bit_count() >= 2][:k]
    # Последняя строка исходно состоит из единиц. После сложения с
    # предыдущими строками проверочные столбцы снова образуют I.
    extended = tuple(item | ((1 ^ (item.bit_count() & 1)) << r) for item in data_columns)
    return extended + tuple(1 << row for row in range(r + 1)), r + 1


def as_bits(number, count):
    return "".join(str((number >> row) & 1) for row in range(count))


def syndrome(word, columns):
    value = 0
    for bit, column in zip(word, columns, strict=True):
        if bit == "1":
            value ^= column
    return value


def flip(word, positions):
    output = list(word)
    for position in positions:
        output[position] = "1" if output[position] == "0" else "0"
    return "".join(output)


def decode(received, columns):
    value = syndrome(received, columns)
    total_parity = value.bit_count() & 1
    if value == 0:
        return value, (), "Синдром нулевой"
    if total_parity and value in columns:
        return value, (columns.index(value),), "Одиночная ошибка исправляется"
    if not total_parity:
        return value, None, "Обнаружена двойная ошибка (в опыте до двух ошибок)"
    return value, None, "Синдром не соответствует одиночной ошибке"


def analyse(data, rng):
    k = len(data) * 8
    if k < 16:
        raise ValueError("Информационное слово должно содержать не менее 16 бит")
    source = "".join(f"{byte:08b}" for byte in data)
    columns, r = parity_columns(k)
    n = k + r
    parity = as_bits(syndrome(source, columns[:k]), r)
    sent = source + parity
    rows = [" ".join(str((column >> row) & 1) for column in columns) for row in range(r)]
    lines = [
        f"Исходные байты (hex) = {data.hex(' ')}",
        f"k = {k}, r = {r}, n = {n}, d_min = 4",
        "H = [P | I]", *rows,
        f"Xk = {source}", f"Xr = {parity}", f"Xn = {sent}",
    ]
    for count in (0, 1, 2):
        errors = sorted(rng.sample(range(n), count))
        received = flip(sent, errors)
        value, positions, status = decode(received, columns)
        detected = [position + 1 for position in positions] if positions is not None else None
        lines.extend([
            "", f"Кратность = {count}, внесённые позиции = {[i + 1 for i in errors]}",
            f"Внесённый вектор = {flip('0' * n, errors)}",
            f"Yn = {received}", f"Yk = {received[:k]}", f"Yr = {received[k:]}",
            f"Yr' = {as_bits(syndrome(received[:k], columns[:k]), r)}",
            f"S = {as_bits(value, r)}", status,
        ])
        if positions is None:
            lines.extend(["En = не определён", "Yn' = не получено"])
            continue
        error_vector = flip("0" * n, positions)
        corrected = flip(received, positions)
        lines.extend([
            f"Определённые позиции = {detected}", f"En = {error_vector}",
            f"Yn' = {corrected}", f"Yn' = Xn: {corrected == sent}",
        ])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="текстовый файл, читается побайтно")
    parser.add_argument("--seed", type=int, default=6, help="начальное значение генератора ошибок")
    parser.add_argument("--output", type=Path, default=Path("hamming.txt"), help="файл анализа")
    args = parser.parse_args()
    try:
        data = args.input.read_bytes()
        report = f"Исходное сообщение = {data.decode('utf-8-sig', errors='backslashreplace')!r}\n"
        report += f"Seed = {args.seed}\n" + analyse(data, Random(args.seed))
        args.output.write_text(report, encoding="utf-8")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(report, end="")


if __name__ == "__main__":
    main()
