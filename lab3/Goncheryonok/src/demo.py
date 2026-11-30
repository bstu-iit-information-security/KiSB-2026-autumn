import os
from belt import encrypt_block, decrypt_block
from modes import ecb_encrypt, ecb_decrypt, ctr_crypt

KEY = bytes.fromhex("E9DEE72C8F0C0FA62DDB49F46F739647"
                    "06075316ED247A3739CBA38303A98BF6")


def print_section(title):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


print_section("1. Проверка эталонного вектора БелТ (СТБ 34.101.31)")
pt = bytes.fromhex("B194BAC80A08F53B366D008E584A5DE4")
ct = bytes.fromhex("69CCA1C93557C9E3D66BC3E0FA88FA6E")
assert encrypt_block(pt, KEY) == ct
assert decrypt_block(ct, KEY) == pt
print(f"Открытый текст: {pt.hex()}")
print(f"Шифротекст:     {ct.hex()}  <-- OK!")

print_section("2. Проверка PKCS#7 (ECB)")
for msg in [b"Hello", b"Exactly16Bytes!!", b"A" * 20]:
    c = ecb_encrypt(msg, KEY)
    p = ecb_decrypt(c, KEY)
    assert p == msg
    print(f"Длина {len(msg):2d} -> Шифротекст {len(c):2d} байт (Паддинг добавлен) -> OK")

print_section("3. Демонстрация на графическом файле (BMP)")


def make_bmp(filename):
    width, height = 64, 64
    row_size = (width * 3 + 3) & (~3)
    data_size = row_size * height
    file_size = 54 + data_size

    header = b'BM' + file_size.to_bytes(4, 'little') + b'\x00\x00\x00\x00' + b'\x36\x00\x00\x00'
    header += b'\x28\x00\x00\x00' + width.to_bytes(4, 'little') + height.to_bytes(4, 'little')
    header += b'\x01\x00' + b'\x18\x00' + b'\x00\x00\x00\x00' + data_size.to_bytes(4, 'little')
    header += b'\x00' * 16

    pixel_data = bytearray()
    for y in range(height):
        for x in range(width):
            if (x - 32) ** 2 + (y - 32) ** 2 < 20 ** 2:
                pixel_data += b'\x00\x00\x00'
            else:
                pixel_data += b'\xFF\xFF\xFF'
        pixel_data += b'\x00' * (row_size - width * 3)

    with open(filename, 'wb') as f:
        f.write(header + pixel_data)


def save_bmp(filename, raw_data, width=64, height=64):
    row_size = (width * 3 + 3) & (~3)
    data_size = row_size * height
    file_size = 54 + data_size
    header = b'BM' + file_size.to_bytes(4, 'little') + b'\x00\x00\x00\x00' + b'\x36\x00\x00\x00'
    header += b'\x28\x00\x00\x00' + width.to_bytes(4, 'little') + height.to_bytes(4, 'little')
    header += b'\x01\x00' + b'\x18\x00' + b'\x00\x00\x00\x00' + data_size.to_bytes(4, 'little')
    header += b'\x00' * 16
    with open(filename, 'wb') as f:
        f.write(header + raw_data[:data_size])


make_bmp("original.bmp")
with open("original.bmp", "rb") as f:
    bmp_data = f.read()

ecb_data = ecb_encrypt(bmp_data, KEY)
nonce = os.urandom(16)
ctr_data = ctr_crypt(bmp_data, KEY, nonce)

save_bmp("encrypted_ecb.bmp", ecb_data)
save_bmp("encrypted_ctr.bmp", ctr_data)

print("Файлы созданы: original.bmp, encrypted_ecb.bmp, encrypted_ctr.bmp")
