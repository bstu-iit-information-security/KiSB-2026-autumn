import os
import struct
import sys
import aes
from modes import ecb_encrypt, ecb_decrypt, cbc_encrypt, cbc_decrypt, pad, unpad

key = bytes(range(16))
iv = bytes(range(100, 116))
h = bytes.fromhex


def title(s):
    print(f"\n=== {s} " + "=" * (60 - len(s)))


def check(name, ok):
    assert ok, name
    print(f"  {name:<50}[ OK ]")


def blocks(c):
    return [c[i:i + 16] for i in range(0, len(c), 16)]


def raises(f, *a):
    try:
        f(*a)
    except ValueError:
        return True
    return False


print(f"AES-128 | ECB + CBC | key={key.hex()} | iv={iv.hex()}")

# ---- 1. эталонные векторы ----
title("1. Эталонные векторы")
k = h("2b7e151628aed2a6abf7158809cf4f3c")
v_iv = h("000102030405060708090a0b0c0d0e0f")
v_pt = h("6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e51"
         "30c81c46a35ce411e5fbc1191a0a52eff69f2445df4f9b17ad2b417be66c3710")
v_ecb = h("3ad77bb40d7a3660a89ecaf32466ef97f5d3d58503b9699de785895a96fdbaaf"
          "43b1cd7f598ece23881b00e3ed0306887b0c785e27e8ad3f8223207104725dd4")
v_cbc = h("7649abac8119b246cee98e9b12e9197d5086cb9b507219ee95db113a917678b2"
          "73bed6b8e3c1743b7116e69e22229516" "3ff1caa1681fac09120eca307586e1a7")
fk, fp, fc = h("000102030405060708090a0b0c0d0e0f"), h("00112233445566778899aabbccddeeff"), \
    h("69c4e0d86a7b0430d8cdb78070b4c55a")
check("AES block FIPS-197 (encrypt)", aes.encrypt_block(fp, fk) == fc)
check("AES block FIPS-197 (decrypt)", aes.decrypt_block(fc, fk) == fp)
check("AES block SP 800-38A ECB, 4 блока",
      b"".join(aes.encrypt_block(b, k) for b in blocks(v_pt)) == v_ecb)
# в векторе SP 800-38A нет padding, поэтому последний блок padding отбрасываем
check("CBC SP 800-38A (encrypt)", cbc_encrypt(v_pt, k, v_iv)[:64] == v_cbc)
check("CBC SP 800-38A (decrypt)", cbc_decrypt(cbc_encrypt(v_pt, k, v_iv), k, v_iv) == v_pt)

# ---- 2. строка ----
title("2. Тестовая строка")
msg = "Привет, AES! Лаба 3".encode()
ce, cc = ecb_encrypt(msg, key), cbc_encrypt(msg, key, iv)
print(f"  открытый ({len(msg)} Б): {msg.decode()}")
print(f"  ECB ({len(ce)} Б): {ce.hex()}")
print(f"  CBC ({len(cc)} Б): {cc.hex()}")
check("ECB расшифровано верно", ecb_decrypt(ce, key) == msg)
check("CBC расшифровано верно", cbc_decrypt(cc, key, iv) == msg)

# ---- 3. padding ----
title("3. Padding PKCS#7")
print("  длина | +pad | после pad | ECB ct | CBC ct | расшифровка")
for n in (5, 16, 21):
    m = os.urandom(n)
    ok = ecb_decrypt(ecb_encrypt(m, key), key) == m and cbc_decrypt(cbc_encrypt(m, key, iv), key, iv) == m
    print(f"  {n:5d} | {len(pad(m)) - n:4d} | {len(pad(m)):9d} | {len(ecb_encrypt(m, key)):6d} | "
          f"{len(cbc_encrypt(m, key, iv)):6d} | {'OK' if ok else 'FAIL'}")
    assert ok
check("unpad отклоняет неверный padding",
      all(raises(unpad, b) for b in (b"A" * 15 + b"\x00", b"A" * 14 + b"\x01\x02", b"A" * 16)))

# ---- 4. строгая проверка IV ----
title("4. Строгая проверка IV")
for name, bad in (("15 байт", b"\x00" * 15), ("17 байт", b"\x00" * 17), ("пустой", b""),
                  ("str вместо bytes", "0123456789abcdef"), ("None", None)):
    check(f"IV: {name} -> отклонён",
          raises(cbc_encrypt, b"abc", key, bad) and raises(cbc_decrypt, cc, key, bad))
check("CBC: длина шифротекста не кратна 16 -> отклонён", raises(cbc_decrypt, cc[:-1], key, iv))
check("CBC: пустой шифротекст -> отклонён", raises(cbc_decrypt, b"", key, iv))
iv2 = bytes(range(200, 216))
check("разный IV -> разный шифротекст (тот же текст)", cbc_encrypt(msg, key, iv) != cbc_encrypt(msg, key, iv2))
check("одинаковый IV -> одинаковый шифротекст", cbc_encrypt(msg, key, iv) == cbc_encrypt(msg, key, iv))

# ---- 5. цепочка блоков ----
title("5. Цепочка блоков CBC")
p = bytes(range(65, 65 + 96))  # 96 Б = 6 блоков (+1 блок padding)
c = bytearray(cbc_encrypt(p, key, iv))
pb = blocks(p)


def report(label, dec):
    marks = []
    for i, blk in enumerate(pb):
        d = sum(a != b for a, b in zip(blk, dec[16 * i:16 * i + 16]))
        marks.append(f"{d:2d}" if d else " .")
    print(f"  {label:<34}| " + " ".join(marks))


print("  изменённых байт в каждом блоке открытого текста:")
print(f"  {'':<34}| " + " ".join(f"{i + 1:2d}" for i in range(len(pb))))
report("без искажений", cbc_decrypt(bytes(c), key, iv))
c[2 * 16 + 5] ^= 0x01  # переворот 1 бита в 3-м блоке шифротекста
dec = cbc_decrypt(bytes(c), key, iv)
report("1 бит испорчен в C3", dec)
d3 = sum(a != b for a, b in zip(pb[2], dec[32:48]))
x4 = [a ^ b for a, b in zip(pb[3], dec[48:64])]
check("P3 разрушен целиком (блок C3 испорчен)", d3 >= 12)
check("P4: испорчен ровно тот же 1 бит", x4[5] == 0x01 and sum(x4) == 1)
check("остальные блоки P не затронуты",
      all(dec[16 * i:16 * i + 16] == pb[i] for i in (0, 1, 4, 5)))
report("неверный IV", cbc_decrypt(cbc_encrypt(p, key, iv), key, iv2))
check("неверный IV портит только 1-й блок",
      cbc_decrypt(cbc_encrypt(p, key, iv), key, iv2)[16:] == p[16:])

# ---- 6. графический файл ----
title("6. ECB на графическом файле (BMP)")


def make_bmp(w=128, hgt=128):
    # простая картинка 24 bpp: белый фон, синий прямоугольник, красный круг, чёрная полоса
    rows = []
    for y in range(hgt):
        row = bytearray()
        for x in range(w):
            px = (255, 255, 255)
            if 10 <= x < 70 and 15 <= y < 60:
                px = (30, 60, 200)
            if (x - 85) ** 2 + (y - 80) ** 2 < 30 ** 2:
                px = (200, 40, 40)
            if abs((x - y) - 20) < 4:
                px = (0, 0, 0)
            row += bytes((px[2], px[1], px[0]))  # BMP хранит BGR
        rows.append(bytes(row))
    data = b"".join(reversed(rows))  # BMP: строки снизу вверх
    hdr = b"BM" + struct.pack("<IHHI", 54 + len(data), 0, 0, 54) + \
        struct.pack("<IiiHHIIiiII", 40, w, hgt, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    return hdr + data


src = open(sys.argv[1], "rb").read() if len(sys.argv) > 1 else make_bmp()
off = struct.unpack_from("<I", src, 10)[0]  # смещение пикселей: заголовок не шифруем, чтобы файл открывался
head, px = src[:off], src[off:]
# шифротекст обрезаем до длины пикселей (лишний блок padding отбрасываем)
e_px, c_px = ecb_encrypt(px, key)[:len(px)], cbc_encrypt(px, key, iv)[:len(px)]
os.makedirs("out", exist_ok=True)
for name, data in (("original", px), ("ecb", e_px), ("cbc", c_px)):
    open(f"out/{name}.bmp", "wb").write(head + data)
check("ECB: файл расшифровывается обратно", ecb_decrypt(ecb_encrypt(px, key), key) == px)
check("CBC: файл расшифровывается обратно", cbc_decrypt(cbc_encrypt(px, key, iv), key, iv) == px)
print(f"  пикселей: {len(px)} Б = {len(blocks(px))} блоков")
print(f"  уникальных блоков: оригинал {len(set(blocks(px)))}, ECB {len(set(blocks(e_px)))}, "
      f"CBC {len(set(blocks(c_px)))}")
print("  файлы: out/original.bmp  out/ecb.bmp  out/cbc.bmp")
