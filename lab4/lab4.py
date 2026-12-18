# Лабораторная работа №4. Вариант 7:
# ECDSA + Вейерштрасс (аффинные координаты) + WNAF с Constant-time LUT

from ec_math import (
    P_MOD, A_COEF, B_COEF, G_POINT, Q_ORDER,
    Point, scalar_mul_basic, is_on_curve
)
from constant_time import (
    build_wnaf_table, wnaf_digits_fixed,
    ct_lut_lookup, scalar_mul_wnaf_ct
)
from protocols import (
    hash_message, generate_keypair,
    ecdh_compute_secret, ecdsa_sign, ecdsa_verify
)


def hx(val: int) -> str:
    return f"{val:064x}"


def main():
    print("=== Параметры кривой secp256k1 (hex) ===")
    print(f"p = {P_MOD:064x}")
    print(f"a = {A_COEF:x}")
    print(f"b = {B_COEF:x}")
    print(f"Gx = {G_POINT.x:064x}")
    print(f"Gy = {G_POINT.y:064x}")
    print(f"q = {Q_ORDER:064x}")

    # Секретные ключи и эфемерный k (заданы в hex напрямую)
    d_A = int("1f2e3d4c5b6a798897a6b5c4d3e2f101112233445566778899aabbccddeeff01", 16)
    d_B = int("0a0b0c0d0e0f101112131415161718191a1b1c1d1e1f20212223242526272829", 16)
    k_val = int("1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef", 16)

    print("\n=== 1. ECDH ===")
    dA, QA = generate_keypair(d_A)
    dB, QB = generate_keypair(d_B)
    print(f"QA.x = {hx(QA.x)}")
    print(f"QA.y = {hx(QA.y)}")
    print(f"QB.x = {hx(QB.x)}")
    print(f"QB.y = {hx(QB.y)}")

    secret_A = ecdh_compute_secret(dA, QB)
    secret_B = ecdh_compute_secret(dB, QA)
    print(f"SharedSecret_A = {hx(secret_A)}")
    print(f"SharedSecret_B = {hx(secret_B)}")
    print(f"ECDH совпал: {secret_A == secret_B}")
    print(f"QA на кривой: {is_on_curve(QA)}")
    print(f"QB на кривой: {is_on_curve(QB)}")

    print("\n=== 2. ECDSA: подпись и проверка ===")
    msg = b"Laboratory work 4, variant 7: ECDSA + WNAF Constant-time LUT"
    print(f"Сообщение (hex): {msg.hex()}")
    e = hash_message(msg)
    print(f"e = SHA256(M) mod q = {hx(e)}")

    r, s = ecdsa_sign(e, dA, k_val)
    print(f"r = {hx(r)}")
    print(f"s = {hx(s)}")
    ok = ecdsa_verify(e, r, s, QA)
    print(f"Подпись верна: {ok}")

    print("\n=== 3. Проверка с искажением 1 байта в s ===")
    s_bytes = bytearray(s.to_bytes(32, "big"))
    s_bytes[-1] ^= 0x01
    s_bad = int.from_bytes(s_bytes, "big")
    print(f"s_bad = {hx(s_bad)}")
    ok_bad = ecdsa_verify(e, r, s_bad, QA)
    print(f"Искажённая подпись верна: {ok_bad}")

    print("\n=== 4. WNAF + Constant-time LUT (Вариант 7) ===")
    w = 4
    table = build_wnaf_table(G_POINT, w=w)
    print(f"Размер таблицы WNAF (w={w}): {len(table)} точек")
    for i, pt in enumerate(table):
        if pt.inf:
            print(f"  table[{i}] = INF")
        else:
            print(f"  table[{i}].x = {hx(pt.x)}")
            print(f"  table[{i}].y = {hx(pt.y)}")

    digits = wnaf_digits_fixed(dA, w=w, total_bits=256)
    nonzero = [(i, d) for i, d in enumerate(digits) if d != 0]
    print(f"Длина WNAF (фиксированная): {len(digits)} разрядов")
    print(f"Ненулевых разрядов: {len(nonzero)}")
    print("Первые 10 ненулевых разрядов (позиция, значение):")
    for item in nonzero[:10]:
        print(f"  {item[0]}: {item[1]}")

    Q_wnaf = scalar_mul_wnaf_ct(dA, G_POINT, w=w)
    Q_basic = scalar_mul_basic(dA, G_POINT)
    print(f"WNAF Q.x = {hx(Q_wnaf.x)}")
    print(f"Base Q.x = {hx(Q_basic.x)}")
    print(f"WNAF == Double-and-Add: {Q_wnaf == Q_basic}")

    # Демонстрация constant-time выбора из таблицы (без прямой индексации по секрету)
    idx = 5
    sign = 0
    pt_ct = ct_lut_lookup(table, idx, sign)
    print(f"ct_lut_lookup(idx={idx}, sign={sign}).x = {hx(pt_ct.x)}")
    print(f"Совпало с table[{idx}]: {pt_ct == table[idx]}")


if __name__ == "__main__":
    main()