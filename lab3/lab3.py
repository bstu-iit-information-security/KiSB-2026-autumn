# Тестирование AES-128 и режимов ECB + CFB (Вариант 7)

from aes128 import encrypt_block, decrypt_block
from modes import (
    pad_pkcs7, unpad_pkcs7,
    encrypt_ecb, decrypt_ecb,
    encrypt_cfb, decrypt_cfb,
    BLOCK_SIZE
)

KEY = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
IV  = bytes.fromhex("000102030405060708090a0b0c0d0e0f")


def to_hex(b: bytes) -> str:
    return b.hex()


def test_aes_vector():
    print("=== 1. Проверка AES-128 на тестовом векторе FIPS-197 ===")
    test_key = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
    pt = bytes.fromhex("00112233445566778899aabbccddeeff")
    expected_ct = bytes.fromhex("69c4e0d86a7b0430d8cdb78070b4c55a")
    ct = encrypt_block(pt, test_key)
    dec = decrypt_block(ct, test_key)
    print("Открытый текст :", to_hex(pt))
    print("Шифротекст     :", to_hex(ct))
    print("Ожидалось      :", to_hex(expected_ct))
    print("Совпало        :", ct == expected_ct)
    print("Расшифровано   :", to_hex(dec))
    print("OK             :", dec == pt)

def test_padding():
    print("\n=== 2. Демонстрация паддинга PKCS#7 ===")
    for label, data in [
        ("меньше 16 байт (5 байт)", b"Hello"),
        ("ровно 16 байт", b"0123456789abcdef"),
        ("больше 16 байт (20 байт)", b"0123456789abcdefghij"),
    ]:
        padded = pad_pkcs7(data)
        unpadded = unpad_pkcs7(padded)
        print(f"{label}:")
        print("  исходная длина :", len(data))
        print("  после паддинга :", len(padded), "байт")
        print("  хвост паддинга :", padded[-16:].hex())
        print("  снятие паддинга:", unpadded == data)


def test_modes_roundtrip():
    print("\n=== 3. Шифрование и расшифрование ECB и CFB ===")
    samples = [
        ("5 байт", b"Hello"),
        ("16 байт", b"0123456789abcdef"),
        ("20 байт", b"0123456789abcdefghij"),
        ("37 байт (неполный блок в CFB)", b"Laboratory work 3: AES-128 ECB and CFB!"),
    ]

    for label, msg in samples:
        ecb_ct = encrypt_ecb(msg, KEY)
        ecb_pt = decrypt_ecb(ecb_ct, KEY)

        cfb_ct = encrypt_cfb(msg, KEY, IV)
        cfb_pt = decrypt_cfb(cfb_ct, KEY, IV)

        print(f"\nСообщение ({label}): {msg!r}")
        print("  ECB шифротекст:", to_hex(ecb_ct))
        print("  ECB обратно   :", ecb_pt == msg)
        print("  CFB шифротекст:", to_hex(cfb_ct))
        print("  CFB обратно   :", cfb_pt == msg)


def test_ecb_vs_cfb_pattern():
    print("\n=== 4. Сравнение ECB и CFB на повторяющихся блоках ===")
    # 4 блока по 16 байт: блок 1 и блок 3 одинаковые
    b1 = b"A" * 16
    b2 = b"B" * 16
    b3 = b"A" * 16
    b4 = b"C" * 16
    data = b1 + b2 + b3 + b4

    ecb_ct = encrypt_ecb(data, KEY)
    cfb_ct = encrypt_cfb(data, KEY, IV)

    ecb_blocks = [ecb_ct[i:i + 16] for i in range(0, len(ecb_ct), 16)]
    cfb_blocks = [cfb_ct[i:i + 16] for i in range(0, len(cfb_ct), 16)]

    print("Блок 1 == Блок 3 в открытом тексте :", b1 == b3)
    print("ECB: блок 1 == блок 3 в шифротексте:", ecb_blocks[0] == ecb_blocks[2])
    print("CFB: блок 1 == блок 3 в шифротексте:", cfb_blocks[0] == cfb_blocks[2])
    print("\nECB блоки:")
    for i, blk in enumerate(ecb_blocks, 1):
        print(f"  {i}: {to_hex(blk)}")
    print("CFB блоки:")
    for i, blk in enumerate(cfb_blocks, 1):
        print(f"  {i}: {to_hex(blk)}")


if __name__ == "__main__":
    test_aes_vector()
    test_padding()
    test_modes_roundtrip()
    test_ecb_vs_cfb_pattern()