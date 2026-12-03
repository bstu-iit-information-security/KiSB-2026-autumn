# lab3/main.py
import os
from belt import encrypt_block, decrypt_block
from modes import encrypt_ecb, decrypt_ecb, encrypt_ofb, decrypt_ofb, pad_pkcs7

KEY = os.urandom(32) # 256-битный ключ
IV = os.urandom(16)

def test_belt():
    print("--- 1. Тест базового блока БелТ ---")
    pt = b"Hello, World! 16" # Ровно 16 байт
    ct = encrypt_block(pt, KEY)
    dec = decrypt_block(ct, KEY)
    print(f"Открытый текст: {pt}")
    print(f"Шифротекст (hex): {ct.hex()}")
    print(f"Расшифровано:   {dec}")
    assert pt == dec, "Ошибка базового блока!"
    print("Базовый блок работает корректно.\n")

def test_padding():
    print("--- 2. Тест паддинга PKCS#7 ---")
    for text in [b"12345", b"1234567890123456", b"12345678901234567890"]:
        padded = pad_pkcs7(text)
        print(f"Исходная длина: {len(text)}, после паддинга: {len(padded)}")
        assert len(padded) % 16 == 0
    print("Паддинг работает корректно.\n")

def test_modes():
    print("--- 3. Тест режимов ECB и OFB ---")
    message = b"Smarthome data: temp=25.5, hum=60" * 2
    
    # ECB
    ct_ecb = encrypt_ecb(message, KEY)
    dec_ecb = decrypt_ecb(ct_ecb, KEY)
    print(f"ECB: Успешно: {message == dec_ecb}")
    assert message == dec_ecb
    
    # OFB
    ct_ofb, iv_used = encrypt_ofb(message, KEY, IV)
    dec_ofb = decrypt_ofb(ct_ofb, KEY, iv_used)
    print(f"OFB: Успешно: {message == dec_ofb}\n")
    assert message == dec_ofb

def demo_ecb_weakness():
    print("--- 4. Демонстрация уязвимости ECB и генерации гаммы OFB ---")
    block1 = b"REPEATED_BLOCK1_"
    block2 = b"ANOTHER_BLOCK_22"
    message = block1 + block2 + block1 + block1
    
    ct_ecb = encrypt_ecb(message, KEY)
    ct_ofb, _ = encrypt_ofb(message, KEY, IV)
    
    print("Исходный текст разбит на блоки. В нем есть повторяющийся блок (блок 1 повторяется).")
    print(f"ECB первые 3 блока: {ct_ecb[:48].hex()}")
    print(f"OFB первые 3 блока: {ct_ofb[:48].hex()}")
    print("Заметили, что в ECB 1-й и 3-й блоки одинаковые? Это утечка паттернов.")
    print("В OFB гамма (псевдослучайная последовательность) разная, поэтому блоки уникальны.\n")

if __name__ == "__main__":
    test_belt()
    test_padding()
    test_modes()
    demo_ecb_weakness()