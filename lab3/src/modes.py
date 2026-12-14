"""Модуль 2. Режимы шифрования ECB и OFB + паддинг PKCS#7.

Использует только атомарные encrypt_block / decrypt_block из belt.py.
"""
from belt import encrypt_block, decrypt_block, BLOCK_SIZE as B


def xor_bytes(x: bytes, y: bytes) -> bytes:
    return bytes(p ^ q for p, q in zip(x, y))


# ---------- PKCS#7 ----------
def pad(data: bytes) -> bytes:
    k = B - (len(data) % B)          # 1 <= k <= 16
    return data + bytes([k]) * k


def unpad(data: bytes) -> bytes:
    if not data or len(data) % B:
        raise ValueError("некорректная длина данных для снятия паддинга")
    k = data[-1]
    if not 1 <= k <= B:
        raise ValueError("некорректное значение паддинга")
    if data[-k:] != bytes([k]) * k:
        raise ValueError("некорректные байты паддинга")
    return data[:-k]


# ---------- ECB ----------
def ecb_encrypt(plaintext: bytes, key: bytes, use_padding: bool = True) -> bytes:
    data = pad(plaintext) if use_padding else plaintext
    if len(data) % B:
        raise ValueError("без паддинга длина должна быть кратна 16")
    return b"".join(encrypt_block(data[i:i + B], key) for i in range(0, len(data), B))


def ecb_decrypt(ciphertext: bytes, key: bytes, use_padding: bool = True) -> bytes:
    if len(ciphertext) % B:
        raise ValueError("длина шифртекста должна быть кратна 16")
    data = b"".join(decrypt_block(ciphertext[i:i + B], key) for i in range(0, len(ciphertext), B))
    return unpad(data) if use_padding else data


# ---------- OFB ----------
def ofb_keystream(key: bytes, iv: bytes, length: int) -> bytes:
    """Гамма OFB: I_0 = IV, I_i = E_K(I_{i-1}). Не зависит от открытого текста."""
    if len(iv) != B:
        raise ValueError("IV должен быть 16 байт")
    out, cur = bytearray(), iv
    while len(out) < length:
        cur = encrypt_block(cur, key)
        out += cur
    return bytes(out[:length])


def ofb_crypt(data: bytes, key: bytes, iv: bytes) -> bytes:
    """Зашифрование = расшифрование. Паддинг не нужен: последний блок усекается."""
    return xor_bytes(data, ofb_keystream(key, iv, len(data)))
