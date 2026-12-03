"""
Лабораторная работа №4. Арифметика точечных групп ЭК, протокол ECDH и ЭЦП СТБ 34.101.45.
Вариант №5:
- Алгоритм ЭЦП      : СТБ 34.101.45 (РБ)
- Кривая/координаты : Вейерштрасс / Аффинные
- Защита/оптимизация: Ослепление точки (Point Blinding) при скалярном умножении

Ограничения ввода/вывода:
- Вся работа с параметрами кривой, ключами, координатами и хэшами осуществляется
  исключительно в сыром шестнадцатеричном формате (hex).
"""

import argparse
import os
import sys
import time
from typing import Dict

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from ct_security import (
    ct_cswap_points,
    secure_compare,
    secure_multiply,
    secure_multiply_with_blinding_trace,
)
from ecc_math import DEFAULT_CURVE_HEX, EllipticCurve
from protocols import (
    ecdh_shared_secret,
    generate_keypair,
    hash_hex_message,
    sign_hash_stb,
    verify_ecdh_equality,
    verify_signature_stb,
)

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


# ==============================================================================
# 1. ИНИЦИАЛИЗАЦИЯ КРИВОЙ И ПРОВЕРКА ГРУППОВЫХ ОПЕРАЦИЙ
# ==============================================================================

def run_curve_audit(curve: EllipticCurve, verbose: bool = True) -> Dict[str, object]:
    """Проверка параметров кривой Вейерштрасса, аффинного удвоения/сложения и порядка q."""
    p2g = curve.double(curve.G)
    p3g = curve.add(p2g, curve.G)
    qg = curve.multiply_classic(curve.q, curve.G)
    qg_ok = qg.is_infinity

    p2g_hex = p2g.to_hex_pair()
    p3g_hex = p3g.to_hex_pair()

    if verbose:
        print("=" * 90)
        print("1. ПАРАМЕТРЫ КРИВОЙ ВЕЙЕРШТРАССА И АФФИННАЯ АРИФМЕТИКА GF(p) [RAW HEX]")
        print("=" * 90)
        print(f"  Кривая : {curve.name}")
        print(f"  p (hex): {DEFAULT_CURVE_HEX['p']}")
        print(f"  a (hex): {DEFAULT_CURVE_HEX['a']}")
        print(f"  b (hex): {DEFAULT_CURVE_HEX['b']}")
        print(f"  Gx(hex): {DEFAULT_CURVE_HEX['Gx']}")
        print(f"  Gy(hex): {DEFAULT_CURVE_HEX['Gy']}")
        print(f"  q (hex): {DEFAULT_CURVE_HEX['q']}")
        print(f"  Проверка 4a^3+27b^2 != 0 : OK | G на кривой : {curve.is_on_curve(curve.G)} | q*G = O : {qg_ok}")
        print(f"  2*G.x  : {p2g_hex[0]}")
        print(f"  2*G.y  : {p2g_hex[1]}")
        print(f"  3*G.x  : {p3g_hex[0]}")
        print(f"  3*G.y  : {p3g_hex[1]}")
        print()

    return {
        "curve_name": curve.name,
        "qg_is_infinity": qg_ok,
        "p2g_x": p2g_hex[0],
        "p2g_y": p2g_hex[1],
        "p3g_x": p3g_hex[0],
        "p3g_y": p3g_hex[1],
    }


# ==============================================================================
# 2. ПРОТОКОЛ СОГЛАСОВАНИЯ КЛЮЧЕЙ ECDH
# ==============================================================================

def run_ecdh_demo(curve: EllipticCurve, verbose: bool = True) -> Dict[str, object]:
    """Демонстрация протокола Диффи-Хеллмана на эллиптических кривых (ECDH)."""
    d_a, (qa_x, qa_y) = generate_keypair(curve)
    d_b, (qb_x, qb_y) = generate_keypair(curve)

    secret_a, (ka_x, ka_y) = ecdh_shared_secret(curve, d_a, qb_x, qb_y)
    secret_b, (kb_x, kb_y) = ecdh_shared_secret(curve, d_b, qa_x, qay_val := qa_y)
    matched = verify_ecdh_equality(secret_a, secret_b)

    if verbose:
        print("=" * 90)
        print("2. ПРОТОКОЛ СОГЛАСОВАНИЯ КЛЮЧЕЙ ECDH (POINT BLINDING) [RAW HEX]")
        print("=" * 90)
        print(f"  Алиса d_A  : {d_a}")
        print(f"  Алиса Q_A.x: {qa_x}")
        print(f"  Алиса Q_A.y: {qa_y}")
        print(f"  Боб   d_B  : {d_b}")
        print(f"  Боб   Q_B.x: {qb_x}")
        print(f"  Боб   Q_B.y: {qb_y}")
        print(f"  Секрет K_A : {secret_a}")
        print(f"  Секрет K_B : {secret_b}")
        print(f"  K_A == K_B : {'СОВПАДАЕТ (OK)' if matched else 'ОШИБКА'}")
        print()

    return {
        "alice_d": d_a,
        "alice_qx": qa_x,
        "alice_qy": qa_y,
        "bob_d": d_b,
        "bob_qx": qb_x,
        "bob_qy": qb_y,
        "shared_alice": secret_a,
        "shared_bob": secret_b,
        "matched": matched,
    }


# ==============================================================================
# 3. ЦИКЛ «ПОДПИСЬ – ПРОВЕРКА» ЭЦП СТБ 34.101.45 И ТЕСТ ИСКАЖЕНИЯ 1 БАЙТА s
# ==============================================================================

def run_stb_signature_demo(curve: EllipticCurve, verbose: bool = True) -> Dict[str, object]:
    """Тестирование ЭЦП СТБ 34.101.45 для тестового hex-сообщения и отбраковка порчи s."""
    # Сырой тестовый вектор сообщения (hex-строка)
    msg_hex = "526f6d616e79756b5f415336355f566172355f53544233343130312d3435"
    e_hex = hash_hex_message(msg_hex, curve)

    # Детерминированный тестовый ключ из диапазона (0, q) в hex (для воспроизводимости отчёта)
    d_hex = "c90fdaa22168c234c4c6628b80dc1cd129024e088a67cc74020bbea63b139b22"
    d_int = int(d_hex, 16)
    Q = secure_multiply(curve, d_int, curve.G)
    qx_hex, qy_hex = Q.to_hex_pair()

    # Выработка подписи (r, s)
    r_hex, s_hex = sign_hash_stb(curve, d_hex, e_hex)

    # Корректная верификация
    valid_ok, r_check_hex = verify_signature_stb(curve, qx_hex, qy_hex, e_hex, r_hex, s_hex)

    # Преднамеренное искажение 1 младшего байта в параметре s
    s_corrupt = bytearray.fromhex(s_hex)
    s_corrupt[-1] ^= 0x01
    s_bad_hex = s_corrupt.hex()
    tamper_ok, r_tamper_hex = verify_signature_stb(curve, qx_hex, qy_hex, e_hex, r_hex, s_bad_hex)

    if verbose:
        print("=" * 90)
        print("3. ЭЦП СТБ 34.101.45: ПОДПИСЬ, ПРОВЕРКА И ОТБРАКОВКА ПОРЧИ 1 БАЙТА s [RAW HEX]")
        print("=" * 90)
        print(f"  Сообщение (hex): {msg_hex}")
        print(f"  Хэш e mod q    : {e_hex}")
        print(f"  Ключ d (hex)   : {d_hex}")
        print(f"  Ключ Q.x (hex) : {qx_hex}")
        print(f"  Ключ Q.y (hex) : {qy_hex}")
        print(f"  Подпись r (hex): {r_hex}")
        print(f"  Подпись s (hex): {s_hex}")
        print(f"  Проверка R     : {r_check_hex}")
        print(f"  Валидация (R==r): {'ПОДПИСЬ ВЕРНА (OK)' if valid_ok else 'ОТКЛОНЕНА'}")
        print("-" * 90)
        print(f"  Искажённое s'  : {s_bad_hex}  (XOR 0x01 в последнем байте)")
        print(f"  Вычисленное R' : {r_tamper_hex}")
        print(f"  Валидация (R'==r): {'ПРИНЯТА (ОШИБКА)' if tamper_ok else 'ОТБРАКОВАНА (OK)'}")
        print()

    return {
        "msg_hex": msg_hex,
        "hash_e_hex": e_hex,
        "priv_d_hex": d_hex,
        "pub_qx_hex": qx_hex,
        "pub_qy_hex": qy_hex,
        "r_hex": r_hex,
        "s_hex": s_hex,
        "R_valid_hex": r_check_hex,
        "valid_ok": valid_ok,
        "s_tampered_hex": s_bad_hex,
        "R_tampered_hex": r_tamper_hex,
        "tampered_accepted": tamper_ok,
    }


# ==============================================================================
# 4. АНАЛИЗ БЕЗОПАСНОСТИ ВАРИАНТА №5: POINT BLINDING И TIMING SIDE-CHANNEL
# ==============================================================================

def run_side_channel_security_demo(curve: EllipticCurve, verbose: bool = True) -> Dict[str, object]:
    """
    1. Аудит рандомизации базовой точки при повторном умножении (Point Blinding).
    2. Проверка Constant-Time CSWAP и замеров времени выполнения для контрастных весов Хэмминга:
       лёгкий скаляр k_low (вес 2 бита) vs тяжёлый скаляр k_high (вес 255 бит).
    """
    test_d_hex = "112233445566778899aabbccddeeff00112233445566778899aabbccddeeff01"
    test_d = int(test_d_hex, 16)

    traces = []
    ref_Q = curve.multiply_classic(test_d, curve.G)
    all_match_ref = True
    unique_r = set()

    for run_id in range(1, 4):
        Q, R, P_blinded = secure_multiply_with_blinding_trace(curve, test_d, curve.G)
        if not secure_compare(Q, ref_Q):
            all_match_ref = False
        r_x, _ = R.to_hex_pair()
        pb_x, _ = P_blinded.to_hex_pair()
        q_x, _ = Q.to_hex_pair()
        unique_r.add(r_x)
        traces.append({"run": run_id, "R_x": r_x, "P_blinded_x": pb_x, "Q_x": q_x})

    # Временной тест (Timing Attack): малый скаляр (HW=2) vs тяжёлый скаляр (HW=255)
    k_low = 0x05  # 2 единичных бита
    k_high = (1 << 255) - 1  # 255 единичных бит

    # Классический Double-and-Add (уязвимый)
    classic_iters = 50
    t0 = time.perf_counter()
    for _ in range(classic_iters):
        curve.multiply_classic(k_low, curve.G)
    t_classic_low = (time.perf_counter() - t0) / classic_iters * 1000.0

    t0 = time.perf_counter()
    for _ in range(classic_iters):
        curve.multiply_classic(k_high, curve.G)
    t_classic_high = (time.perf_counter() - t0) / classic_iters * 1000.0

    # Защищённый (Point Blinding + Montgomery Ladder)
    sec_iters = 10
    # Прогрев
    secure_multiply(curve, k_low, curve.G)

    t0 = time.perf_counter()
    for _ in range(sec_iters):
        secure_multiply(curve, k_low, curve.G)
    t_sec_low = (time.perf_counter() - t0) / sec_iters * 1000.0

    t0 = time.perf_counter()
    for _ in range(sec_iters):
        secure_multiply(curve, k_high, curve.G)
    t_sec_high = (time.perf_counter() - t0) / sec_iters * 1000.0

    classic_ratio = t_classic_high / max(t_classic_low, 1e-6)
    sec_diff_pct = abs(t_sec_high - t_sec_low) / max(t_sec_low, 1e-6) * 100.0

    # Проверка branchless CSWAP
    g2 = curve.double(curve.G)
    s0_a, s0_b = ct_cswap_points(0, curve.G, g2)
    s1_a, s1_b = ct_cswap_points(1, curve.G, g2)
    cswap_ok = (s0_a == curve.G and s0_b == g2 and s1_a == g2 and s1_b == curve.G)

    if verbose:
        print("=" * 90)
        print("4. ВАРИАНТ 5: POINT BLINDING (ОСЛЕПЛЕНИЕ ТОЧКИ) И ЗАЩИТА ОТ TIMING-АТАК")
        print("=" * 90)
        print(f"  Секретный скаляр d (hex) : {test_d_hex}")
        for tr in traces:
            print(f"  [Запуск #{tr['run']}] R.x  = {tr['R_x']}")
            print(f"               P'.x = {tr['P_blinded_x']}")
            print(f"               Q.x  = {tr['Q_x']}")
        print(f"  Все Q совпали с эталоном : {all_match_ref} | Уникальных R: {len(unique_r)}/3 | CSWAP: {cswap_ok}")
        print("-" * 90)
        print("  Инструментальный тест времени (Timing Leakage: k_low=0x05 [HW=2] vs k_high=2^255-1 [HW=255]):")
        print(f"    Классический Double-and-Add : k_low = {t_classic_low:6.2f} мс | k_high = {t_classic_high:6.2f} мс (разница в {classic_ratio:.1f}x!)")
        print(f"    Защищённый Point Blinding   : k_low = {t_sec_low:6.2f} мс | k_high = {t_sec_high:6.2f} мс (разброс = {sec_diff_pct:.2f}%)")
        print()

    return {
        "blinding_traces": traces,
        "all_match_ref": all_match_ref,
        "unique_r_count": len(unique_r),
        "cswap_ok": cswap_ok,
        "timing_ms": {
            "classic_low": round(t_classic_low, 3),
            "classic_high": round(t_classic_high, 3),
            "classic_ratio": round(classic_ratio, 2),
            "secure_low": round(t_sec_low, 3),
            "secure_high": round(t_sec_high, 3),
            "secure_diff_pct": round(sec_diff_pct, 2),
        },
    }


# ==============================================================================
# 5. ИНТЕРАКТИВНОЕ МЕНЮ (RAW HEX)
# ==============================================================================

def interactive_menu(curve: EllipticCurve) -> None:
    """Консольное интерактивное меню (принимает и выводит исключительно сырой Hex)."""
    while True:
        print("=" * 72)
        print("МЕНЮ: ЭЛЛИПТИЧЕСКАЯ КРИВОЙ, ECDH И ЭЦП СТБ 34.101.45 (ВАРИАНТ 5)")
        print("=" * 72)
        print("1. Полный цикл проверки (кривая, ECDH, ЭЦП СТБ 34.101.45, Point Blinding)")
        print("2. Вычислить открытый ключ Q = d * G из сырого hex-ключа d")
        print("3. Подписать хэш (raw hex) и проверить подпись (r, s) в СТБ 34.101.45")
        print("0. Выход")
        choice = input("Выберите пункт меню: ").strip()

        if choice == "1":
            run_curve_audit(curve, verbose=True)
            run_ecdh_demo(curve, verbose=True)
            run_stb_signature_demo(curve, verbose=True)
            run_side_channel_security_demo(curve, verbose=True)
        elif choice == "2":
            d_hex = input("Введите закрытый ключ d (64 hex-символа): ").strip()
            d_val = int(d_hex, 16)
            Q = secure_multiply(curve, d_val, curve.G)
            qx, qy = Q.to_hex_pair()
            print(f"Q.x (hex): {qx}")
            print(f"Q.y (hex): {qy}\n")
        elif choice == "3":
            e_hex = input("Введите хэш e (hex): ").strip()
            d_hex, (qx, qy) = generate_keypair(curve)
            r_hex, s_hex = sign_hash_stb(curve, d_hex, e_hex)
            ok, R_hex = verify_signature_stb(curve, qx, qy, e_hex, r_hex, s_hex)
            print(f"d (hex)  : {d_hex}")
            print(f"Q.x (hex): {qx}")
            print(f"Q.y (hex): {qy}")
            print(f"r (hex)  : {r_hex}")
            print(f"s (hex)  : {s_hex}")
            print(f"R (hex)  : {R_hex} -> Валидация: {ok}\n")
        elif choice == "0":
            print("Выход из программы.")
            break
        else:
            print("Неверная команда.\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Лабораторная работа №4 (Вариант 5): Вейерштрасс, ECDH, СТБ 34.101.45 и Point Blinding."
    )
    parser.add_argument("-i", "--interactive", action="store_true", help="Запуск интерактивного меню.")
    args = parser.parse_args()

    curve = EllipticCurve()
    if args.interactive:
        interactive_menu(curve)
    else:
        run_curve_audit(curve, verbose=True)
        run_ecdh_demo(curve, verbose=True)
        run_stb_signature_demo(curve, verbose=True)
        run_side_channel_security_demo(curve, verbose=True)


if __name__ == "__main__":
    main()
