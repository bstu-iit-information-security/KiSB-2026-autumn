"""
Лабораторная работа №3, вариант 8: БелТ, режимы ECB и OFB
"""

from belt_cipher import encrypt_block, decrypt_block

BLOCK_SIZE = 16


def pkcs7_pad(data: bytes, block_size: int = BLOCK_SIZE) -> bytes:
    """Дополнение сообщения по стандарту PKCS#7 до кратности block_size."""
    pad_len = block_size - (len(data) % block_size)
    return data + bytes([pad_len] * pad_len)


def pkcs7_unpad(data: bytes, block_size: int = BLOCK_SIZE) -> bytes:
    """Проверка и снятие дополнения PKCS#7."""
    if not data or len(data) % block_size != 0:
        raise ValueError("Некорректная длина дополненных данных.")
    pad_len = data[-1]
    if pad_len < 1 or pad_len > block_size:
        raise ValueError(f"Некорректное значение байта паддинга: {pad_len}.")
    if data[-pad_len:] != bytes([pad_len] * pad_len):
        raise ValueError("Нарушена целостность паддинга PKCS#7.")
    return data[:-pad_len]


def _xor_bytes(a: bytes, b: bytes) -> bytes:
    """Побитовое исключающее ИЛИ (XOR) двух байтовых последовательностей."""
    return bytes(x ^ y for x, y in zip(a, b))


# ---------- Режим ECB (Electronic Codebook) ----------

def encrypt_ecb(plaintext: bytes, key: bytes) -> bytes:
    """Зашифрование сообщения произвольной длины в режиме ECB с PKCS#7."""
    padded = pkcs7_pad(plaintext, BLOCK_SIZE)
    out = bytearray()
    for i in range(0, len(padded), BLOCK_SIZE):
        block = padded[i:i + BLOCK_SIZE]
        out.extend(encrypt_block(block, key))
    return bytes(out)


def decrypt_ecb(ciphertext: bytes, key: bytes, unpad: bool = True) -> bytes:
    """Расшифрование сообщения в режиме ECB."""
    if len(ciphertext) % BLOCK_SIZE != 0:
        raise ValueError("Длина шифротекста ECB должна быть кратна 16 байтам.")
    out = bytearray()
    for i in range(0, len(ciphertext), BLOCK_SIZE):
        block = ciphertext[i:i + BLOCK_SIZE]
        out.extend(decrypt_block(block, key))
    return pkcs7_unpad(bytes(out), BLOCK_SIZE) if unpad else bytes(out)


# ---------- Режим OFB (Output Feedback) ----------

def encrypt_ofb(plaintext: bytes, key: bytes, iv: bytes) -> bytes:
    """
    Зашифрование сообщения произвольной длины в режиме OFB.
    Потоковый режим: паддинг не требуется, используется только encrypt_block.
    """
    if len(iv) != BLOCK_SIZE:
        raise ValueError("Вектор инициализации IV должен иметь длину ровно 16 байт.")
    out = bytearray()
    gamma_state = iv
    for i in range(0, len(plaintext), BLOCK_SIZE):
        gamma_state = encrypt_block(gamma_state, key)
        chunk = plaintext[i:i + BLOCK_SIZE]
        out.extend(_xor_bytes(chunk, gamma_state[:len(chunk)]))
    return bytes(out)


def decrypt_ofb(ciphertext: bytes, key: bytes, iv: bytes) -> bytes:
    """Расшифрование сообщения в режиме OFB (совпадает с зашифрованием)."""
    return encrypt_ofb(ciphertext, key, iv)

