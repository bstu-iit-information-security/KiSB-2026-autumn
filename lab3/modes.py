"""Режимы ECB и CTR, паддинг PKCS#7."""

from belt import encrypt_block, decrypt_block, BLOCK_SIZE

NONCE_SIZE = 8
COUNTER_SIZE = 8
BYTE_ORDER = "little"  # порядок байт как в БелТ


def pad(data, block_size=BLOCK_SIZE):
    k = block_size - len(data) % block_size
    return data + bytes([k]) * k


def unpad(data, block_size=BLOCK_SIZE):
    if not data or len(data) % block_size:
        raise ValueError("Некорректная длина данных для снятия паддинга")
    k = data[-1]
    if not 1 <= k <= block_size or data[-k:] != bytes([k]) * k:
        raise ValueError("Некорректный паддинг")
    return data[:-k]


def _blocks(data):
    return [data[i:i + BLOCK_SIZE] for i in range(0, len(data), BLOCK_SIZE)]


def ecb_encrypt(data, key):
    return b"".join(encrypt_block(b, key) for b in _blocks(pad(data)))


def ecb_decrypt(data, key):
    if len(data) % BLOCK_SIZE:
        raise ValueError("Длина шифротекста должна быть кратна 16")
    return unpad(b"".join(decrypt_block(b, key) for b in _blocks(data)))


def counter_block(iv, i, byte_order=BYTE_ORDER):
    if len(iv) != NONCE_SIZE:
        raise ValueError("IV должен быть длиной 8 байт")
    return iv + i.to_bytes(COUNTER_SIZE, byte_order)


def ctr_crypt(data, key, iv):
    out = bytearray()
    for n, block in enumerate(_blocks(data), start=1):
        gamma = encrypt_block(counter_block(iv, n), key)
        out += bytes(x ^ y for x, y in zip(block, gamma))
    return bytes(out)
