"""ECB с PKCS#7 и классический CTR поверх блочного преобразования БелТ."""

from belt import BLOCK_SIZE, Belt


def pad(data: bytes) -> bytes:
    size = BLOCK_SIZE - len(data) % BLOCK_SIZE
    return data + bytes([size]) * size


def unpad(data: bytes) -> bytes:
    if not data or len(data) % BLOCK_SIZE:
        raise ValueError("Некорректное дополнение PKCS#7")
    size = data[-1]
    if not 1 <= size <= BLOCK_SIZE or data[-size:] != bytes([size]) * size:
        raise ValueError("Некорректное дополнение PKCS#7")
    return data[:-size]


def ecb_encrypt(data: bytes, key: bytes) -> bytes:
    cipher = Belt(key)
    padded = pad(data)
    return b"".join(
        cipher.encrypt_block(padded[offset:offset + BLOCK_SIZE])
        for offset in range(0, len(padded), BLOCK_SIZE)
    )


def ecb_decrypt(data: bytes, key: bytes) -> bytes:
    if not data or len(data) % BLOCK_SIZE:
        raise ValueError("Длина шифротекста ECB должна быть положительной и кратной 16")
    cipher = Belt(key)
    plaintext = b"".join(
        cipher.decrypt_block(data[offset:offset + BLOCK_SIZE])
        for offset in range(0, len(data), BLOCK_SIZE)
    )
    return unpad(plaintext)


def _ctr_chunk(data: bytes, cipher: Belt, start: int) -> bytes:
    output = bytearray(len(data))
    for index, offset in enumerate(range(0, len(data), BLOCK_SIZE)):
        block = data[offset:offset + BLOCK_SIZE]
        counter = (start + index).to_bytes(BLOCK_SIZE, "big")
        gamma = cipher.encrypt_block(counter)
        output[offset:offset + len(block)] = bytes(a ^ b for a, b in zip(block, gamma))
    return bytes(output)


def ctr_transform(data: bytes, key: bytes, initial_counter: bytes, *, executor=None,
                  blocks_per_chunk: int = 256) -> bytes:
    """Зашифровывает и расшифровывает. Executor обрабатывает независимые части."""
    if len(initial_counter) != BLOCK_SIZE:
        raise ValueError("Начальный счётчик CTR должен содержать 16 байт")
    if blocks_per_chunk < 1:
        raise ValueError("Число блоков в части должно быть положительным")
    start = int.from_bytes(initial_counter, "big")
    blocks = (len(data) + BLOCK_SIZE - 1) // BLOCK_SIZE
    if start + blocks > 1 << (8 * BLOCK_SIZE):
        raise ValueError("Переполнение счётчика CTR")
    cipher = Belt(key)
    if executor is None or blocks <= blocks_per_chunk:
        return _ctr_chunk(data, cipher, start)

    chunk_size = blocks_per_chunk * BLOCK_SIZE
    chunks = [
        executor.submit(
            _ctr_chunk, data[offset:offset + chunk_size], cipher,
            start + offset // BLOCK_SIZE,
        )
        for offset in range(0, len(data), chunk_size)
    ]
    return b"".join(chunk.result() for chunk in chunks)
