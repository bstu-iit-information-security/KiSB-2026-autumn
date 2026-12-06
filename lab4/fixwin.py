# Модуль 3: метод фиксированного окна с доступом к таблице без утечек через кэш
from jacobi import Point

W = 4                       # ширина окна, бит
SIZE = 1 << W               # 16 элементов таблицы
WINDOWS = 256 // W          # 64 окна - всегда одинаково для любого k


def build_table(pt):
    # T[i] = i * pt, T[0] = O
    T = [Point.inf(), pt]
    for i in range(2, SIZE):
        T.append(T[i - 1].add(pt))
    return T


def select(T, idx):
    # читаем ВСЕ 16 элементов, нужный выбирается маской (0 или -1)
    X = Y = Z = 0
    for i in range(SIZE):
        eq = (((i ^ idx) - 1) >> W) & 1     # 1 только если i == idx
        m = -eq
        X |= T[i].X & m
        Y |= T[i].Y & m
        Z |= T[i].Z & m
    return Point(X, Y, Z)


def mul_fixed(k, pt):
    T = build_table(pt)
    R = Point.inf()
    for i in reversed(range(WINDOWS)):      # от старшего окна к младшему
        for _ in range(W):
            R = R.double()
        idx = (k >> (W * i)) & (SIZE - 1)   # очередные 4 бита скаляра
        R = R.add(select(T, idx))           # сложение выполняется всегда
    return R
