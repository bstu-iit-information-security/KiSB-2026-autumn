import ast
import inspect
import sys
import time

import ct_secure
from ec_algebra import (BIGN256, generator, multiply, to_affine, on_curve,
                        on_curve_affine)
from ct_secure import secure_multiply, reset_ops, OPS, build_table
from ec_protocols import (generate_keypair, ecdh_shared_secret, sign, verify,
                          i2h, h2i)

C = BIGN256

D_ALICE = "5a0c2f7e91b3d4686f1e2a3b4c5d6e7f8091a2b3c4d5e6f708192a3b4c5d6e7f"
D_BOB = "0e1d2c3b4a5968778695a4b3c2d1e0ff112233445566778899aabbccddeeff01"
K_FIXED = "0b1c2d3e4f5061728394a5b6c7d8e9fa0112233445566778899aabbccddeeff0"

MESSAGES = [
    ("Лабораторная работа №4", "0cb21cfa29a0dce286e6ecf6545ae32d2d7cec5871097e97e106a6f8f9f0baf7"),
    ("Hello, ECC!", "388798ee15beb843e80c516e77753e46e000a6accecddf4304195a335d3ec31f"),
    ("Эллиптические кривые и ЭЦП", "b9824150ea7237d6cab0ec3c60fcb37990d09ee8c9ec41bb294d604b252c9d52"),
]


def title(s):
    print("\n" + "=" * 72 + f"\n{s}\n" + "=" * 72)


def flip_last_byte(h):
    return h[:-2] + format(int(h[-2:], 16) ^ 0xFF, "02x")


def block1():
    title("1. Параметры кривой bign-curve256v1 и проверка базовой точки")
    print("p  =", i2h(C.p))
    print("a  =", i2h(C.a))
    print("b  =", i2h(C.b))
    print("q  =", i2h(C.q))
    print("Gx =", i2h(C.Gx))
    print("Gy =", i2h(C.Gy))
    G = generator(C)
    print("G лежит на кривой (аффинная проверка):  ", on_curve_affine(C.Gx, C.Gy, C))
    print("G лежит на кривой (координаты Якоби):    ", on_curve(G, C))
    print("q*G = O (Double-and-Add):                ", multiply(C.q, G, C).Z == 0)
    print("q*G = O (fixed-window, constant-time):   ", secure_multiply(C.q, G, C).Z == 0)
    k = 0x123456789ABCDEF0123456789ABCDEF0123456789ABCDEF0123456789ABCDEF0
    a = to_affine(multiply(k, G, C), C)
    b = to_affine(secure_multiply(k, G, C), C)
    print("k*G совпадает для обоих алгоритмов:      ", a == b)
    print("k*G: x =", i2h(b[0]))
    print("     y =", i2h(b[1]))


def block2():
    title("2. Протокол ECDH")
    dA, QA = generate_keypair(C, D_ALICE)
    dB, QB = generate_keypair(C, D_BOB)
    print("Алиса: d_A =", dA)
    print("       Q_A.x =", QA[0])
    print("       Q_A.y =", QA[1])
    print("Боб:   d_B =", dB)
    print("       Q_B.x =", QB[0])
    print("       Q_B.y =", QB[1])
    KA = ecdh_shared_secret(dA, QB, C)
    KB = ecdh_shared_secret(dB, QA, C)
    print("\nОбщий секрет у Алисы (x-координата d_A*Q_B):", KA)
    print("Общий секрет у Боба  (x-координата d_B*Q_A):", KB)
    print("Секреты совпадают:", KA == KB)


def block3():
    title("3. ЭЦП: подпись - проверка, отбраковка искажённой подписи")
    d, Q = generate_keypair(C, D_ALICE)
    print("Открытый ключ Q: x =", Q[0])
    print("                 y =", Q[1])
    for n, (text, e) in enumerate(MESSAGES, 1):
        r, s = sign(d, e, C, K_FIXED if n == 1 else None)
        print(f"\nСообщение {n}: {text!r}")
        print("  e =", e)
        print("  r =", r)
        print("  s =", s)
        ok = verify(Q, e, (r, s), C)
        bad_s = verify(Q, e, (r, flip_last_byte(s)), C)
        bad_r = verify(Q, e, (flip_last_byte(r), s), C)
        bad_e = verify(Q, flip_last_byte(e), (r, s), C)
        print("  Проверка исходной подписи:            ", ok)
        print("  Искажён 1 байт s -> проверка:         ", bad_s)
        print("  Искажён 1 байт r -> проверка:         ", bad_r)
        print("  Искажён 1 байт хэша -> проверка:      ", bad_e)
    d2, Q2 = generate_keypair(C, D_BOB)
    r, s = sign(d, MESSAGES[0][1], C)
    print("\nПодпись Алисы, проверенная ключом Боба:", verify(Q2, MESSAGES[0][1], (r, s), C))


def _profile(k):
    G = generator(C)
    table = build_table(G, C)
    reset_ops()
    secure_multiply(k, G, C, table)
    return dict(OPS)


def _timeit(fn, n=30):
    xs = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        xs.append((time.perf_counter() - t) * 1000)
    xs.sort()
    return xs[len(xs) // 2]


def block4():
    title("4. Constant-time: профиль операций и время (фиксированное окно w = 4)")
    G = generator(C)
    table = build_table(G, C)
    rows = [("k = 1 (малый скаляр)", 1),
            ("k = 2^255      (1 единица)", 1 << 255),
            ("k = D_ALICE    (случайный)", h2i(D_ALICE)),
            ("k = 2^256-2^126-1 (255 единиц)", (1 << 256) - (1 << 126) - 1)]
    print("Число операций за одно умножение (secure_multiply):")
    print(f"{'скаляр':34s} {'удвоений':>9s} {'сложений':>9s} {'прочитано записей LUT':>22s}")
    for name, k in rows:
        p = _profile(k)
        print(f"{name:34s} {p['dbl']:9d} {p['add']:9d} {p['lookup_entries']:22d}")
    print("-> профиль ОДИНАКОВ для любого скаляра: 256 удвоений, 64 сложения,")
    print("   на каждый lookup читаются все 16 записей таблицы.")

    print("\nМедиана времени одного умножения, мс (30 повторов):")
    print(f"{'скаляр':34s} {'Double-and-Add':>15s} {'Fixed-window CT':>16s}")
    for name, k in rows:
        t_naive = _timeit(lambda: multiply(k, G, C))
        t_ct = _timeit(lambda: secure_multiply(k, G, C, table))
        print(f"{name:34s} {t_naive:15.3f} {t_ct:16.3f}")
    print("-> Double-and-Add: время сильно зависит от веса Хэмминга ключа (утечка по")
    print("   времени/SPA). Fixed-window: число и порядок операций от ключа не зависят.")
    print("   ОГРАНИЧЕНИЕ PYTHON: остаточный разброс времени вызван размером операндов")
    print("   длинной арифметики (нулевые цифры -> сложение с O = (1,1,0) с малыми числами),")
    print("   а не ветвлениями. Полностью устраняется арифметикой фиксированной ширины")
    print("   (C / ассемблер), поэтому здесь доказывается алгоритмическая структура защиты.")


def block5():
    title("5. Статический анализ: ветвления в защищённых функциях")
    names = ["ct_mask", "ct_nonzero", "ct_is_zero", "ct_eq", "ct_select_int",
             "ct_select_point", "ct_add", "ct_lookup"]
    print(f"{'функция':18s} {'if':>4s} {'?:':>4s} {'while':>6s}")
    for n in names:
        tree = ast.parse(inspect.getsource(getattr(ct_secure, n)))
        ifs = sum(isinstance(x, ast.If) for x in ast.walk(tree))
        tern = sum(isinstance(x, ast.IfExp) for x in ast.walk(tree))
        wh = sum(isinstance(x, ast.While) for x in ast.walk(tree))
        print(f"{n:18s} {ifs:4d} {tern:4d} {wh:6d}")
    tree = ast.parse(inspect.getsource(secure_multiply))
    loop = next(x for x in ast.walk(tree) if isinstance(x, ast.For))
    ifs = sum(isinstance(x, (ast.If, ast.IfExp, ast.While)) for x in ast.walk(loop))
    print(f"{'secure_multiply':18s} (ветвлений внутри цикла по окнам): {ifs}")
    print("\nФрагмент constant-time доступа к таблице (ct_lookup):\n")
    print(inspect.getsource(ct_secure.ct_lookup))


BLOCKS = {"1": block1, "2": block2, "3": block3, "4": block4, "5": block5}

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in BLOCKS:
        BLOCKS[sys.argv[1]]()
    else:
        for f in BLOCKS.values():
            f()
