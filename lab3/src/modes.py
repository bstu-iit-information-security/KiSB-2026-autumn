"""ECB + PKCS#7 and a 128-bit counter mode."""
from belt import Belt, BLOCK_SIZE


def pad(data):
    count = BLOCK_SIZE - len(data) % BLOCK_SIZE
    return data + bytes([count]) * count


def unpad(data):
    if not data or len(data) % BLOCK_SIZE:
        raise ValueError("Некорректная длина данных PKCS#7")
    count = data[-1]
    if not 1 <= count <= BLOCK_SIZE or data[-count:] != bytes([count]) * count:
        raise ValueError("Некорректное дополнение PKCS#7")
    return data[:-count]


def blocks(data):
    for offset in range(0, len(data), BLOCK_SIZE):
        yield data[offset:offset + BLOCK_SIZE]


def ecb_encrypt(data, key):
    cipher = Belt(key)
    return b"".join(cipher.encrypt_block(block) for block in blocks(pad(data)))


def ecb_decrypt(data, key):
    if not data or len(data) % BLOCK_SIZE:
        raise ValueError("Шифротекст ECB должен содержать целые блоки")
    cipher = Belt(key)
    return unpad(b"".join(cipher.decrypt_block(block) for block in blocks(data)))


def ctr(data, key, initial_counter):
    if len(initial_counter) != BLOCK_SIZE:
        raise ValueError("Начальное значение счётчика должно занимать 16 байт")
    cipher = Belt(key)
    number = int.from_bytes(initial_counter, "big")
    count = (len(data) + BLOCK_SIZE - 1) // BLOCK_SIZE
    if number + count > 1 << 128:
        raise ValueError("Диапазон 128-битного счётчика исчерпан")
    output = bytearray()
    for offset, block in enumerate(blocks(data)):
        stream = cipher.encrypt_block((number + offset).to_bytes(BLOCK_SIZE, "big"))
        output.extend(a ^ b for a, b in zip(block, stream))
    return bytes(output)
