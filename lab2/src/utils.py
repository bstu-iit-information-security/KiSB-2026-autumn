"""Битовые утилиты для работы с двоичными векторами как со списками 0/1."""

def xor(a: list[int], b: list[int]) -> list[int]:
    """Поразрядное XOR двух векторов одинаковой длины."""
    assert len(a) == len(b)
    return [x ^ y for x, y in zip(a, b)]

def weight(v: list[int]) -> int:
    """Вес Хэмминга — число единиц."""
    return sum(v)

def parity(bits: list[int]) -> int:
    """Проверка на чётность: 0 если чётно, 1 если нечётно."""
    return sum(bits) % 2

def to_str(v: list[int]) -> str:
    return "".join(str(x) for x in v)

def from_str(s: str) -> list[int]:
    return [int(c) for c in s if c in "01"]