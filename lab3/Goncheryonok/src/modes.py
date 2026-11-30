import os
from belt import encrypt_block, decrypt_block

BLOCK = 16


def pkcs7_pad(data: bytes) -> bytes:
    k = BLOCK - (len(data) % BLOCK)
    return data + bytes([k]) * k


def pkcs7_unpad(data: bytes) -> bytes:
    if not data or len(data) % BLOCK != 0:
        raise ValueError("Ошибка длины при снятии паддинга")
    k = data[-1]
    if not (1 <= k <= BLOCK):
        raise ValueError("Неверное значение байта паддинга")
    if data[-k:] != bytes([k]) * k:
        raise ValueError("Байты паддинга не совпадают")
    return data[:-k]


def ecb_encrypt(pt: bytes, key: bytes) -> bytes:
    pt = pkcs7_pad(pt)
    out = bytearray()
    for i in range(0, len(pt), BLOCK):
        out += encrypt_block(pt[i:i + BLOCK], key)
    return bytes(out)


def ecb_decrypt(ct: bytes, key: bytes) -> bytes:
    if len(ct) % BLOCK != 0:
        raise ValueError("Длина шифротекста должна быть кратна 16")
    out = bytearray()
    for i in range(0, len(ct), BLOCK):
        out += decrypt_block(ct[i:i + BLOCK], key)
    return pkcs7_unpad(bytes(out))


def _ctr_keystream(nonce_int, n_blocks):
    for i in range(n_blocks):
        t = (nonce_int + i) & ((1 << 128) - 1)
        yield t.to_bytes(16, "big")


def ctr_crypt(data: bytes, key: bytes, nonce: bytes) -> bytes:
    if len(nonce) != 16:
        raise ValueError("nonce (счетчик) должен быть 16 байт")

    n_blocks = (len(data) + BLOCK - 1) // BLOCK
    nonce_int = int.from_bytes(nonce, "big")
    out = bytearray()

    idx = 0
    for gamma_block in _ctr_keystream(nonce_int, n_blocks):
        chunk = data[idx:idx + BLOCK]
        ks = encrypt_block(gamma_block, key)
        out += bytes(a ^ b for a, b in zip(chunk, ks))
        idx += BLOCK

    return bytes(out)