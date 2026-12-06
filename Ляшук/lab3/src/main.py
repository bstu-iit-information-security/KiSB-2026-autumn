"""Лабораторная работа №3, вариант 8: БелТ, режимы ECB и OFB."""

from belt import encrypt_block, decrypt_block, BLOCK_SIZE

def pkcs7_pad(data: bytes, block_size: int = BLOCK_SIZE) -> bytes:
    count = block_size - (len(data) % block_size)
    return data + bytes([count]) * count

def pkcs7_unpad(data: bytes, block_size: int = BLOCK_SIZE) -> bytes:
    if not data or len(data) % block_size:
        raise ValueError("Некорректные данные с PKCS#7.")
    count = data[-1]
    if count < 1 or count > block_size or data[-count:] != bytes([count]) * count:
        raise ValueError("Неверное дополнение PKCS#7.")
    return data[:-count]

def ecb_encrypt(data: bytes, key: bytes) -> bytes:
    padded = pkcs7_pad(data)
    return b"".join(
        encrypt_block(padded[i:i+BLOCK_SIZE], key)
        for i in range(0, len(padded), BLOCK_SIZE)
    )

def ecb_decrypt(data: bytes, key: bytes) -> bytes:
    if not data or len(data) % BLOCK_SIZE:
        raise ValueError("Шифротекст ECB должен быть кратен 16 байтам.")
    raw = b"".join(
        decrypt_block(data[i:i+BLOCK_SIZE], key)
        for i in range(0, len(data), BLOCK_SIZE)
    )
    return pkcs7_unpad(raw)

def ofb_crypt(data: bytes, key: bytes, iv: bytes) -> bytes:
    if len(iv) != BLOCK_SIZE:
        raise ValueError("IV для OFB должен иметь длину 16 байт.")
    result = bytearray()
    state = iv
    for pos in range(0, len(data), BLOCK_SIZE):
        state = encrypt_block(state, key)
        chunk = data[pos:pos+BLOCK_SIZE]
        result.extend(x ^ y for x, y in zip(chunk, state))
    return bytes(result)

def flip_one_bit(data: bytes, byte_index: int = 0, bit_index: int = 0) -> bytes:
    if not data:
        raise ValueError("Нельзя изменить бит пустых данных.")
    if not 0 <= byte_index < len(data) or not 0 <= bit_index < 8:
        raise ValueError("Неверный номер байта или бита.")
    changed = bytearray(data)
    changed[byte_index] ^= 1 << bit_index
    return bytes(changed)

def count_changed_bits(a: bytes, b: bytes) -> int:
    return sum((x ^ y).bit_count() for x, y in zip(a, b))

def run_tests():
    print("=== Проверка блочного шифра ===")
    # Контрольный вектор из спецификации БелТ.
    test_plain = bytes([__import__("belt").SBOX[i] for i in range(16)])
    test_key = bytes([__import__("belt").SBOX[i] for i in range(128, 160)])
    expected = "69CCA1C93557C9E3D66BC3E0FA88FA6E"
    actual = encrypt_block(test_plain, test_key).hex().upper()
    print("Контрольный результат:", actual)
    print("Ожидаемый результат:  ", expected)
    print("Тест БелТ:", "OK" if actual == expected else "НЕ ПРОЙДЕН")
    print("Обратное преобразование:", "OK" if decrypt_block(encrypt_block(test_plain, test_key), test_key) == test_plain else "ОШИБКА")

    print("\n=== Проверка ECB и OFB ===")
    key = bytes.fromhex("00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCEDFE0F")
    iv = bytes.fromhex("0F0E0D0C0B0A09080706050403020100")
    samples = [
        b"Hello",
        b"1234567890ABCDEF",
        b"Text longer than one block!",
        "Лабораторная работа №3".encode("utf-8"),
    ]

    for sample in samples:
        encrypted = ecb_encrypt(sample, key)
        decrypted = ecb_decrypt(encrypted, key)
        ofb_encrypted = ofb_crypt(sample, key, iv)
        ofb_decrypted = ofb_crypt(ofb_encrypted, key, iv)
        print(f"Длина исходных данных: {len(sample)} байт")
        print("  ECB: ", "OK" if decrypted == sample else "ОШИБКА",
              "| длина шифротекста:", len(encrypted))
        print("  OFB: ", "OK" if ofb_decrypted == sample else "ОШИБКА",
              "| длина шифротекста:", len(ofb_encrypted))

    print("\n=== Изменение одного бита шифротекста ===")
    message = b"Example message for bit-change test."
    # ECB: меняем бит в первом блоке (не в последнем, чтобы не задеть padding).
    ecb_ct = ecb_encrypt(message, key)
    ecb_bad = flip_one_bit(ecb_ct, 0, 0)
    ecb_original = ecb_decrypt(ecb_ct, key)
    try:
        ecb_changed = ecb_decrypt(ecb_bad, key)
        print("ECB: изменилось бит открытого текста:",
              count_changed_bits(ecb_original, ecb_changed))
    except ValueError:
        print("ECB: повреждение привело к ошибке проверки PKCS#7.")

    ofb_ct = ofb_crypt(message, key, iv)
    ofb_bad = flip_one_bit(ofb_ct, 0, 0)
    ofb_original = ofb_crypt(ofb_ct, key, iv)
    ofb_changed = ofb_crypt(ofb_bad, key, iv)
    print("OFB: изменилось бит открытого текста:",
          count_changed_bits(ofb_original, ofb_changed))
    print("Для OFB ожидается ровно 1 изменённый бит.")

def main():
    print("Лабораторная работа №3 — вариант 8")
    print("Шифр: БелТ | режимы: ECB и OFB")
    text = input("\nВведите текст для шифрования: ")
    key_text = input("Введите ключ (32 байта в UTF-8) или нажмите Enter для тестового ключа: ")
    if key_text:
        key = key_text.encode("utf-8")
        if len(key) != 32:
            print("Ошибка: ключ после кодирования UTF-8 должен занимать ровно 32 байта.")
            return
    else:
        key = bytes.fromhex("00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCEDFE0F")

    iv = bytes.fromhex("0F0E0D0C0B0A09080706050403020100")
    data = text.encode("utf-8")

    ecb_ct = ecb_encrypt(data, key)
    ofb_ct = ofb_crypt(data, key, iv)

    print("\nРезультаты:")
    print("ECB (hex):", ecb_ct.hex().upper())
    print("ECB расшифровка:", ecb_decrypt(ecb_ct, key).decode("utf-8"))
    print("OFB (hex):", ofb_ct.hex().upper())
    print("OFB расшифровка:", ofb_crypt(ofb_ct, key, iv).decode("utf-8"))
    print("\nIV OFB:", iv.hex().upper())

if __name__ == "__main__":
    main()
    print()
    run_tests()
