"""Лабораторная №3, вариант 5. AES-128, ECB, CBC, PKCS#7."""
import argparse
import hmac
import secrets
from collections import Counter

BLOCK = 16


def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def xtime(x):
    return ((x << 1) ^ (0x1B if x & 128 else 0)) & 255


def mul(a, b):
    result = 0
    while b:
        if b & 1:
            result ^= a
        a, b = xtime(a), b >> 1
    return result


def sbox_value(x):
    # Обратный элемент x^254 в GF(2^8), затем аффинное преобразование.
    y, a, power = 1, x, 254
    while power:
        if power & 1:
            y = mul(y, a)
        a, power = mul(a, a), power >> 1
    result = y ^ 0x63
    for i in range(1, 5):
        result ^= ((y << i) | (y >> (8 - i))) & 255
    return result


S = tuple(sbox_value(x) for x in range(256))
INV = tuple(S.index(x) for x in range(256))


# Модуль 1. Базовый блочный шифр.
class AES128:
    def __init__(self, key):
        if len(key) != BLOCK:
            raise ValueError('Ключ должен содержать 16 байт')
        words = [key[i:i+4] for i in range(0, BLOCK, 4)]
        rc = 1
        for i in range(4, 44):
            t = words[-1]
            if i % 4 == 0:
                t = bytes(S[x] for x in t[1:] + t[:1])
                t = xor(t, bytes([rc, 0, 0, 0]))
                rc = xtime(rc)
            words.append(xor(words[i-4], t))
        self.keys = [b''.join(words[i:i+4]) for i in range(0, 44, 4)]

    @staticmethod
    def shift(s, inverse=False):
        direction = -1 if inverse else 1
        return bytes(s[4*((c + direction*r) % 4) + r]
                     for c in range(4) for r in range(4))

    @staticmethod
    def mix(s, inverse=False):
        row = (14, 11, 13, 9) if inverse else (2, 3, 1, 1)
        out = bytearray()
        for c in range(0, BLOCK, 4):
            for r in range(4):
                v = 0
                for j in range(4):
                    v ^= mul(s[c+j], row[(j-r) % 4])
                out.append(v)
        return bytes(out)

    def encrypt_block(self, block):
        if len(block) != BLOCK:
            raise ValueError('Размер блока должен быть 16 байт')
        s = xor(block, self.keys[0])
        for r in range(1, 11):
            s = self.shift(bytes(S[x] for x in s))
            if r != 10:
                s = self.mix(s)
            s = xor(s, self.keys[r])
        return s

    def decrypt_block(self, block):
        if len(block) != BLOCK:
            raise ValueError('Размер блока должен быть 16 байт')
        s = xor(block, self.keys[10])
        for r in range(9, -1, -1):
            s = bytes(INV[x] for x in self.shift(s, True))
            s = xor(s, self.keys[r])
            if r != 0:
                s = self.mix(s, True)
        return s


def encrypt_block(pt_block, key):
    return AES128(key).encrypt_block(pt_block)


def decrypt_block(ct_block, key):
    return AES128(key).decrypt_block(ct_block)


# Модуль 2. Режимы и дополнение PKCS#7.
def pad(data):
    k = BLOCK - len(data) % BLOCK
    return data + bytes([k]) * k


def unpad(data):
    if not data or len(data) % BLOCK:
        raise ValueError('Ошибка расшифрования')
    k = data[-1]
    bad = int(not 1 <= k <= BLOCK)
    # Проверяем все 16 байт; нет раннего выхода при несовпадении.
    for i in range(1, BLOCK + 1):
        bad |= int(i <= k) * (data[-i] ^ k)
    if bad:
        raise ValueError('Ошибка расшифрования')
    return data[:-k]


def _encrypt(data, key, iv=None):
    aes = AES128(key)
    if iv is not None and len(iv) != BLOCK:
        raise ValueError('IV должен содержать 16 байт')
    out, prev = [], iv
    data = pad(data)
    for i in range(0, len(data), BLOCK):
        block = data[i:i+BLOCK]
        c = aes.encrypt_block(block if iv is None else xor(block, prev))
        out.append(c)
        prev = c
    return b''.join(out)


def _decrypt(data, key, iv=None):
    if not data or len(data) % BLOCK or (iv is not None and len(iv) != BLOCK):
        raise ValueError('Ошибка расшифрования')
    aes, out, prev = AES128(key), [], iv
    for i in range(0, len(data), BLOCK):
        c = data[i:i+BLOCK]
        block = aes.decrypt_block(c)
        out.append(block if iv is None else xor(block, prev))
        prev = c
    return unpad(b''.join(out))


def ecb_encrypt(data, key):
    return _encrypt(data, key)


def ecb_decrypt(data, key):
    return _decrypt(data, key)


def cbc_encrypt(data, key, iv):
    if iv is None:
        raise ValueError('Для CBC необходим IV')
    return _encrypt(data, key, iv)


def cbc_decrypt(data, key, iv):
    # Учебная низкоуровневая функция, не сетевой интерфейс.
    if iv is None:
        raise ValueError('Ошибка расшифрования')
    return _decrypt(data, key, iv)


# Защита: Encrypt-then-MAC. Отдельный ключ HMAC, случайный IV.
def seal(data, key, mac_key):
    if len(mac_key) < 32:
        raise ValueError('Ключ HMAC: не менее 32 байт')
    iv = secrets.token_bytes(BLOCK)
    body = iv + cbc_encrypt(data, key, iv)
    return body + hmac.digest(mac_key, body, 'sha256')


def open_sealed(packet, key, mac_key):
    error = 'Ошибка расшифрования'
    if len(mac_key) < 32 or len(packet) < 64:
        raise ValueError(error)
    body, tag = packet[:-32], packet[-32:]
    if not hmac.compare_digest(hmac.digest(mac_key, body, 'sha256'), tag):
        raise ValueError(error)
    # До проверки MAC ни AES, ни снятие дополнения не вызываются.
    return cbc_decrypt(body[16:], key, body[:16])


def expect_error(fn):
    try:
        fn()
    except ValueError as e:
        assert str(e) == 'Ошибка расшифрования'
        return
    raise AssertionError('Ожидалась ошибка расшифрования')


def main():
    parser = argparse.ArgumentParser(description='Лабораторная №3, вариант 5')
    parser.add_argument('--text', default='Кацевич А. Ю. — лабораторная №3')
    args = parser.parse_args()
    key = bytes.fromhex('000102030405060708090a0b0c0d0e0f')
    iv = bytes(range(16, 32))  # фиксирован только для воспроизводимого теста
    mac_key = secrets.token_bytes(32)
    print('Лабораторная работа №3. Вариант 5. AES-128, ECB и CBC')
    pt = bytes.fromhex('00112233445566778899aabbccddeeff')
    ct = encrypt_block(pt, key)
    assert ct.hex() == '69c4e0d86a7b0430d8cdb78070b4c55a'
    assert decrypt_block(ct, key) == pt
    print('Контрольный вектор AES:', ct.hex(), 'OK')
    # Контрольный вектор CBC (первые два блока без дополнения).
    k = bytes.fromhex('2b7e151628aed2a6abf7158809cf4f3c')
    v = bytes.fromhex('000102030405060708090a0b0c0d0e0f')
    p = bytes.fromhex('6bc1bee22e409f96e93d7e117393172a'
                      'ae2d8a571e03ac9c9eb76fac45af8e51')
    c = cbc_encrypt(p, k, v)
    assert c[:32].hex() == ('7649abac8119b246cee98e9b12e9197d'
                            '5086cb9b507219ee95db113a917678b2')
    print('Контрольный вектор CBC: OK')
    print('\nPKCS#7: длина | добавлено | шифротекст ECB/CBC | проверка')
    for n in (0, 5, 16, 17, 32, 47):
        data = bytes(range(n))
        e, c = ecb_encrypt(data, key), cbc_encrypt(data, key, iv)
        assert ecb_decrypt(e, key) == cbc_decrypt(c, key, iv) == data
        print(f'{n:3} | {len(pad(data))-n:2} | {len(e):3}/{len(c):3} | OK')
    message = args.text.encode('utf-8')
    for name, cipher, plain in (
        ('ECB', ecb_encrypt(message, key), ecb_decrypt(ecb_encrypt(message, key), key)),
        ('CBC', cbc_encrypt(message, key, iv), cbc_decrypt(cbc_encrypt(message, key, iv), key, iv))):
        assert plain == message
        print(f'\n{name}: {cipher.hex()}')
        print('Расшифровано:', plain.decode('utf-8'))
    print('\nПовторяющиеся блоки (без учёта блока дополнения):')
    pattern = b'A' * 16 * 8 + b'B' * 16 * 8
    for name, cipher in (('ECB', ecb_encrypt(pattern, key)),
                         ('CBC', cbc_encrypt(pattern, key, iv))):
        blocks = [cipher[i:i+16] for i in range(0, len(pattern), 16)]
        counts = Counter(blocks)
        print(f'{name}: {len(blocks)} блоков, уникальных {len(counts)}, '
              f'максимальный повтор {max(counts.values())}')
    # Тесты корректного и ошибочного дополнения.
    for n in range(65):
        data = bytes(range(n))
        assert unpad(pad(data)) == data
    for data in (b'', b'abc', b'A'*15+b'\x00', b'A'*15+b'\x11',
                 b'A'*14+b'\x03\x02'):
        expect_error(lambda: unpad(data))
    packet = seal(message, key, mac_key)
    assert open_sealed(packet, key, mac_key) == message
    for i in (0, 16, len(packet)-33, len(packet)-1):
        damaged = bytearray(packet)
        damaged[i] ^= 1
        expect_error(lambda: open_sealed(bytes(damaged), key, mac_key))
    expect_error(lambda: open_sealed(packet[:-1], key, mac_key))
    expect_error(lambda: open_sealed(packet, key, b'X'*32))
    print('\nЗащита от Padding Oracle:')
    print('65 корректных дополнений и 5 некорректных: OK')
    print('CBC + HMAC: исходное сообщение восстановлено')
    print('4 изменения пакета, усечение, неверный MAC-ключ: отклонены')
    print('Все проверки пройдены.')


if __name__ == '__main__':
    main()
