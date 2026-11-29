import sys
import io

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from belt import encrypt_block, decrypt_block
from modes import ecb_encrypt, ecb_decrypt, ofb_encrypt, ofb_decrypt

KEY = bytes(range(32))
IV  = bytes(range(16, 32))

def flip_bit(b, pos):
    ba = bytearray(b); ba[pos // 8] ^= 1 << (pos % 8); return bytes(ba)

if __name__ == "__main__":
    print("1. Проверка блочного шифра БелТ")
    pt = bytes(range(16))
    ct = encrypt_block(pt, KEY)
    print(f"   Открытый текст: {pt.hex()}")
    print(f"   Шифротекст:     {ct.hex()}")
    print(f"   Расшифровка:    {decrypt_block(ct, KEY).hex()}\n")

    print("2. Сравнение ECB и OFB на паттернах")
    msg = b"A"*16 + b"B"*16 + b"A"*16
    ct_ecb = ecb_encrypt(msg, KEY)
    ct_ofb = ofb_encrypt(msg, KEY, IV)
    print(f"   ECB блоки 0 и 2 совпадают: {ct_ecb[0:16] == ct_ecb[32:48]}")
    print(f"   OFB блоки 0 и 2 совпадают: {ct_ofb[0:16] == ct_ofb[32:48]}\n")

    print("3. Сравнение распространения ошибки (порча 1 бита)")
    msg = b"0123456789ABCDEF" * 3
    bad_ecb = flip_bit(ecb_encrypt(msg, KEY), 16 * 8 + 1)
    bad_ofb = flip_bit(ofb_encrypt(msg, KEY, IV), 16 * 8 + 1)
    
    diff_ecb = sum(1 for a, b in zip(ecb_decrypt(bad_ecb, KEY), msg) if a != b)
    diff_ofb = sum(1 for a, b in zip(ofb_decrypt(bad_ofb, KEY, IV), msg) if a != b)
    print(f"   ECB: повреждено байт: {diff_ecb}")
    print(f"   OFB: повреждено байт: {diff_ofb}")