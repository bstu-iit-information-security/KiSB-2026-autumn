"""Демонстрация и эксперименты: лабораторная №3, вариант 4 (БелТ, ECB + OFB)."""
import os, random, struct
from belt import encrypt_block, decrypt_block
from modes import (pad, unpad, ecb_encrypt, ecb_decrypt,
                   ofb_crypt, ofb_keystream, xor_bytes)

KEY = bytes.fromhex("E9DEE72C8F0C0FA62DDB49F46F73964706075316ED247A3739CBA38303A98BF6")
IV = bytes.fromhex("000102030405060708090A0B0C0D0E0F")


def bits_diff(a, b):
    return sum(bin(x ^ y).count("1") for x, y in zip(a, b))


def bytes_diff(a, b):
    return sum(x != y for x, y in zip(a, b))


def hr(t):
    print("\n" + "=" * 70 + "\n" + t + "\n" + "=" * 70)


hr("1. Контрольные векторы СТБ 34.101.31")
X = bytes.fromhex("B194BAC80A08F53B366D008E584A5DE4")
Y = encrypt_block(X, KEY)
print("E_K(X) =", Y.hex().upper())
assert Y.hex().upper() == "69CCA1C93557C9E3D66BC3E0FA88FA6E"
assert decrypt_block(Y, KEY) == X
print("OK: совпадает со стандартом, D_K(E_K(X)) = X")

hr("2. Паддинг PKCS#7: длины 5, 15, 16, 17, 32 байта")
for n in (5, 15, 16, 17, 32):
    m = bytes(range(n))
    p = pad(m)
    c = ecb_encrypt(m, KEY)
    assert unpad(p) == m and ecb_decrypt(c, KEY) == m
    print(f"L={n:2d}: после pad {len(p):2d} байт (k={p[-1]:2d}), шифртекст {len(c):2d} байт, расшифровано верно")
for bad in (b"\x00" * 16, b"A" * 15 + b"\x11", b"A" * 14 + b"\x01\x02"):
    try:
        unpad(bad); print("ОШИБКА: невалидный паддинг принят")
    except ValueError as e:
        print("невалидный паддинг отвергнут:", e)

hr("3. Круговой тест ECB и OFB (в т.ч. длина не кратна 16)")
msg = "Лабораторная работа №3: БелТ, ECB + OFB".encode("utf-8")
print("длина сообщения:", len(msg))
c_ecb = ecb_encrypt(msg, KEY); c_ofb = ofb_crypt(msg, KEY, IV)
assert ecb_decrypt(c_ecb, KEY) == msg and ofb_crypt(c_ofb, KEY, IV) == msg
print("ECB: шифртекст", len(c_ecb), "байт (с паддингом) -> OK")
print("OFB: шифртекст", len(c_ofb), "байт (без паддинга, длина = длине открытого текста) -> OK")

hr("4. Паттерны: одинаковые блоки открытого текста")
pt = (b"ATTACK AT DAWN!!" * 4) + b"different block!"
ce = ecb_encrypt(pt, KEY, use_padding=False); co = ofb_crypt(pt, KEY, IV)
for name, c in (("ECB", ce), ("OFB", co)):
    blocks = [c[i:i + 16].hex()[:16] for i in range(0, len(c), 16)]
    print(name, blocks, "-> уникальных блоков:", len(set(blocks)), "из", len(blocks))

hr("5. OFB: гамма не зависит от открытого текста")
p1 = b"Secret message #1, first plaintext..."
p2 = b"Totally different 2nd plaintext data!"
n = min(len(p1), len(p2)); p1, p2 = p1[:n], p2[:n]
gamma = ofb_keystream(KEY, IV, n)
zeros_ct = ofb_crypt(bytes(n), KEY, IV)
print("гамма == OFB(нулевой текст):", gamma == zeros_ct)
print("гамма одинакова для обоих текстов:",
      xor_bytes(ofb_crypt(p1, KEY, IV), p1) == xor_bytes(ofb_crypt(p2, KEY, IV), p2) == gamma)
print("C1 xor C2 == P1 xor P2 (поэтому повтор IV с одним ключом недопустим):",
      xor_bytes(ofb_crypt(p1, KEY, IV), ofb_crypt(p2, KEY, IV)) == xor_bytes(p1, p2))
pre = ofb_keystream(KEY, IV, 64)           # гамма сгенерирована заранее
print("предвычисленная гамма даёт тот же шифртекст:",
      xor_bytes(p1, pre[:n]) == ofb_crypt(p1, KEY, IV))

hr("6. Ошибка передачи: 1 бит шифртекста испорчен (ECB vs OFB)")
random.seed(4)
text = (b"The quick brown fox jumps over the lazy dog. " * 4)[:96]   # 6 блоков
ce = bytearray(ecb_encrypt(text, KEY, use_padding=False))
co = bytearray(ofb_crypt(text, KEY, IV))
pos = 20                                   # байт 20 -> блок №2 (индекс 1)
ce[pos] ^= 0x01; co[pos] ^= 0x01
de = ecb_decrypt(bytes(ce), KEY, use_padding=False)
do = ofb_crypt(bytes(co), KEY, IV)
print(f"Испорчен 1 бит шифртекста в байте {pos} (блок {pos // 16 + 1} из {len(text) // 16})")
print(f"ECB: отличающихся бит открытого текста = {bits_diff(text, de):3d}, байт = {bytes_diff(text, de):2d}")
print(f"     по блокам (байт): {[bytes_diff(text[i:i+16], de[i:i+16]) for i in range(0, 96, 16)]}")
print(f"OFB: отличающихся бит открытого текста = {bits_diff(text, do):3d}, байт = {bytes_diff(text, do):2d}")
print(f"     по блокам (байт): {[bytes_diff(text[i:i+16], do[i:i+16]) for i in range(0, 96, 16)]}")
trials = 200; tot_e = tot_o = 0
for _ in range(trials):
    bit = random.randrange(len(text) * 8)
    ce2 = bytearray(ecb_encrypt(text, KEY, use_padding=False)); co2 = bytearray(ofb_crypt(text, KEY, IV))
    ce2[bit // 8] ^= 1 << (bit % 8); co2[bit // 8] ^= 1 << (bit % 8)
    tot_e += bits_diff(text, ecb_decrypt(bytes(ce2), KEY, use_padding=False))
    tot_o += bits_diff(text, ofb_crypt(bytes(co2), KEY, IV))
print(f"Среднее по {trials} случайным позициям: ECB ≈ {tot_e / trials:.1f} бит, OFB = {tot_o / trials:.1f} бит")

hr("7. Потеря байта при передаче (рассинхронизация)")
ce = ecb_encrypt(text, KEY, use_padding=False); co = ofb_crypt(text, KEY, IV)
ce_l = ce[:20] + ce[21:]; co_l = co[:20] + co[21:]
try:
    de = ecb_decrypt(ce_l, KEY, use_padding=False)
except ValueError as e:
    print("ECB: длина перестала быть кратной 16 ->", e)
do = ofb_crypt(co_l, KEY, IV)
ok = sum(1 for i in range(20) if do[i] == text[i])
print(f"OFB: первые 20 байт верны ({ok}/20), далее весь хвост: совпадений {sum(do[i] == text[i] for i in range(20, len(do)))} из {len(do) - 20}")

hr("8. Графический пример: BMP с паттерном (ECB vs OFB)")
W = H_ = 256
pix = bytearray()
for y in range(H_):
    for x in range(W):
        inside = (64 <= x < 192 and 64 <= y < 192) and not (96 <= x < 160 and 96 <= y < 160)
        pix += bytes((30, 30, 200)) if inside else bytes((240, 240, 240))
row = W * 3
header = (b"BM" + struct.pack("<IHHI", 54 + len(pix), 0, 0, 54) +
          struct.pack("<IiiHHIIiiII", 40, W, H_, 1, 24, 0, len(pix), 2835, 2835, 0, 0))
os.makedirs("out", exist_ok=True)
for name, data in (("original", bytes(pix)),
                   ("ecb", ecb_encrypt(bytes(pix), KEY, use_padding=False)[:len(pix)]),
                   ("ofb", ofb_crypt(bytes(pix), KEY, IV))):
    with open(f"out/{name}.bmp", "wb") as f:
        f.write(header + data)
print("пиксельная часть кратна 16:", len(pix) % 16 == 0)
print("записаны out/original.bmp, out/ecb.bmp, out/ofb.bmp")
print("\nВсе проверки пройдены.")
