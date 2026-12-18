
"""
Реализация блочного шифра БелТ (СТБ 34.101.31), вариант 8.
"""

MASK32 = 0xFFFFFFFF

# Таблица нелинейной подстановки H (СТБ 34.101.31-2011, Приложение А)
H_BOX = (
    0xB1, 0x94, 0xBA, 0xC8, 0x0A, 0x08, 0xF5, 0x3B,
    0x36, 0x6D, 0x00, 0x8E, 0x58, 0x4A, 0x5D, 0xE4,
    0x85, 0x04, 0xFA, 0x9D, 0x1B, 0xB6, 0xC7, 0xAC,
    0x25, 0x2E, 0x72, 0xC2, 0x02, 0xFD, 0xCE, 0x0D,
    0x5B, 0xE3, 0xD6, 0x12, 0x17, 0xB9, 0x61, 0x81,
    0xFE, 0x67, 0x86, 0xAD, 0x71, 0x6B, 0x89, 0x0B,
    0x5C, 0xB0, 0xC0, 0xFF, 0x33, 0xC3, 0x56, 0xB8,
    0x35, 0xC4, 0x05, 0xAE, 0xD8, 0xE0, 0x7F, 0x99,
    0xE1, 0x2B, 0xDC, 0x1A, 0xE2, 0x82, 0x57, 0xEC,
    0x70, 0x3F, 0xCC, 0xF0, 0x95, 0xEE, 0x8D, 0xF1,
    0xC1, 0xAB, 0x76, 0x38, 0x9F, 0xE6, 0x78, 0xCA,
    0xF7, 0xC6, 0xF8, 0x60, 0xD5, 0xBB, 0x9C, 0x4F,
    0xF3, 0x3C, 0x65, 0x7B, 0x63, 0x7C, 0x30, 0x6A,
    0xDD, 0x4E, 0xA7, 0x79, 0x9E, 0xB2, 0x3D, 0x31,
    0x3E, 0x98, 0xB5, 0x6E, 0x27, 0xD3, 0xBC, 0xCF,
    0x59, 0x1E, 0x18, 0x1F, 0x4C, 0x5A, 0xB7, 0x93,
    0xE9, 0xDE, 0xE7, 0x2C, 0x8F, 0x0C, 0x0F, 0xA6,
    0x2D, 0xDB, 0x49, 0xF4, 0x6F, 0x73, 0x96, 0x47,
    0x06, 0x07, 0x53, 0x16, 0xED, 0x24, 0x7A, 0x37,
    0x39, 0xCB, 0xA3, 0x83, 0x03, 0xA9, 0x8B, 0xF6,
    0x92, 0xBD, 0x9B, 0x1C, 0xE5, 0xD1, 0x41, 0x01,
    0x54, 0x45, 0xFB, 0xC9, 0x5E, 0x4D, 0x0E, 0xF2,
    0x68, 0x20, 0x80, 0xAA, 0x22, 0x7D, 0x64, 0x2F,
    0x26, 0x87, 0xF9, 0x34, 0x90, 0x40, 0x55, 0x11,
    0xBE, 0x32, 0x97, 0x13, 0x43, 0xFC, 0x9A, 0x48,
    0xA0, 0x2A, 0x88, 0x5F, 0x19, 0x4B, 0x09, 0xA1,
    0x7E, 0xCD, 0xA4, 0xD0, 0x15, 0x44, 0xAF, 0x8C,
    0xA5, 0x84, 0x50, 0xBF, 0x66, 0xD2, 0xE8, 0x8A,
    0xA2, 0xD7, 0x46, 0x52, 0x42, 0xA8, 0xDF, 0xB3,
    0x69, 0x74, 0xC5, 0x51, 0xEB, 0x23, 0x29, 0x21,
    0xD4, 0xEF, 0xD9, 0xB4, 0x3A, 0x62, 0x28, 0x75,
    0x91, 0x14, 0x10, 0xEA, 0x77, 0x6C, 0xDA, 0x1D,
)


def _rot_hi(x: int, r: int) -> int:
    """Циклический сдвиг 32-битного слова влево на r бит."""
    x &= MASK32
    return ((x << r) | (x >> (32 - r))) & MASK32


def g_func(u: int, r: int) -> int:
    """Преобразование G_r(u): подстановка байтов через H-блок и циклический сдвиг на r бит."""
    u &= MASK32
    b0 = H_BOX[u & 0xFF]
    b1 = H_BOX[(u >> 8) & 0xFF]
    b2 = H_BOX[(u >> 16) & 0xFF]
    b3 = H_BOX[(u >> 24) & 0xFF]
    combined = b0 | (b1 << 8) | (b2 << 16) | (b3 << 24)
    return _rot_hi(combined, r)


def _expand_key(key: bytes) -> list[int]:
    """Развертывание 256-битного ключа в 56 32-битных раундовых подключей k[1..56]."""
    if len(key) != 32:
        raise ValueError("Ключ БелТ должен иметь длину ровно 32 байта (256 бит).")
    theta = [int.from_bytes(key[i * 4:(i + 1) * 4], "little") for i in range(8)]
    return [theta[i % 8] for i in range(56)]


def encrypt_block(pt_block: bytes, key: bytes) -> bytes:
    """
    Зашифрование одного 128-битного блока алгоритмом СТБ 34.101.31 («БелТ»).
    :param pt_block: открытый блок (16 байт)
    :param key: ключ шифрования (32 байта)
    :return: зашифрованный блок (16 байт)
    """
    if len(pt_block) != 16:
        raise ValueError("Размер блока БелТ должен быть ровно 16 байт (128 бит).")
    k = _expand_key(key)
    a = int.from_bytes(pt_block[0:4], "little")
    b = int.from_bytes(pt_block[4:8], "little")
    c = int.from_bytes(pt_block[8:12], "little")
    d = int.from_bytes(pt_block[12:16], "little")

    for i in range(1, 9):
        idx = 7 * (i - 1)
        b = (b ^ g_func((a + k[idx + 0]) & MASK32, 5)) & MASK32
        c = (c ^ g_func((d + k[idx + 1]) & MASK32, 21)) & MASK32
        a = (a - g_func((b + k[idx + 2]) & MASK32, 13)) & MASK32
        e = (g_func((b + c + k[idx + 3]) & MASK32, 21) ^ i) & MASK32
        b = (b + e) & MASK32
        c = (c - e) & MASK32
        d = (d + g_func((c + k[idx + 4]) & MASK32, 13)) & MASK32
        b = (b ^ g_func((a + k[idx + 5]) & MASK32, 21)) & MASK32
        c = (c ^ g_func((d + k[idx + 6]) & MASK32, 5)) & MASK32
        a, b = b, a
        c, d = d, c
        b, c = c, b

    return (
        b.to_bytes(4, "little")
        + d.to_bytes(4, "little")
        + a.to_bytes(4, "little")
        + c.to_bytes(4, "little")
    )


def decrypt_block(ct_block: bytes, key: bytes) -> bytes:
    """
    Расшифрование одного 128-битного блока алгоритмом СТБ 34.101.31 («БелТ»).
    :param ct_block: зашифрованный блок (16 байт)
    :param key: ключ шифрования (32 байта)
    :return: расшифрованный блок (16 байт)
    """
    if len(ct_block) != 16:
        raise ValueError("Размер блока БелТ должен быть ровно 16 байт (128 бит).")
    k = _expand_key(key)
    a = int.from_bytes(ct_block[0:4], "little")
    b = int.from_bytes(ct_block[4:8], "little")
    c = int.from_bytes(ct_block[8:12], "little")
    d = int.from_bytes(ct_block[12:16], "little")

    for i in range(8, 0, -1):
        idx = 7 * (i - 1)
        b = (b ^ g_func((a + k[idx + 6]) & MASK32, 5)) & MASK32
        c = (c ^ g_func((d + k[idx + 5]) & MASK32, 21)) & MASK32
        a = (a - g_func((b + k[idx + 4]) & MASK32, 13)) & MASK32
        e = (g_func((b + c + k[idx + 3]) & MASK32, 21) ^ i) & MASK32
        b = (b + e) & MASK32
        c = (c - e) & MASK32
        d = (d + g_func((c + k[idx + 2]) & MASK32, 13)) & MASK32
        b = (b ^ g_func((a + k[idx + 1]) & MASK32, 21)) & MASK32
        c = (c ^ g_func((d + k[idx + 0]) & MASK32, 5)) & MASK32
        a, b = b, a
        c, d = d, c
        a, d = d, a

    return (
        c.to_bytes(4, "little")
        + a.to_bytes(4, "little")
        + d.to_bytes(4, "little")
        + b.to_bytes(4, "little")
    )
