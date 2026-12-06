"""Модуль 2: padding PKCS#7 и режимы ECB, CBC поверх aes.encrypt_block/decrypt_block."""
from aes import encrypt_block, decrypt_block

B = 16  # размер блока, байт


# ---------- PKCS#7 ----------
def pad(data):
    k = B - len(data) % B  # 1..16, при кратной длине добавляется целый блок
    return data + bytes([k]) * k


def unpad(data):
    if not data or len(data) % B:
        raise ValueError("неверная длина данных")
    k = data[-1]
    if not 1 <= k <= B or data[-k:] != bytes([k]) * k:
        raise ValueError("неверный padding")
    return data[:-k]


# ---------- ECB ----------
def ecb_encrypt(data, key):
    data = pad(data)
    return b"".join(encrypt_block(data[i:i + B], key) for i in range(0, len(data), B))


def ecb_decrypt(data, key):
    if len(data) % B:
        raise ValueError("длина шифротекста не кратна 16")
    pt = b"".join(decrypt_block(data[i:i + B], key) for i in range(0, len(data), B))
    return unpad(pt)


# ---------- CBC ----------
def _check_iv(iv):
    # строгая проверка IV: только bytes, ровно 16 байт
    if not isinstance(iv, (bytes, bytearray)) or len(iv) != B:
        raise ValueError("IV должен быть bytes длиной ровно 16")


def _xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def cbc_encrypt(data, key, iv):
    _check_iv(iv)
    data = pad(data)
    out, prev = b"", bytes(iv)  # C_0 = IV
    for i in range(0, len(data), B):
        prev = encrypt_block(_xor(data[i:i + B], prev), key)  # C_i = E_K(P_i xor C_{i-1})
        out += prev
    return out


def cbc_decrypt(data, key, iv):
    _check_iv(iv)
    if not data or len(data) % B:
        raise ValueError("длина шифротекста не кратна 16")
    out, prev = b"", bytes(iv)  # C_0 = IV
    for i in range(0, len(data), B):
        c = data[i:i + B]
        out += _xor(decrypt_block(c, key), prev)  # P_i = D_K(C_i) xor C_{i-1}
        prev = c
    return unpad(out)
