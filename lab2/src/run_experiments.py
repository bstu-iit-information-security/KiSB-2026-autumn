# -*- coding: utf-8 -*-
import json, random, time, subprocess, sys
from lab2_app import *

R = {}
# ---- самопроверка: полный цикл == декодирование по вектору ошибки
rng = random.Random(7); ok = 0; tot = 0
for code in (hamming_code(16, 3), hamming_code(16, 4), iter_code(4, 4, 2, 5), iter_code(4, 8, 1, 3)):
    code.build_table(3 if code.n > 30 else 1)
    for _ in range(2000):
        i = rng.randint(0, 3); xk = rng.getrandbits(code.k)
        res = run_pipeline(code, xk, i, rng)
        s = code.syndrome_of_positions(res["pos"]); ent = code.table.get(s)
        pred = (res["status"] == "corrected") == (s != 0 and ent is not None and ent[2] == 1)
        tot += 1; ok += pred and (res["status"] != "ok" or s == 0)
R["selftest"] = [ok, tot]

# ---- часть 1: матрицы Хемминга для вопроса 3
R["H"] = {}
for d in (3, 4):
    for k in (4, 6, 8, 9, 10, 15, 16):
        c = hamming_code(k, d)
        R["H"][f"{d}_{k}"] = dict(k=k, r=c.r, n=c.n, rows=c.H_rows(), dmin=c.dmin())
# ---- часть 1: статистика (k=16 и k=40)
R["hstats"] = {}
for k in (16, 40):
    for d in (3, 4):
        c = hamming_code(k, d); c.build_table(1)
        R["hstats"][f"{k}_{d}"] = dict(k=k, r=c.r, n=c.n, st=[error_stats(c, i) for i in (1, 2)])
# ---- часть 1: демонстрационные прогоны
R["hdemo"] = {}
for d in (3, 4):
    for e, seed in ((0, 1), (1, 11), (2, 4)):
        out = subprocess.run([sys.executable, "lab2_app.py", "hamming", "--text", "Hi", "--dmin", str(d),
                              "--errors", str(e), "--seed", str(seed)], capture_output=True, text=True).stdout
        R["hdemo"][f"{d}_{e}"] = out
# ---- часть 2: итеративные коды, вариант 4
R["iter"] = []
for row, (k1, k2, z, gs) in enumerate(VARIANT4, 1):
    for g in gs:
        t0 = time.time()
        c = iter_code(k1, k2, z, g); c.build_table(3)
        dm = c.dmin()
        st = [error_stats(c, i) for i in range(1, 6)]
        R["iter"].append(dict(row=row, k1=k1, k2=k2, z=z, g=g, k=c.k, r=c.r, n=c.n, rate=c.k / c.n,
                              dmin=dm, st=st, sec=time.time() - t0))
        print(row, g, c.r, c.n, dm, round(time.time() - t0, 1), [round(s["N3"] / s["N1"], 3) for s in st], flush=True)
# ---- часть 2: вопросы 3-5 (матрицы 3x3, 9 бит)
Q = {}
for name, kw in (("5.1", dict(groups=2)), ("5.3", dict(groups=3, diag="open")), ("5.4", dict(groups=4))):
    c = iter_code(3, 3, 1, **kw)
    Q[name] = dict(r=c.r, n=c.n, rows=c.H_rows(), labels=c.labels, dmin=c.dmin())
R["Q"] = Q
# ---- замечания о форме информационного слова при k=36
R["shape"] = {"square6x6": 6 + 6 + 1, "rect4x9": 4 + 9 + 1, "triangle": 8 + 1}
json.dump(R, open("results.json", "w"), ensure_ascii=False, indent=1)
print("selftest", R["selftest"])
