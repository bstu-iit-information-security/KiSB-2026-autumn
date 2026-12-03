"""
Модуль 2: Классические режимы шифрования (ECB, CBC) и безопасный PKCS#7 паддинг.

Использует атомарные блочные функции encrypt_block(pt_block, key) и
decrypt_block(ct_block, key) из модуля aes128.

Реализовано:
- Наложение дополнения PKCS#7 (pad_pkcs7).
- Наивное снятие дополнения (unpad_pkcs7_naive) — только для демонстрации
  уязвимости Padding Oracle (переменное время и утечка причины ошибки).
- Безопасное constant-time снятие дополнения (unpad_pkcs7_safe) без ветвлений
  и досрочного выхода.
- Режимы шифрования:
    - ECB: encrypt_ecb / decrypt_ecb
    - CBC: encrypt_cbc / decrypt_cbc
    - Защищённый CBC (Encrypt-then-MAC с HMAC-SHA256 + unpad_pkcs7_safe):
      encrypt_cbc_authenticated / decrypt_cbc_authenticated
"""

import hashlib
import hmac
import os
from typing import Tuple

from aes128 import BLOCK_SIZE, encrypt_block, decrypt_block


class DecryptionError(Exception):
    """Унифицированное исключение при ошибке расшифрования или проверки целостности."""


class PaddingOracleLeakError(Exception):
    """Исключение уязвимой (наивной) реализации, раскрывающее причину ошибки паддинга."""


def generate_random_bytes(length: int = BLOCK_SIZE) -> bytes:
    """Генерация криптографически стойкой случайной байтовой последовательности."""
    return os.urandom(length)


def _xor_blocks(a: bytes, b: bytes) -> bytes:
    """Побитовое сложение (XOR) двух блоков одинаковой длины."""
    return bytes(x ^ y for x, y in zip(a, b))


def pad_pkcs7(data: bytes, block_size: int = BLOCK_SIZE) -> bytes:
    """
    Дополнение сообщения по стандарту PKCS#7 до кратности block_size (16 байт).
    k = B - (L mod B), где 1 <= k <= B.
    """
    if not (1 <= block_size <= 255):
        raise ValueError("Размер блока должен быть в диапазоне [1, 255].")
    pad_len = block_size - (len(data) % block_size)
    return data + bytes([pad_len]) * pad_len


def unpad_pkcs7_naive(padded: bytes, block_size: int = BLOCK_SIZE) -> bytes:
    """
    УЯЗВИМАЯ (наивная) реализация снятия паддинга PKCS#7.
    Используется исключительно в исследовательских целях для демонстрации
    атаки Padding Oracle (досрочный выход + различение типа ошибки).
    """
    if len(padded) == 0 or len(padded) % block_size != 0:
        raise PaddingOracleLeakError("Invalid block length")

    pad_len = padded[-1]
    if pad_len < 1 or pad_len > block_size:
        raise PaddingOracleLeakError(f"Invalid padding length byte: {pad_len}")

    for i in range(1, pad_len + 1):
        if padded[-i] != pad_len:
            raise PaddingOracleLeakError(f"Invalid padding byte at offset -{i}")

    return padded[:-pad_len]


def verify_pkcs7_constant_time(padded: bytes, block_size: int = BLOCK_SIZE) -> Tuple[int, int]:
    """
    Проверка корректности дополнения PKCS#7 за постоянное время (constant-time).

    Проверяет ВСЕ `block_size` байт последнего блока без условных переходов
    и досрочного выхода (early exit), зависящих от секретных байтов.

    Возвращает кортеж (is_valid, pad_len), где is_valid равен 1 (валидно) или 0.
    """
    if len(padded) == 0 or len(padded) % block_size != 0:
        return 0, 0

    n = len(padded)
    pad_len = padded[-1]

    # Проверка 1 <= pad_len <= block_size без ветвлений:
    # Если pad_len == 0 -> (pad_len - 1) < 0; если pad_len > block_size -> (block_size - pad_len) < 0.
    # Для обоих случаев старшие биты (>> 8) ненулевые.
    bad = ((pad_len - 1) | (block_size - pad_len)) >> 8

    # Проходим строго по ВСЕМ block_size байтам с конца без ветвлений
    for i in range(block_size):
        # mask == 0xFF, если i < pad_len, иначе 0x00 (так как i - pad_len < 0)
        mask = ((i - pad_len) >> 8) & 0xFF
        bad |= (padded[n - 1 - i] ^ pad_len) & mask

    # Свёртка результата в 1 (валиден) или 0 (невалиден) без условного ветвления на содержимом
    is_valid = 1 if bad == 0 else 0
    return is_valid, pad_len


def unpad_pkcs7_safe(padded: bytes, block_size: int = BLOCK_SIZE) -> bytes:
    """
    Безопасное снятие дополнения PKCS#7 за постоянное время.
    При любой ошибке выбрасывает унифицированное исключение DecryptionError
    без раскрытия длины или индекса неверного байта паддинга.
    """
    is_valid, pad_len = verify_pkcs7_constant_time(padded, block_size)
    if is_valid == 0:
        raise DecryptionError("Ошибка проверки целостности при расшифровании.")
    return padded[:-pad_len]


# ==============================================================================
# РЕЖИМ ECB (Electronic Codebook)
# ==============================================================================

def encrypt_ecb(plaintext: bytes, key: bytes, use_padding: bool = True) -> bytes:
    """Шифрование в режиме ECB с использованием атомарной функции encrypt_block."""
    data = pad_pkcs7(plaintext, BLOCK_SIZE) if use_padding else plaintext
    if len(data) % BLOCK_SIZE != 0:
        raise ValueError("Без дополнения длина данных в режиме ECB должна быть кратна 16 байтам.")

    blocks = []
    for offset in range(0, len(data), BLOCK_SIZE):
        block = data[offset:offset + BLOCK_SIZE]
        blocks.append(encrypt_block(block, key))
    return b"".join(blocks)


def decrypt_ecb(ciphertext: bytes, key: bytes, use_padding: bool = True, safe_unpad: bool = True) -> bytes:
    """Расшифрование в режиме ECB с использованием атомарной функции decrypt_block."""
    if len(ciphertext) == 0 or len(ciphertext) % BLOCK_SIZE != 0:
        raise DecryptionError("Некорректная длина шифротекста.")

    blocks = []
    for offset in range(0, len(ciphertext), BLOCK_SIZE):
        block = ciphertext[offset:offset + BLOCK_SIZE]
        blocks.append(decrypt_block(block, key))
    raw = b"".join(blocks)

    if not use_padding:
        return raw
    return unpad_pkcs7_safe(raw, BLOCK_SIZE) if safe_unpad else unpad_pkcs7_naive(raw, BLOCK_SIZE)


# ==============================================================================
# РЕЖИМ CBC (Cipher Block Chaining)
# ==============================================================================

def encrypt_cbc(plaintext: bytes, key: bytes, iv: bytes, use_padding: bool = True) -> bytes:
    """Шифрование в режиме CBC: C_i = E_K(P_i XOR C_{i-1}), C_0 = IV."""
    if len(iv) != BLOCK_SIZE:
        raise ValueError(f"Размер вектора инициализации IV должен быть {BLOCK_SIZE} байт.")

    data = pad_pkcs7(plaintext, BLOCK_SIZE) if use_padding else plaintext
    if len(data) % BLOCK_SIZE != 0:
        raise ValueError("Без дополнения длина данных в режиме CBC должна быть кратна 16 байтам.")

    blocks = []
    prev_block = iv
    for offset in range(0, len(data), BLOCK_SIZE):
        pt_block = data[offset:offset + BLOCK_SIZE]
        xored = _xor_blocks(pt_block, prev_block)
        ct_block = encrypt_block(xored, key)
        blocks.append(ct_block)
        prev_block = ct_block
    return b"".join(blocks)


def decrypt_cbc(
    ciphertext: bytes,
    key: bytes,
    iv: bytes,
    use_padding: bool = True,
    safe_unpad: bool = True,
) -> bytes:
    """
    Расшифрование в режиме CBC: P_i = D_K(C_i) XOR C_{i-1}, C_0 = IV.
    При safe_unpad=True выполняется constant-time снятие паддинга.
    """
    if len(iv) != BLOCK_SIZE:
        raise DecryptionError("Некорректный вектор инициализации.")
    if len(ciphertext) == 0 or len(ciphertext) % BLOCK_SIZE != 0:
        raise DecryptionError("Некорректная длина шифротекста.")

    blocks = []
    prev_block = iv
    for offset in range(0, len(ciphertext), BLOCK_SIZE):
        ct_block = ciphertext[offset:offset + BLOCK_SIZE]
        dec_block = decrypt_block(ct_block, key)
        blocks.append(_xor_blocks(dec_block, prev_block))
        prev_block = ct_block
    raw = b"".join(blocks)

    if not use_padding:
        return raw
    return unpad_pkcs7_safe(raw, BLOCK_SIZE) if safe_unpad else unpad_pkcs7_naive(raw, BLOCK_SIZE)


# ==============================================================================
# ЗАЩИТА ОТ PADDING ORACLE: CBC + ENCRYPT-THEN-MAC (HMAC-SHA256)
# ==============================================================================

def _compute_hmac_tag(mac_key: bytes, iv: bytes, ciphertext: bytes) -> bytes:
    """Вычисление имитовставки HMAC-SHA256 по схеме Encrypt-then-MAC над (IV || C)."""
    return hmac.new(mac_key, iv + ciphertext, hashlib.sha256).digest()


def encrypt_cbc_authenticated(
    plaintext: bytes,
    enc_key: bytes,
    mac_key: bytes,
    iv: bytes,
) -> Tuple[bytes, bytes]:
    """
    Защищённое шифрование CBC по схеме Encrypt-then-MAC:
    1. Шифрование открытого текста в режиме CBC с PKCS#7.
    2. Вычисление HMAC-SHA256 над (IV || C).
    Возвращает кортеж (ciphertext, mac_tag).
    """
    ciphertext = encrypt_cbc(plaintext, enc_key, iv, use_padding=True)
    tag = _compute_hmac_tag(mac_key, iv, ciphertext)
    return ciphertext, tag


def decrypt_cbc_authenticated(
    ciphertext: bytes,
    enc_key: bytes,
    mac_key: bytes,
    iv: bytes,
    mac_tag: bytes,
) -> bytes:
    """
    Защищённое от атак Padding Oracle расшифрование CBC (Encrypt-then-MAC):
    1. Сначала проверяется подлинность (IV || C) за постоянное время (hmac.compare_digest).
       При любой модификации шифротекста расшифрование и проверка паддинга не выполняются,
       исключая утечку 1-битного ответа оракула.
    2. Затем выполняется расшифрование CBC и constant-time снятие паддинга PKCS#7.
    Любой сбой возвращает единое унифицированное исключение DecryptionError.
    """
    if len(iv) != BLOCK_SIZE or len(ciphertext) == 0 or len(ciphertext) % BLOCK_SIZE != 0:
        raise DecryptionError("Ошибка проверки целостности при расшифровании.")

    expected_tag = _compute_hmac_tag(mac_key, iv, ciphertext)
    if not hmac.compare_digest(expected_tag, mac_tag):
        raise DecryptionError("Ошибка проверки целостности при расшифровании.")

    return decrypt_cbc(ciphertext, enc_key, iv, use_padding=True, safe_unpad=True)
