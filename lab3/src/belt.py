"""Модуль 1. Блочный шифр СТБ 34.101.31 («БелТ»).

Блок 128 бит, ключ 256 бит, 8 раундов. Слова 32-битные, little-endian.
Публичный интерфейс: encrypt_block(pt_block, key), decrypt_block(ct_block, key).
"""
from functools import lru_cache

MASK = 0xFFFFFFFF
BLOCK_SIZE = 16
KEY_SIZE = 32

# H-блок (таблица подстановок) из СТБ 34.101.31, 16 строк по 16 байт
H = bytes.fromhex(" ".join([
    "B1 94 BA C8 0A 08 F5 3B 36 6D 00 8E 58 4A 5D E4",
    "85 04 FA 9D 1B B6 C7 AC 25 2E 72 C2 02 FD CE 0D",
    "5B E3 D6 12 17 B9 61 81 FE 67 86 AD 71 6B 89 0B",
    "5C B0 C0 FF 33 C3 56 B8 35 C4 05 AE D8 E0 7F 99",
    "E1 2B DC 1A E2 82 57 EC 70 3F CC F0 95 EE 8D F1",
    "C1 AB 76 38 9F E6 78 CA F7 C6 F8 60 D5 BB 9C 4F",
    "F3 3C 65 7B 63 7C 30 6A DD 4E A7 79 9E B2 3D 31",
    "3E 98 B5 6E 27 D3 BC CF 59 1E 18 1F 4C 5A B7 93",
    "E9 DE E7 2C 8F 0C 0F A6 2D DB 49 F4 6F 73 96 47",
    "06 07 53 16 ED 24 7A 37 39 CB A3 83 03 A9 8B F6",
    "92 BD 9B 1C E5 D1 41 01 54 45 FB C9 5E 4D 0E F2",
    "68 20 80 AA 22 7D 64 2F 26 87 F9 34 90 40 55 11",
    "BE 32 97 13 43 FC 9A 48 A0 2A 88 5F 19 4B 09 A1",
    "7E CD A4 D0 15 44 AF 8C A5 84 50 BF 66 D2 E8 8A",
    "A2 D7 46 52 42 A8 DF B3 69 74 C5 51 EB 23 29 21",
    "D4 EF D9 B4 3A 62 28 75 91 14 10 EA 77 6C DA 1D",
]))
assert len(H) == 256 and len(set(H)) == 256, "H должен быть перестановкой байт"


def _rot_hi(x: int, r: int) -> int:
    """Циклический сдвиг 32-битного слова влево на r бит (RotHi^r)."""
    return ((x << r) | (x >> (32 - r))) & MASK


def _G(r: int, u: int) -> int:
    """G_r(u): подстановка H по четырём байтам слова, затем RotHi^r."""
    w = (H[u & 0xFF]
         | (H[(u >> 8) & 0xFF] << 8)
         | (H[(u >> 16) & 0xFF] << 16)
         | (H[(u >> 24) & 0xFF] << 24))
    return _rot_hi(w, r)


@lru_cache(maxsize=16)
def _key_schedule(key: bytes) -> tuple:
    """256-битный ключ -> 8 слов; k[1..56] получаются циклическим повторением."""
    if len(key) != KEY_SIZE:
        raise ValueError("ключ БелТ должен быть 32 байта")
    K = [int.from_bytes(key[4 * j:4 * j + 4], "little") for j in range(8)]
    return tuple([0] + [K[(i - 1) % 8] for i in range(1, 57)])  # индексация с 1


def _words(block: bytes):
    if len(block) != BLOCK_SIZE:
        raise ValueError("блок должен быть ровно 16 байт")
    return [int.from_bytes(block[4 * j:4 * j + 4], "little") for j in range(4)]


def encrypt_block(pt_block: bytes, key: bytes) -> bytes:
    k = _key_schedule(bytes(key))
    a, b, c, d = _words(pt_block)
    for i in range(1, 9):
        b ^= _G(5, (a + k[7 * i - 6]) & MASK)
        c ^= _G(21, (d + k[7 * i - 5]) & MASK)
        a = (a - _G(13, (b + k[7 * i - 4]) & MASK)) & MASK
        e = _G(21, (b + c + k[7 * i - 3]) & MASK) ^ i
        b = (b + e) & MASK
        c = (c - e) & MASK
        d = (d + _G(13, (c + k[7 * i - 2]) & MASK)) & MASK
        b ^= _G(21, (a + k[7 * i - 1]) & MASK)
        c ^= _G(5, (d + k[7 * i]) & MASK)
        a, b = b, a
        c, d = d, c
        b, c = c, b
    return b"".join(w.to_bytes(4, "little") for w in (b, d, a, c))


def decrypt_block(ct_block: bytes, key: bytes) -> bytes:
    k = _key_schedule(bytes(key))
    a, b, c, d = _words(ct_block)
    for i in range(8, 0, -1):
        b ^= _G(5, (a + k[7 * i]) & MASK)
        c ^= _G(21, (d + k[7 * i - 1]) & MASK)
        a = (a - _G(13, (b + k[7 * i - 2]) & MASK)) & MASK
        e = _G(21, (b + c + k[7 * i - 3]) & MASK) ^ i
        b = (b + e) & MASK
        c = (c - e) & MASK
        d = (d + _G(13, (c + k[7 * i - 4]) & MASK)) & MASK
        b ^= _G(21, (a + k[7 * i - 5]) & MASK)
        c ^= _G(5, (d + k[7 * i - 6]) & MASK)
        a, b = b, a
        c, d = d, c
        a, d = d, a
    return b"".join(w.to_bytes(4, "little") for w in (c, a, d, b))
