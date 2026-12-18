# Режимы шифрования ECB и CFB, паддинг PKCS#7

from aes128 import encrypt_block, decrypt_block

BLOCK_SIZE = 16


def pad_pkcs7(data: bytes, block_size: int = BLOCK_SIZE) -> bytes:
    pad_len = block_size - (len(data) % block_size)
    return data + bytes([pad_len] * pad_len)


def unpad_pkcs7(data: bytes, block_size: int = BLOCK_SIZE) -> bytes:
    if not data or len(data) % block_size != 0:
        raise ValueError("Некорректная длина дополненного сообщения")
    pad_len = data[-1]
    if pad_len < 1 or pad_len > block_size:
        raise ValueError("Некорректное значение паддинга")
    if data[-pad_len:] != bytes([pad_len] * pad_len):
        raise ValueError("Ошибка проверки паддинга PKCS#7")
    return data[:-pad_len]


def xor_bytes(a: bytes, b: bytes) -> bytes:
    return bytes(x ^ y for x, y in zip(a, b))


def encrypt_ecb(plaintext: bytes, key: bytes) -> bytes:
    padded = pad_pkcs7(plaintext)
    out = bytearray()
    for i in range(0, len(padded), BLOCK_SIZE):
        block = padded[i:i + BLOCK_SIZE]
        out.extend(encrypt_block(block, key))
    return bytes(out)


def decrypt_ecb(ciphertext: bytes, key: bytes) -> bytes:
    if len(ciphertext) % BLOCK_SIZE != 0:
        raise ValueError("Длина шифротекста ECB должна быть кратна 16 байтам")
    out = bytearray()
    for i in range(0, len(ciphertext), BLOCK_SIZE):
        block = ciphertext[i:i + BLOCK_SIZE]
        out.extend(decrypt_block(block, key))
    return unpad_pkcs7(bytes(out))


def encrypt_cfb(plaintext: bytes, key: bytes, iv: bytes) -> bytes:
    if len(iv) != BLOCK_SIZE:
        raise ValueError("IV должен быть 16 байт")
    out = bytearray()
    prev = iv
    for i in range(0, len(plaintext), BLOCK_SIZE):
        chunk = plaintext[i:i + BLOCK_SIZE]
        keystream = encrypt_block(prev, key)
        c_chunk = xor_bytes(chunk, keystream[:len(chunk)])
        out.extend(c_chunk)
        prev = c_chunk if len(c_chunk) == BLOCK_SIZE else prev
    return bytes(out)


def decrypt_cfb(ciphertext: bytes, key: bytes, iv: bytes) -> bytes:
    if len(iv) != BLOCK_SIZE:
        raise ValueError("IV должен быть 16 байт")
    out = bytearray()
    prev = iv
    for i in range(0, len(ciphertext), BLOCK_SIZE):
        c_chunk = ciphertext[i:i + BLOCK_SIZE]
        keystream = encrypt_block(prev, key)
        p_chunk = xor_bytes(c_chunk, keystream[:len(c_chunk)])
        out.extend(p_chunk)
        prev = c_chunk if len(c_chunk) == BLOCK_SIZE else prev
    return bytes(out)