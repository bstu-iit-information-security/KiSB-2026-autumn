# lab3/modes.py
import os
from belt import encrypt_block, decrypt_block

BLOCK_SIZE = 16

# --- Паддинг PKCS#7 ---
def pad_pkcs7(data: bytes) -> bytes:
    pad_len = BLOCK_SIZE - (len(data) % BLOCK_SIZE)
    return data + bytes([pad_len] * pad_len)

def unpad_pkcs7(data: bytes) -> bytes:
    if not data:
        return data
    pad_len = data[-1]
    if pad_len < 1 or pad_len > BLOCK_SIZE:
        raise ValueError("Некорректный паддинг")
    if data[-pad_len:] != bytes([pad_len] * pad_len):
        raise ValueError("Некорректный паддинг")
    return data[:-pad_len]

# --- Режим ECB ---
def encrypt_ecb(plaintext: bytes, key: bytes) -> bytes:
    padded = pad_pkcs7(plaintext)
    ciphertext = b''
    for i in range(0, len(padded), BLOCK_SIZE):
        block = padded[i:i+BLOCK_SIZE]
        ciphertext += encrypt_block(block, key)
    return ciphertext

def decrypt_ecb(ciphertext: bytes, key: bytes) -> bytes:
    plaintext = b''
    for i in range(0, len(ciphertext), BLOCK_SIZE):
        block = ciphertext[i:i+BLOCK_SIZE]
        plaintext += decrypt_block(block, key)
    return unpad_pkcs7(plaintext)

# --- Режим OFB ---
def encrypt_ofb(plaintext: bytes, key: bytes, iv: bytes = None) -> tuple:
    if iv is None:
        iv = os.urandom(BLOCK_SIZE)
    
    ciphertext = b''
    feedback = iv
    for i in range(0, len(plaintext), BLOCK_SIZE):
        feedback = encrypt_block(feedback, key) # Генерируем гамму
        block = plaintext[i:i+BLOCK_SIZE]
        ct_block = bytes([b ^ g for b, g in zip(block, feedback)])
        ciphertext += ct_block
    return ciphertext, iv

def decrypt_ofb(ciphertext: bytes, key: bytes, iv: bytes) -> bytes:
    plaintext = b''
    feedback = iv
    for i in range(0, len(ciphertext), BLOCK_SIZE):
        feedback = encrypt_block(feedback, key)
        block = ciphertext[i:i+BLOCK_SIZE]
        pt_block = bytes([b ^ g for b, g in zip(block, feedback)])
        plaintext += pt_block
    return plaintext