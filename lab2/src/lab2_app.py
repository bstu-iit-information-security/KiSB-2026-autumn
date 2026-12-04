#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Лабораторная работа №2 (ч.1 — код Хемминга, ч.2 — итеративные коды), вариант 4.

Приложение кодирует/декодирует двоичные данные линейными кодами:
  * код Хемминга с d_min = 3 и d_min = 4 (лаб. №4);
  * итеративный код (2D / 3D матрица, группы паритетов 2..5) (лаб. №5, вариант 4: k = 32).

Запуск (примеры):
  python lab2_app.py hamming --text "Hello" --dmin 3 --errors 1
  python lab2_app.py hamming --bits 1001110010110101 --dmin 4 --errors 2
  python lab2_app.py iter --row 3 --groups 5 --errors 3
  python lab2_app.py iter --row 1 --groups 3 --bits 10110011101011110000111100110101 --errors 2
  python lab2_app.py stats-hamming
  python lab2_app.py stats-iter
"""
import argparse, random, sys, json
from itertools import combinations
from math import comb

# ---------------------------------------------------------------- утилиты
def text_to_bits(text):
    """Текст -> строка бит (UTF-8; для ASCII это ASCII-коды, 8 бит на символ)."""
    return "".join(f"{b:08b}" for b in text.encode("utf-8"))

def bits_to_int(bits):            # bits[i] -> бит с номером i
    v = 0
    for i, b in enumerate(bits):
        if int(b):
            v |= 1 << i
    return v

def int_to_bits(v, n):
    return "".join("1" if (v >> i) & 1 else "0" for i in range(n))

def parity(x):
    return bin(x).count("1") & 1

# ---------------------------------------------------------------- линейный код
class LinearCode:
    """
    Систематический линейный код, заданный столбцами проверочной матрицы H = [P' | I].
    info_cols[i] — столбец H (r-битное число) для i-го информационного бита.
    Кодовое слово: биты 0..k-1 — информационные X_k, биты k..n-1 — избыточные X_r.
    """
    def __init__(self, info_cols, r, labels=None, name=""):
        self.k, self.r, self.n = len(info_cols), r, len(info_cols) + r
        self.info_cols = list(info_cols)
        self.cols = list(info_cols) + [1 << j for j in range(r)]
        self.labels = labels or [f"c{j}" for j in range(r)]
        self.name = name
        # маски строк H по всем n позициям слова
        self.hmask = [0] * r
        for pos, c in enumerate(self.cols):
            for j in range(r):
                if (c >> j) & 1:
                    self.hmask[j] |= 1 << pos
        self.table = None

    # --- кодирование: X_r = X_k * P  (по модулю 2)
    def parity_bits(self, xk):
        xr = 0
        for j in range(self.r):
            xr |= parity(xk & self.hmask[j] & ((1 << self.k) - 1)) << j
        return xr

    def encode(self, xk):
        return xk | (self.parity_bits(xk) << self.k)

    # --- синдром S = H * Y^T
    def syndrome(self, y):
        s = 0
        for j in range(self.r):
            s |= parity(y & self.hmask[j]) << j
        return s

    def syndrome_of_positions(self, pos):
        s = 0
        for p in pos:
            s ^= self.cols[p]
        return s

    # --- таблица «синдром -> лидер» (все образцы ошибок веса <= tmax)
    def build_table(self, tmax):
        t = {}
        for w in range(1, tmax + 1):
            for pos in combinations(range(self.n), w):
                s = self.syndrome_of_positions(pos)
                if s == 0:
                    continue
                if s not in t:
                    t[s] = [w, pos, 1]
                elif t[s][0] == w:
                    t[s][2] += 1          # несколько лидеров одного веса -> неоднозначность
        self.table, self.tmax = t, tmax
        return t

    def decode(self, y):
        """-> (y', статус, оценка кратности, позиции).
        статус: 'ok' | 'corrected' | 'detected' (ошибка найдена, но не исправлена)"""
        s = self.syndrome(y)
        if s == 0:
            return y, "ok", 0, ()
        ent = self.table.get(s)
        if ent is None or ent[2] > 1:
            return y, "detected", None, ()
        w, pos, _ = ent
        for p in pos:
            y ^= 1 << p
        return y, "corrected", w, pos

    def dmin(self, maxw=6):
        """Минимальное расстояние = наименьшее число линейно зависимых столбцов H (до maxw)."""
        c, n = self.cols, self.n
        if 0 in c: return 1
        s1 = set(c)
        if len(s1) < n: return 2
        pair = {}
        for a, b in combinations(range(n), 2):
            x = c[a] ^ c[b]
            if x in s1: return 3
            pair[x] = pair.get(x, 0) + 1
        if any(v > 1 for v in pair.values()): return 4
        trip = {}
        for a, b, d in combinations(range(n), 3):
            x = c[a] ^ c[b] ^ c[d]
            if x in pair: return 5
            trip[x] = trip.get(x, 0) + 1
        if any(v > 1 for v in trip.values()): return 6
        return None  # > maxw

    def H_rows(self):
        return [int_to_bits(self.hmask[j], self.n) for j in range(self.r)]

# ---------------------------------------------------------------- код Хемминга
def hamming_r(k, dmin):
    r = 2
    while True:
        cap = (2 ** r - r - 1) if dmin == 3 else (2 ** (r - 1) - r)
        if cap >= k:
            return r
        r += 1

def hamming_code(k, dmin=3):
    """Проверочная матрица H=[P'|I]: столбцы P' — наборы минимального веса >=2 (d=3) или нечётного >=3 (d=4)."""
    if dmin not in (3, 4):
        raise ValueError("dmin должно быть 3 или 4")
    r = hamming_r(k, dmin)
    cand = [v for v in range(1, 2 ** r)
            if bin(v).count("1") >= 2 and (dmin == 3 or bin(v).count("1") % 2 == 1)]
    cand.sort(key=lambda v: (bin(v).count("1"), v))
    labels = [f"s{j+1}" for j in range(r)]
    return LinearCode(cand[:k], r, labels, f"Хемминг(d={dmin})")

# ---------------------------------------------------------------- итеративный код
def iter_code(k1, k2, z=1, groups=2, diag="wrap"):
    """
    Матрица k1 (строк) x k2 (столбцов) x z (плоскостей). Бит (p,i,j) имеет номер p*k1*k2 + i*k2 + j.
    Группы паритетов: 2 -> горизонтальные Xh + вертикальные Xv (+ паритет паритетов Xhv);
                      3 -> + диагональные d1;  4 -> + диагональные d2;  5 -> + паритеты по оси Z.
    diag='wrap' — циклические диагонали (как в рис. 5.4), 'open' — k1+k2-1 диагоналей (как в рис. 5.3).
    """
    k = k1 * k2 * z
    idx = lambda p, i, j: p * k1 * k2 + i * k2 + j
    checks = []                                   # (метка, список информационных бит)
    for p in range(z):                            # Xh
        for i in range(k1):
            checks.append((f"h[{p},{i}]", [idx(p, i, j) for j in range(k2)]))
    for p in range(z):                            # Xv
        for j in range(k2):
            checks.append((f"v[{p},{j}]", [idx(p, i, j) for i in range(k1)]))
    checks.append(("hv", list(range(k))))         # Xhv
    M = max(k1, k2)
    if groups >= 3:
        for p in range(z):
            m = {}
            for i in range(k1):
                for j in range(k2):
                    d = (j - i) % M if diag == "wrap" else (j - i + k1 - 1)
                    m.setdefault(d, []).append(idx(p, i, j))
            for d in sorted(m): checks.append((f"d1[{p},{d}]", m[d]))
    if groups >= 4:
        for p in range(z):
            m = {}
            for i in range(k1):
                for j in range(k2):
                    d = (i + j) % M
                    m.setdefault(d, []).append(idx(p, i, j))
            for d in sorted(m): checks.append((f"d2[{p},{d}]", m[d]))
    if groups >= 5 and z > 1:
        for i in range(k1):
            for j in range(k2):
                checks.append((f"z[{i},{j}]", [idx(p, i, j) for p in range(z)]))
    r = len(checks)
    info_cols = []
    for b in range(k):
        c = 0
        for jr, (_, lst) in enumerate(checks):
            if b in lst: c |= 1 << jr
        info_cols.append(c)
    code = LinearCode(info_cols, r, [c[0] for c in checks], f"Итеративный {k1}x{k2}x{z}, групп={groups}")
    code.dims = (k1, k2, z); code.groups = groups
    return code

# 4 вариант, табл. 5.2: k=32; (k1,k2,z, допустимые числа групп паритетов)
VARIANT4 = [(4, 8, 1, (2, 3)), (2, 16, 1, (2, 3)), (8, 2, 2, (2, 3, 4, 5)), (4, 4, 2, (2, 3, 4, 5))]

# ---------------------------------------------------------------- канал
def random_error(n, i, rng):
    pos = rng.sample(range(n), i)
    e = 0
    for p in pos: e |= 1 << p
    return e, sorted(pos)

def run_pipeline(code, xk, i, rng):
    """Полный цикл: X_k -> X_n -> (ошибка кратности i) Y_n -> декодирование -> Y_n'"""
    xn = code.encode(xk)
    e, pos = random_error(code.n, i, rng) if i else (0, [])
    yn = xn ^ e
    y2, status, w, fixed = code.decode(yn)
    return dict(xn=xn, yn=yn, e=e, pos=pos, y2=y2, status=status, w=w, fixed=fixed,
                s=code.syndrome(yn))

# ---------------------------------------------------------------- статистика
def error_stats(code, i, sample=100000, exact_limit=200000, seed=1):
    """N1 — всего слов с ошибкой кратности i; N2 — кратность определена верно;
       N3 — ошибки полностью исправлены; Ndet — ошибка обнаружена (синдром != 0)."""
    n = code.n
    if comb(n, i) <= exact_limit:
        it = (frozenset(c) for c in combinations(range(n), i)); mode = "полный перебор"
    else:
        rng = random.Random(seed)
        it = (frozenset(rng.sample(range(n), i)) for _ in range(sample)); mode = "случайная выборка"
    N1 = N2 = N3 = Nd = Nmis = 0
    for pos in it:
        N1 += 1
        s = code.syndrome_of_positions(pos)
        if s == 0:
            continue
        Nd += 1
        ent = code.table.get(s)
        if ent is None or ent[2] > 1:
            continue
        w, fpos, _ = ent
        if w == i: N2 += 1
        if frozenset(fpos) == pos: N3 += 1
        else: Nmis += 1
    return dict(i=i, N1=N1, N2=N2, N3=N3, Ndet=Nd, Nmis=Nmis, mode=mode)

# ---------------------------------------------------------------- вывод
def show_matrix_info(xk_bits, code):
    k1, k2, z = code.dims
    for p in range(z):
        print(f"  плоскость {p}:")
        for i in range(k1):
            row = xk_bits[p * k1 * k2 + i * k2: p * k1 * k2 + (i + 1) * k2]
            print("   ", " ".join(row))

def cmd_hamming(a):
    rng = random.Random(a.seed)
    bits = a.bits if a.bits else text_to_bits(a.text)
    if len(bits) < 16:
        sys.exit("Длина двоичного сообщения должна быть не менее 16 бит")
    code = hamming_code(len(bits), a.dmin); code.build_table(1)
    k, r, n = code.k, code.r, code.n
    xk = bits_to_int(bits)
    print(f"Код Хемминга, d_min={a.dmin}:  k={k}, r={r}, n={n}, скорость k/n={k/n:.3f}")
    print("Проверочная матрица H = [P'|I] (строки):")
    for row in code.H_rows(): print("  ", row[:k], "|", row[k:])
    xn = code.encode(xk); xr = xn >> k
    print("X_k =", bits)
    print("X_r =", int_to_bits(xr, r))
    print("X_n =", int_to_bits(xn, n))
    res = run_pipeline(code, xk, a.errors, rng)
    yn = res["yn"]; yk = yn & ((1 << k) - 1); yr = yn >> k
    yr_new = code.parity_bits(yk)
    print(f"Ошибка кратности {a.errors}, позиции (с 1): {[p+1 for p in res['pos']]}")
    print("Y_n =", int_to_bits(yn, n))
    print("Y_r =", int_to_bits(yr, r), "  Y_r' =", int_to_bits(yr_new, r))
    print("синдром S = Y_r xor Y_r' =", int_to_bits(yr ^ yr_new, r), "(синдром через H*Y^T:",
          int_to_bits(res["s"], r) + ")")
    E = 0
    for p in res["fixed"]: E |= 1 << p
    print("вектор ошибки E_n =", int_to_bits(E, n))
    st = {"ok": "ошибок не обнаружено", "corrected": "одиночная ошибка исправлена",
          "detected": "обнаружена ошибка, которую исправить нельзя (кратность >= 2)"}[res["status"]]
    print("Результат анализа синдрома:", st)
    print("Y_n' =", int_to_bits(res["y2"], n))
    print("Y_n' == X_n :", res["y2"] == xn)

def cmd_iter(a):
    rng = random.Random(a.seed)
    k1, k2, z, allowed = VARIANT4[a.row - 1]
    if a.groups not in allowed:
        sys.exit(f"Для строки {a.row} допустимы группы паритетов: {allowed}")
    code = iter_code(k1, k2, z, a.groups); code.build_table(a.tmax)
    bits = a.bits or "".join(rng.choice("01") for _ in range(code.k))
    if len(bits) != code.k: sys.exit(f"Нужно ровно k={code.k} бит")
    xk = bits_to_int(bits)
    print(f"Вариант 4, строка {a.row}: матрица {k1}x{k2}" + (f"x{z}" if z > 1 else "") +
          f", групп паритетов {a.groups}")
    print(f"k={code.k}, r={code.r}, n={code.n}, скорость k/(k+r)={code.k/code.n:.3f}, d_min={code.dmin()}")
    show_matrix_info(bits, code)
    xn = code.encode(xk)
    print("X_r =", int_to_bits(xn >> code.k, code.r))
    res = run_pipeline(code, xk, a.errors, rng)
    print(f"Ошибка кратности {a.errors}, позиции (с 1): {[p+1 for p in res['pos']]}")
    bad = [code.labels[j] for j in range(code.r) if (res['s'] >> j) & 1]
    print("нарушены проверки:", bad if bad else "нет")
    print({"ok": "ошибок не обнаружено", "corrected": f"найдена ошибка кратности {res['w']}, исправлена",
           "detected": "ошибка обнаружена, исправить однозначно нельзя"}[res["status"]])
    if res["status"] == "corrected": print("исправлены позиции (с 1):", [p + 1 for p in res["fixed"]])
    print("Y_n' == X_n :", res["y2"] == xn)

def cmd_stats_hamming(a):
    out = {}
    for d in (3, 4):
        code = hamming_code(a.k, d); code.build_table(1)
        out[d] = [error_stats(code, i) for i in (1, 2)]
        print(f"d={d}, k={code.k}, r={code.r}, n={code.n}")
        for s in out[d]: print("  ", s)

def cmd_stats_iter(a):
    for row, (k1, k2, z, gs) in enumerate(VARIANT4, 1):
        for g in gs:
            code = iter_code(k1, k2, z, g); code.build_table(a.tmax)
            print(f"[{row}] {k1}x{k2}x{z} g={g}: r={code.r} n={code.n} dmin={code.dmin()}")
            for i in range(1, a.imax + 1):
                s = error_stats(code, i)
                print(f"    i={i}: N1={s['N1']} N2/N1={s['N2']/s['N1']:.4f} N3/N1={s['N3']/s['N1']:.4f}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("hamming"); h.add_argument("--text", default="Hello")
    h.add_argument("--bits"); h.add_argument("--dmin", type=int, default=3, choices=(3, 4))
    h.add_argument("--errors", type=int, default=1); h.add_argument("--seed", type=int)
    h.set_defaults(f=cmd_hamming)
    t = sub.add_parser("iter"); t.add_argument("--row", type=int, default=1, choices=(1, 2, 3, 4))
    t.add_argument("--groups", type=int, default=2, choices=(2, 3, 4, 5)); t.add_argument("--bits")
    t.add_argument("--errors", type=int, default=1); t.add_argument("--tmax", type=int, default=3)
    t.add_argument("--seed", type=int); t.set_defaults(f=cmd_iter)
    s1 = sub.add_parser("stats-hamming"); s1.add_argument("--k", type=int, default=40); s1.set_defaults(f=cmd_stats_hamming)
    s2 = sub.add_parser("stats-iter"); s2.add_argument("--tmax", type=int, default=3)
    s2.add_argument("--imax", type=int, default=5); s2.set_defaults(f=cmd_stats_iter)
    a = ap.parse_args(); a.f(a)
