"""Генерация всех ошибок заданной кратности для вектора длины n."""
from itertools import combinations

def all_errors(n: int, t: int) -> list[list[int]]:
    """Все векторы длины n с ровно t единицами."""
    out = []
    for pos in combinations(range(n), t):
        e = [0] * n
        for p in pos:
            e[p] = 1
        out.append(e)
    return out