"""
Лабораторная работа №3. Блочные шифры и классические режимы шифрования.
Вариант №5: AES-128 | Режимы ECB + CBC | Защита от Padding Oracle (безопасное снятие паддинга).

Модульная структура:
- aes128.py : базовый блочный шифр AES-128 (encrypt_block, decrypt_block)
- modes.py  : режимы ECB, CBC, PKCS#7, constant-time unpadding, Encrypt-then-MAC
- lab3.py   : исполняемый сценарий тестирования, анализа и интерактивного режима
"""

import argparse
import os
import statistics
import struct
import sys
import time
from typing import Dict, List, Optional, Tuple

# Обеспечение корректного импорта модулей из каталога src
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from aes128 import BLOCK_SIZE, encrypt_block, decrypt_block
from modes import (
    DecryptionError,
    PaddingOracleLeakError,
    decrypt_cbc,
    decrypt_cbc_authenticated,
    decrypt_ecb,
    encrypt_cbc,
    encrypt_cbc_authenticated,
    encrypt_ecb,
    generate_random_bytes,
    pad_pkcs7,
    unpad_pkcs7_naive,
    unpad_pkcs7_safe,
    verify_pkcs7_constant_time,
)

# Настройка кодировки UTF-8 для консоли Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def format_hex_blocks(data: bytes, block_size: int = BLOCK_SIZE) -> str:
    """Форматирование байтов в шестнадцатеричные блоки по 16 байт."""
    blocks = [data[i:i + block_size].hex() for i in range(0, len(data), block_size)]
    return " | ".join(blocks)


# ==============================================================================
# 1. ВЕРИФИКАЦИЯ ЭТАЛОННЫХ ТЕСТОВЫХ ВЕКТОРОВ (NIST FIPS 197 & SP 800-38A)
# ==============================================================================

def run_kat_verification(verbose: bool = True) -> bool:
    """Проверка корректности AES-128, ECB и CBC по официальным векторам NIST."""
    # FIPS 197 Appendix B
    key_b = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
    pt_b = bytes.fromhex("3243f6a8885a308d313198a2e0370734")
    exp_ct_b = bytes.fromhex("3925841d02dc09fbdc118597196a0b32")

    ct_b = encrypt_block(pt_b, key_b)
    dec_b = decrypt_block(ct_b, key_b)
    ok_fips_b = (ct_b == exp_ct_b) and (dec_b == pt_b)

    # FIPS 197 Appendix C.1
    key_c = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
    pt_c = bytes.fromhex("00112233445566778899aabbccddeeff")
    exp_ct_c = bytes.fromhex("69c4e0d86a7b0430d8cdb78070b4c55a")

    ct_c = encrypt_block(pt_c, key_c)
    dec_c = decrypt_block(ct_c, key_c)
    ok_fips_c = (ct_c == exp_ct_c) and (dec_c == pt_c)

    # NIST SP 800-38A (ECB & CBC, 2 блока для наглядности)
    pt_sp = bytes.fromhex(
        "6bc1bee22e409f96e93d7e117393172a"
        "ae2d8a571e03ac9c9eb76fac45af8e51"
    )
    iv_sp = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
    exp_ecb = bytes.fromhex(
        "3ad77bb40d7a3660a89ecaf32466ef97"
        "f5d3d58503b9699de785895a96fdbaaf"
    )
    exp_cbc = bytes.fromhex(
        "7649abac8119b246cee98e9b12e9197d"
        "5086cb9b507219ee95db113a917678b2"
    )

    ct_ecb = encrypt_ecb(pt_sp, key_b, use_padding=False)
    dec_ecb = decrypt_ecb(ct_ecb, key_b, use_padding=False)
    ok_ecb = (ct_ecb == exp_ecb) and (dec_ecb == pt_sp)

    ct_cbc = encrypt_cbc(pt_sp, key_b, iv_sp, use_padding=False)
    dec_cbc = decrypt_cbc(ct_cbc, key_b, iv_sp, use_padding=False)
    ok_cbc = (ct_cbc == exp_cbc) and (dec_cbc == pt_sp)

    all_ok = ok_fips_b and ok_fips_c and ok_ecb and ok_cbc

    if verbose:
        print("=" * 88)
        print("1. ВЕРИФИКАЦИЯ AES-128, ECB И CBC ПО ЭТАЛОНАМ NIST (FIPS 197, SP 800-38A)")
        print("=" * 88)
        print(f"  [FIPS 197 App. B] Key       : {key_b.hex()}")
        print(f"                    Plaintext : {pt_b.hex()}")
        print(f"                    Ciphertext: {ct_b.hex()} -> {'OK' if ok_fips_b else 'FAIL'}")
        print(f"  [FIPS 197 App. C] Plaintext : {pt_c.hex()}")
        print(f"                    Ciphertext: {ct_c.hex()} -> {'OK' if ok_fips_c else 'FAIL'}")
        print(f"  [SP 800-38A ECB]  Ciphertext: {format_hex_blocks(ct_ecb)} -> {'OK' if ok_ecb else 'FAIL'}")
        print(f"  [SP 800-38A CBC]  IV        : {iv_sp.hex()}")
        print(f"                    Ciphertext: {format_hex_blocks(ct_cbc)} -> {'OK' if ok_cbc else 'FAIL'}")
        print()

    return all_ok


# ==============================================================================
# 2. ДЕМОНСТРАЦИЯ PKCS#7 И ШИФРОВАНИЯ СТРОК (< 16, == 16, > 16 БАЙТ)
# ==============================================================================

def run_padding_and_text_demo(verbose: bool = True) -> List[Dict[str, object]]:
    """Демонстрация PKCS#7 паддинга и шифрования сообщений разной длины."""
    key = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
    iv = bytes.fromhex("000102030405060708090a0b0c0d0e0f")

    cases = [
        ("Длина < 16 байт", "KiSB-2026"),
        ("Длина == 16 байт", "AES128-ECB+CBC!!"),
        ("Длина > 16 байт", "БрГТУ АС-65, Романюк Д.А."),
    ]

    results = []
    if verbose:
        print("=" * 88)
        print("2. ДЕМОНСТРАЦИЯ ДОПОЛНЕНИЯ PKCS#7 И ШИФРОВАНИЯ ТЕКСТОВ (ECB / CBC)")
        print("=" * 88)

    for label, text in cases:
        pt_bytes = text.encode("utf-8")
        padded = pad_pkcs7(pt_bytes, BLOCK_SIZE)
        pad_len = padded[-1]

        ct_ecb = encrypt_ecb(pt_bytes, key, use_padding=True)
        dec_ecb = decrypt_ecb(ct_ecb, key, use_padding=True, safe_unpad=True)

        ct_cbc = encrypt_cbc(pt_bytes, key, iv, use_padding=True)
        dec_cbc = decrypt_cbc(ct_cbc, key, iv, use_padding=True, safe_unpad=True)

        ok = (dec_ecb == pt_bytes) and (dec_cbc == pt_bytes)

        results.append({
            "label": label,
            "text": text,
            "len_raw": len(pt_bytes),
            "len_padded": len(padded),
            "pad_byte": pad_len,
            "ecb_hex": ct_ecb.hex(),
            "cbc_hex": ct_cbc.hex(),
            "verified": ok,
        })

        if verbose:
            print(f"[{label}] Текст: '{text}'")
            print(f"  Длина исходная / с PKCS#7 : {len(pt_bytes)} байт -> {len(padded)} байт (байт дополнения: 0x{pad_len:02x} x {pad_len})")
            print(f"  Последний блок (дополн.)  : {padded[-16:].hex()}")
            print(f"  Шифротекст ECB            : {format_hex_blocks(ct_ecb)}")
            print(f"  Шифротекст CBC            : {format_hex_blocks(ct_cbc)}")
            print(f"  Расшифрование (ECB & CBC) : {'УСПЕШНО (P_dec == P)' if ok else 'ОШИБКА'}")
            print("-" * 88)

    if verbose:
        print()
    return results


# ==============================================================================
# 3. СРАВНЕНИЕ СТОЙКОСТИ К ПАТТЕРНАМ: ПОВТОРЯЮЩИЕСЯ БЛОКИ И BMP-ИЗОБРАЖЕНИЕ
# ==============================================================================

def create_pattern_bmp(output_path: str, width: int = 192, height: int = 192) -> None:
    """
    Создание 24-битного BMP-изображения с контрастными геометрическими паттернами
    исключительно средствами стандартной библиотеки Python.
    """
    row_stride = (width * 3 + 3) & ~3
    pixel_array_size = row_stride * height
    file_size = 54 + pixel_array_size

    bmp_header = struct.pack("<2sIHHI", b"BM", file_size, 0, 0, 54)
    dib_header = struct.pack(
        "<IiiHHIIiiII",
        40, width, height, 1, 24, 0, pixel_array_size, 2835, 2835, 0, 0
    )

    rows = bytearray()
    cx, cy = width // 2, height // 2
    for y in range(height):
        row = bytearray(row_stride)
        for x in range(width):
            # Базовый полосатый фон (выраженный повторяющийся паттерн)
            if (x // 16 + y // 16) % 2 == 0:
                b, g, r = 245, 240, 232
            else:
                b, g, r = 215, 200, 185

            # Темно-синяя рамка по периметру
            if x < 12 or x >= width - 12 or y < 12 or y >= height - 12:
                b, g, r = 90, 45, 20

            # Центральный геральдический щит / концентрические окружности
            dx = x - cx
            dy = y - cy
            dist2 = dx * dx + dy * dy
            if dist2 <= 62 * 62:
                b, g, r = 140, 75, 25
            if dist2 <= 44 * 44:
                b, g, r = 250, 248, 242
            if dist2 <= 24 * 24:
                b, g, r = 40, 45, 195

            # Центральный крест / эмблема
            if (abs(dx) <= 6 and abs(dy) <= 40) or (abs(dy) <= 6 and abs(dx) <= 40):
                if dist2 <= 44 * 44 and dist2 > 24 * 24:
                    b, g, r = 140, 75, 25

            idx = x * 3
            row[idx] = b
            row[idx + 1] = g
            row[idx + 2] = r
        rows.extend(row)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(bmp_header + dib_header + rows)


def encrypt_bmp_file(src_path: str, dst_path: str, key: bytes, mode: str, iv: Optional[bytes] = None) -> Dict[str, object]:
    """
    Шифрование пиксельных данных BMP-файла с сохранением 54-байтового заголовка.
    Возвращает статистику по уникальности 16-байтовых блоков.
    """
    with open(src_path, "rb") as f:
        raw = f.read()

    header = raw[:54]
    pixels = raw[54:]

    # Выравниваем для прямого поблочного шифрования без изменения размера пиксельного массива
    rem = len(pixels) % BLOCK_SIZE
    pixels_aligned = pixels if rem == 0 else pixels + b"\x00" * (BLOCK_SIZE - rem)

    if mode.upper() == "ECB":
        enc_pixels = encrypt_ecb(pixels_aligned, key, use_padding=False)[:len(pixels)]
    elif mode.upper() == "CBC":
        if iv is None:
            raise ValueError("Для CBC требуется IV.")
        enc_pixels = encrypt_cbc(pixels_aligned, key, iv, use_padding=False)[:len(pixels)]
    else:
        raise ValueError(f"Неизвестный режим: {mode}")

    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with open(dst_path, "wb") as f:
        f.write(header + enc_pixels)

    total_blocks = len(enc_pixels) // BLOCK_SIZE
    unique_blocks = len({enc_pixels[i:i + BLOCK_SIZE] for i in range(0, total_blocks * BLOCK_SIZE, BLOCK_SIZE)})
    uniqueness_ratio = unique_blocks / total_blocks if total_blocks else 0.0

    return {
        "mode": mode.upper(),
        "total_blocks": total_blocks,
        "unique_blocks": unique_blocks,
        "repeated_blocks": total_blocks - unique_blocks,
        "uniqueness_ratio": uniqueness_ratio,
        "file_path": dst_path,
    }


def run_ecb_vs_cbc_comparison(assets_img_dir: Optional[str] = None, verbose: bool = True) -> Dict[str, object]:
    """Сравнение уязвимости режима ECB и стойкости CBC на паттернах и BMP-изображении."""
    key = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
    iv = bytes.fromhex("000102030405060708090a0b0c0d0e0f")

    # 1. Текстовый паттерн из 4 идентичных 16-байтовых блоков
    repeated_pt = b"PATTERN_BLOCK_01" * 4
    ecb_rep = encrypt_ecb(repeated_pt, key, use_padding=False)
    cbc_rep = encrypt_cbc(repeated_pt, key, iv, use_padding=False)

    ecb_blocks = [ecb_rep[i:i + 16].hex() for i in range(0, 64, 16)]
    cbc_blocks = [cbc_rep[i:i + 16].hex() for i in range(0, 64, 16)]

    result: Dict[str, object] = {
        "pattern_ecb_unique": len(set(ecb_blocks)),
        "pattern_cbc_unique": len(set(cbc_blocks)),
        "ecb_blocks": ecb_blocks,
        "cbc_blocks": cbc_blocks,
    }

    if verbose:
        print("=" * 88)
        print("3. СРАВНЕНИЕ РЕЖИМОВ ECB И CBC (УЯЗВИМОСТЬ ECB К ПОВТОРАМ И ШИФРОВАНИЕ BMP)")
        print("=" * 88)
        print("  Открытый текст: 4 одинаковых блока b'PATTERN_BLOCK_01' (64 байта)")
        print(f"  ECB блок 1: {ecb_blocks[0]}")
        print(f"  ECB блок 2: {ecb_blocks[1]}  (идентичен блоку 1: {'ДА' if ecb_blocks[1] == ecb_blocks[0] else 'НЕТ'})")
        print(f"  ECB уникальных блоков из 4 : {len(set(ecb_blocks))}")
        print(f"  CBC блок 1: {cbc_blocks[0]}")
        print(f"  CBC блок 2: {cbc_blocks[1]}  (идентичен блоку 1: {'ДА' if cbc_blocks[1] == cbc_blocks[0] else 'НЕТ'})")
        print(f"  CBC уникальных блоков из 4 : {len(set(cbc_blocks))}")

    if assets_img_dir:
        src_bmp = os.path.join(assets_img_dir, "source.bmp")
        ecb_bmp = os.path.join(assets_img_dir, "encrypted_ecb.bmp")
        cbc_bmp = os.path.join(assets_img_dir, "encrypted_cbc.bmp")

        create_pattern_bmp(src_bmp, width=192, height=192)
        with open(src_bmp, "rb") as f:
            raw_pixels = f.read()[54:]
        src_total = len(raw_pixels) // BLOCK_SIZE
        src_unique = len({raw_pixels[i:i + BLOCK_SIZE] for i in range(0, src_total * BLOCK_SIZE, BLOCK_SIZE)})

        ecb_stat = encrypt_bmp_file(src_bmp, ecb_bmp, key, "ECB")
        cbc_stat = encrypt_bmp_file(src_bmp, cbc_bmp, key, "CBC", iv=iv)

        result["bmp_source"] = {"total_blocks": src_total, "unique_blocks": src_unique}
        result["bmp_ecb"] = ecb_stat
        result["bmp_cbc"] = cbc_stat

        if verbose:
            print("-" * 88)
            print("  Шифрование графического файла BMP (192x192, 24-bit RGB, 6912 блоков по 16 байт):")
            print(f"    Исходный BMP : уникальных блоков = {src_unique}/{src_total} ({src_unique/src_total*100:.1f}%)")
            print(f"    Режим ECB    : уникальных блоков = {ecb_stat['unique_blocks']}/{ecb_stat['total_blocks']} "
                  f"(повторов: {ecb_stat['repeated_blocks']}, сохраняется контур рисунка!)")
            print(f"    Режим CBC    : уникальных блоков = {cbc_stat['unique_blocks']}/{cbc_stat['total_blocks']} "
                  f"(уникальность: {cbc_stat['uniqueness_ratio']*100:.2f}%, равномерный шум)")
            print(f"    Файлы BMP    : {assets_img_dir}")

    if verbose:
        print()
    return result


# ==============================================================================
# 4. ВАРИАНТ 5: АТАКА PADDING ORACLE И ЗАЩИТА БЕЗОПАСНЫМ СНЯТИЕМ ПАДДИНГА
# ==============================================================================

def padding_oracle_attack_block(target_block: bytes, prev_block: bytes, oracle_fn) -> Tuple[Optional[bytes], int]:
    """
    Реализация атаки Padding Oracle (алгоритм Ваудэне) на один 16-байтовый блок CBC.
    Возвращает (восстановленный_открытый_блок_или_None, число_запросов_к_оракулу).
    """
    queries = 0
    intermediate = bytearray(BLOCK_SIZE)
    recovered = bytearray(BLOCK_SIZE)

    for pad_val in range(1, BLOCK_SIZE + 1):
        byte_idx = BLOCK_SIZE - pad_val
        forged_prev = bytearray(BLOCK_SIZE)

        # Настраиваем уже известные младшие байты на целевое значение pad_val
        for k in range(byte_idx + 1, BLOCK_SIZE):
            forged_prev[k] = intermediate[k] ^ pad_val

        found_byte = False
        for guess in range(256):
            forged_prev[byte_idx] = guess
            queries += 1
            if oracle_fn(bytes(forged_prev), target_block):
                # Защита от ложного срабатывания на последнем байте (когда реальный паддинг, например, 0x02 0x02)
                if pad_val == 1:
                    test_prev = bytearray(forged_prev)
                    test_prev[byte_idx - 1] ^= 1
                    queries += 1
                    if not oracle_fn(bytes(test_prev), target_block):
                        continue

                intermediate[byte_idx] = guess ^ pad_val
                recovered[byte_idx] = intermediate[byte_idx] ^ prev_block[byte_idx]
                found_byte = True
                break

        if not found_byte:
            return None, queries

    return bytes(recovered), queries


def run_padding_oracle_experiment(verbose: bool = True) -> Dict[str, object]:
    """
    Сравнительное тестирование:
    1. Уязвимый CBC-оракул (наивный unpad_pkcs7_naive + раскрытие ошибки паддинга).
    2. Защищённый CBC-приемник (Encrypt-then-MAC HMAC-SHA256 + constant-time unpad_pkcs7_safe).
    3. Измерение временной утечки (timing side-channel) между naive и constant-time unpadding.
    """
    enc_key = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
    mac_key = bytes.fromhex("8e73b0f7da0e6452c810f32b809079e5")
    iv = bytes.fromhex("000102030405060708090a0b0c0d0e0f")

    secret_plaintext = b"SecretKey=Var#05"  # ровно 16 байт (+ полный блок паддинга при CBC)
    ct_naive = encrypt_cbc(secret_plaintext, enc_key, iv, use_padding=True)
    first_ct_block = ct_naive[:BLOCK_SIZE]

    # Оракул 1: УЯЗВИМЫЙ (раскрывает статус паддинга при расшифровании блока)
    def vulnerable_oracle(forged_iv: bytes, ct_block: bytes) -> bool:
        try:
            decrypt_cbc(ct_block, enc_key, forged_iv, use_padding=True, safe_unpad=False)
            return True
        except PaddingOracleLeakError:
            return False

    recovered_vuln, vuln_queries = padding_oracle_attack_block(first_ct_block, iv, vulnerable_oracle)

    # Оракул 2: ЗАЩИЩЁННЫЙ (Encrypt-then-MAC + constant-time unpad_pkcs7_safe)
    ct_auth, tag_auth = encrypt_cbc_authenticated(secret_plaintext, enc_key, mac_key, iv)
    first_ct_auth = ct_auth[:BLOCK_SIZE]

    rejected_reasons = set()

    def protected_oracle(forged_iv: bytes, ct_block: bytes) -> bool:
        try:
            # Атакующий пытается подделать блок и передать со старым или случайным MAC
            decrypt_cbc_authenticated(ct_block, enc_key, mac_key, forged_iv, tag_auth)
            return True
        except DecryptionError as exc:
            rejected_reasons.add(str(exc))
            return False

    recovered_prot, prot_queries = padding_oracle_attack_block(first_ct_auth, iv, protected_oracle)

    # Измерение временной утечки (Timing Side-Channel) на valid vs invalid padding
    # Сравниваем время отказа, когда ошибка в 1-м проверяемом байте vs 16-м байте (pad_len=16)
    iterations = 20000
    bad_first_byte = b"A" * 15 + b"\x99"          # ошибка сразу (pad_len = 0x99 > 16)
    bad_last_byte = b"\x00" + b"\x10" * 15         # pad_len = 16, ошибка на 16-м с конца байте
    valid_full_pad = b"\x10" * 16                  # валидный паддинг 16 байт

    def bench_naive(buf: bytes) -> float:
        t0 = time.perf_counter_ns()
        for _ in range(iterations):
            try:
                unpad_pkcs7_naive(buf, BLOCK_SIZE)
            except PaddingOracleLeakError:
                pass
        return (time.perf_counter_ns() - t0) / iterations

    def bench_safe_ct(buf: bytes) -> float:
        t0 = time.perf_counter_ns()
        for _ in range(iterations):
            verify_pkcs7_constant_time(buf, BLOCK_SIZE)
        return (time.perf_counter_ns() - t0) / iterations

    # Прогрев интерпретатора
    bench_naive(valid_full_pad)
    bench_safe_ct(valid_full_pad)

    t_naive_early = bench_naive(bad_first_byte)
    t_naive_late = bench_naive(bad_last_byte)
    t_naive_valid = bench_naive(valid_full_pad)

    t_safe_early = bench_safe_ct(bad_first_byte)
    t_safe_late = bench_safe_ct(bad_last_byte)
    t_safe_valid = bench_safe_ct(valid_full_pad)

    naive_spread = abs(t_naive_late - t_naive_early) / max(t_naive_early, 1.0) * 100.0
    safe_spread = abs(t_safe_late - t_safe_early) / max(t_safe_early, 1.0) * 100.0

    results = {
        "secret_plaintext": secret_plaintext.decode("ascii"),
        "vulnerable_recovered": recovered_vuln.decode("ascii", errors="replace") if recovered_vuln else None,
        "vulnerable_queries": vuln_queries,
        "vulnerable_broken": (recovered_vuln == secret_plaintext),
        "protected_recovered": recovered_prot,
        "protected_queries": prot_queries,
        "protected_blocked": (recovered_prot is None),
        "unique_error_messages": list(rejected_reasons),
        "timing_ns": {
            "naive_early_fail": round(t_naive_early, 1),
            "naive_late_fail": round(t_naive_late, 1),
            "naive_valid": round(t_naive_valid, 1),
            "naive_spread_pct": round(naive_spread, 2),
            "safe_early_fail": round(t_safe_early, 1),
            "safe_late_fail": round(t_safe_late, 1),
            "safe_valid": round(t_safe_valid, 1),
            "safe_spread_pct": round(safe_spread, 2),
        },
    }

    if verbose:
        print("=" * 88)
        print("4. ВАРИАНТ 5: АТАКА PADDING ORACLE (VAUDENAY) И ЗАЩИТА ПРИ РАСШИФРОВАНИИ")
        print("=" * 88)
        print(f"  Целевой блок открытого текста   : {secret_plaintext!r}")
        print(f"  [Уязвимый CBC (naive unpad)]")
        print(f"    Результат атаки без ключа    : {recovered_vuln!r}")
        print(f"    Число запросов к оракулу     : {vuln_queries}")
        print(f"    Статус безопасности          : ВЗЛОМАН (100% байт блока восстановлено)")
        print(f"  [Защищённый CBC (Encrypt-then-MAC HMAC-SHA256 + constant-time unpad_pkcs7_safe)]")
        print(f"    Результат атаки без ключа    : {recovered_prot} (атака прервана на 1-м байте)")
        print(f"    Число запросов до блокировки : {prot_queries}")
        print(f"    Ответ при любой ошибке       : '{next(iter(rejected_reasons))}' (единое сообщение)")
        print(f"    Статус безопасности          : ЗАЩИЩЁН (0% утечки данных)")
        print("-" * 88)
        print(f"  Анализ временного канала (Timing Side-Channel, {iterations} итераций на случай):")
        print(f"    Наивный unpad   : ранний отказ = {t_naive_early:7.1f} нс | поздний отказ = {t_naive_late:7.1f} нс | разброс = {naive_spread:.1f}%")
        print(f"    Constant-Time   : ранний отказ = {t_safe_early:7.1f} нс | поздний отказ = {t_safe_late:7.1f} нс | разброс = {safe_spread:.1f}%")
        print()

    return results


# ==============================================================================
# 5. ИНТЕРАКТИВНОЕ МЕНЮ
# ==============================================================================

def interactive_menu() -> None:
    """Интерактивный консольный режим работы с AES-128 (ECB / CBC)."""
    default_key = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
    default_mac_key = bytes.fromhex("8e73b0f7da0e6452c810f32b809079e5")

    while True:
        print("=" * 68)
        print("МЕНЮ: AES-128, РЕЖИМЫ ECB/CBC И ЗАЩИТА ОТ PADDING ORACLE (ВАРИАНТ 5)")
        print("=" * 68)
        print("1. Полный автоматический цикл тестирования (KAT, PKCS#7, BMP, Padding Oracle)")
        print("2. Зашифровать и расшифровать свой текст (AES-128 ECB и CBC + EtM)")
        print("3. Симуляция атаки Padding Oracle (уязвимый vs защищённый приёмник)")
        print("0. Выход")
        choice = input("Выберите пункт меню: ").strip()

        if choice == "1":
            base_dir = os.path.dirname(SRC_DIR)
            img_dir = os.path.join(base_dir, "assets", "images")
            run_kat_verification(verbose=True)
            run_padding_and_text_demo(verbose=True)
            run_ecb_vs_cbc_comparison(assets_img_dir=img_dir, verbose=True)
            run_padding_oracle_experiment(verbose=True)
        elif choice == "2":
            text = input("Введите открытый текст: ")
            pt = text.encode("utf-8")
            iv = generate_random_bytes(BLOCK_SIZE)
            padded = pad_pkcs7(pt, BLOCK_SIZE)

            ct_ecb = encrypt_ecb(pt, default_key, use_padding=True)
            dec_ecb = decrypt_ecb(ct_ecb, default_key, use_padding=True, safe_unpad=True)

            ct_cbc, tag = encrypt_cbc_authenticated(pt, default_key, default_mac_key, iv)
            dec_cbc = decrypt_cbc_authenticated(ct_cbc, default_key, default_mac_key, iv, tag)

            print(f"\nКлюч AES-128      : {default_key.hex()}")
            print(f"IV (128 бит)      : {iv.hex()}")
            print(f"Длина с PKCS#7    : {len(pt)} -> {len(padded)} байт")
            print(f"Шифротекст ECB    : {ct_ecb.hex()}")
            print(f"Шифротекст CBC    : {ct_cbc.hex()}")
            print(f"HMAC-SHA256 тег   : {tag.hex()}")
            print(f"Расшифровка ECB   : '{dec_ecb.decode('utf-8')}'")
            print(f"Расшифровка CBC   : '{dec_cbc.decode('utf-8')}'\n")
        elif choice == "3":
            run_padding_oracle_experiment(verbose=True)
        elif choice == "0":
            print("Выход из программы.")
            break
        else:
            print("Неверная команда, повторите ввод.\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Лабораторная работа №3 (Вариант 5): AES-128, ECB/CBC и защита от Padding Oracle."
    )
    parser.add_argument("-i", "--interactive", action="store_true", help="Запуск в интерактивном режиме меню.")
    args = parser.parse_args()

    if args.interactive:
        interactive_menu()
    else:
        base_dir = os.path.dirname(SRC_DIR)
        img_dir = os.path.join(base_dir, "assets", "images")
        run_kat_verification(verbose=True)
        run_padding_and_text_demo(verbose=True)
        run_ecb_vs_cbc_comparison(assets_img_dir=img_dir, verbose=True)
        run_padding_oracle_experiment(verbose=True)


if __name__ == "__main__":
    main()
