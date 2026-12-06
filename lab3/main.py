"""Тесты БелТ, ECB и CTR."""

import os
from belt import encrypt_block, decrypt_block, H
from modes import (pad, unpad, ecb_encrypt, ecb_decrypt, ctr_crypt, counter_block)

KEY = bytes(range(32))
IV = bytes.fromhex("0102030405060708")
OUT = "out"


def test_standard_vector():
    print("== 1. Контрольный пример СТБ 34.101.31 (А.1) ==")
    x, k = H[:16], H[128:160]
    y = encrypt_block(x, k)
    print("Y        :", y.hex().upper())
    ok = y.hex().upper() == "69CCA1C93557C9E3D66BC3E0FA88FA6E" and decrypt_block(y, k) == x
    print("Совпадает с эталоном, расшифрование верно:", ok)


def test_strings():
    print("\n== 2. Шифрование и расшифрование строк ==")
    msg = "Лабораторная работа №3: БелТ".encode("utf-8")
    c = ecb_encrypt(msg, KEY)
    print("ECB :", c.hex(), "->", ecb_decrypt(c, KEY).decode() == msg.decode())
    c = ctr_crypt(msg, KEY, IV)
    print("CTR :", c.hex(), "->", ctr_crypt(c, KEY, IV).decode() == msg.decode())


def test_padding():
    print("\n== 3. Паддинг PKCS#7 (ECB) и CTR без паддинга ==")
    for n in (10, 16, 20):
        msg = b"A" * n
        padded = pad(msg)
        c_ecb = ecb_encrypt(msg, KEY)
        c_ctr = ctr_crypt(msg, KEY, IV)
        ok = (unpad(padded) == msg and ecb_decrypt(c_ecb, KEY) == msg
              and ctr_crypt(c_ctr, KEY, IV) == msg)
        print(f"L={n:2}: добавлено {len(padded) - n:2} байт, "
              f"ECB: {len(c_ecb)} байт, CTR: {len(c_ctr)} байт, корректно: {ok}")
    try:
        unpad(b"\x00" * 15 + b"\x05")
    except ValueError as e:
        print("Некорректный паддинг отклонён:", e)


def test_counter():
    print("\n== 4. Формирование блока счётчика (IV = 0102030405060708) ==")
    for i in (1, 2, 256):
        le = counter_block(IV, i, "little").hex()
        be = counter_block(IV, i, "big").hex()
        print(f"i={i:3}: little-endian {le} | big-endian {be}")
    msg = b"counter byte order check"
    c_le = ctr_crypt(msg, KEY, IV)
    print("Результат отличается от big-endian варианта счётчика:",
          c_le != bytes(a ^ b for a, b in zip(msg, b"".join(
              encrypt_block(counter_block(IV, n, "big"), KEY) for n in (1, 2)))))


def make_bmp(path, size=256):
    pixels = bytearray()
    c = size // 2
    for y in range(size - 1, -1, -1):
        for x in range(size):
            r2 = (x - c) ** 2 + (y - c) ** 2
            if r2 < 40 ** 2:
                bgr = (0, 0, 220)
            elif r2 < 90 ** 2:
                bgr = (255, 255, 255)
            else:
                bgr = (40, 160, 40) if (x // 32) % 2 else (200, 80, 0)
            pixels += bytes(bgr)
    header = (b"BM" + (54 + len(pixels)).to_bytes(4, "little") + b"\0\0\0\0"
              + (54).to_bytes(4, "little") + (40).to_bytes(4, "little")
              + size.to_bytes(4, "little") + size.to_bytes(4, "little")
              + (1).to_bytes(2, "little") + (24).to_bytes(2, "little")
              + bytes(24))
    with open(path, "wb") as f:
        f.write(header + pixels)


def test_bmp():
    print("\n== 5. ECB и CTR на bitmap-изображении ==")
    os.makedirs(OUT, exist_ok=True)
    src = os.path.join(OUT, "original.bmp")
    make_bmp(src)
    data = open(src, "rb").read()
    header, pixels = data[:54], data[54:]
    # шифруем только пиксели, заголовок оставляем
    ecb = ecb_encrypt(pixels, KEY)[:len(pixels)]
    ctr = ctr_crypt(pixels, KEY, IV)
    open(os.path.join(OUT, "ecb.bmp"), "wb").write(header + ecb)
    open(os.path.join(OUT, "ctr.bmp"), "wb").write(header + ctr)
    blocks = lambda d: [d[i:i + 16] for i in range(0, len(d) - 15, 16)]
    print("Уникальных блоков в открытых данных:", len(set(blocks(pixels))))
    print("Уникальных блоков в ECB-шифротексте:", len(set(blocks(ecb))))
    print("Уникальных блоков в CTR-шифротексте:", len(set(blocks(ctr))),
          "из", len(blocks(ctr)))
    print("Файлы: out/original.bmp, out/ecb.bmp, out/ctr.bmp")


if __name__ == "__main__":
    test_standard_vector()
    test_strings()
    test_padding()
    test_counter()
    test_bmp()
