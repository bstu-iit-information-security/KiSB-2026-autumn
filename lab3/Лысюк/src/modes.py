# modes.py
from belt import encrypt_block, decrypt_block

BLOCK_SIZE = 16

# ---------- PKCS#7 ----------
def pkcs7_pad(data: bytes, block_size: int = BLOCK_SIZE) -> bytes:
    k = block_size - (len(data) % block_size)
    return data + bytes([k]) * k

def pkcs7_unpad(data: bytes, block_size: int = BLOCK_SIZE) -> bytes:
    if not data or len(data) % block_size != 0:
        raise ValueError("Некорректная длина")
    k = data[-1]
    if k < 1 or k > block_size or data[-k:] != bytes([k]) * k:
        raise ValueError("Ошибка паддинга")
    return data[:-k]

# ---------- ECB ----------
def ecb_encrypt(plaintext: bytes, key: bytes) -> bytes:
    data = pkcs7_pad(plaintext, BLOCK_SIZE)
    return b"".join(encrypt_block(data[i:i+BLOCK_SIZE], key) for i in range(0, len(data), BLOCK_SIZE))

def ecb_decrypt(ciphertext: bytes, key: bytes) -> bytes:
    if len(ciphertext) % BLOCK_SIZE != 0:
        raise ValueError("Шифротекст ECB должен быть кратен 16 байтам")
    out = b"".join(decrypt_block(ciphertext[i:i+BLOCK_SIZE], key) for i in range(0, len(ciphertext), BLOCK_SIZE))
    return pkcs7_unpad(out, BLOCK_SIZE)

# ---------- OFB ----------
def ofb_keystream(iv: bytes, key: bytes, length: int) -> bytes:
    if len(iv) != BLOCK_SIZE:
        raise ValueError("IV должен быть 16 байт")
    ks = bytearray()
    state = iv
    while len(ks) < length:
        state = encrypt_block(state, key)
        ks += state
    return bytes(ks[:length])

def ofb_encrypt(plaintext: bytes, key: bytes, iv: bytes) -> bytes:
    ks = ofb_keystream(iv, key, len(plaintext))
    return bytes(p ^ k for p, k in zip(plaintext, ks))

def ofb_decrypt(ciphertext: bytes, key: bytes, iv: bytes) -> bytes:
    ks = ofb_keystream(iv, key, len(ciphertext))
    return bytes(c ^ k for c, k in zip(ciphertext, ks))