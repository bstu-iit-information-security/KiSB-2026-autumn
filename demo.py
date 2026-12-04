"""Проверки и воспроизводимые по входным данным опыты лабораторной №3."""

import argparse
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from statistics import median
from time import perf_counter

from belt import BLOCK_SIZE, decrypt_block, encrypt_block
from modes import ctr_transform, ecb_decrypt, ecb_encrypt, pad, unpad

KEY = bytes.fromhex(
    "E9DEE72C8F0C0FA62DDB49F46F739647"
    "06075316ED247A3739CBA38303A98BF6"
)
INITIAL = bytes.fromhex("00112233445566778899AABBCCDDEEFF")


def check():
    pt = bytes.fromhex("B194BAC80A08F53B366D008E584A5DE4")
    ct = bytes.fromhex("69CCA1C93557C9E3D66BC3E0FA88FA6E")
    assert encrypt_block(pt, KEY) == ct
    assert decrypt_block(ct, KEY) == pt
    assert decrypt_block(
        bytes.fromhex("E12BDC1AE28257EC703FCCF095EE8DF1"),
        bytes.fromhex("92BD9B1CE5D141015445FBC95E4D0EF2682080AA227D642F2687F93490405511"),
    ) == bytes.fromhex("0DC5300600CAB840B38448E5E993F421")
    print("БелТ: контрольные примеры A.1 и A.4 пройдены.")

    print("\nОткрытый текст | байт | PKCS#7 (hex) | ECB, байт | CTR, байт")
    for data in (b"", b"Hello", b"1234567890ABCDEF", "Привет, БелТ!".encode("utf-8")):
        padded = pad(data)
        ecb = ecb_encrypt(data, KEY)
        ctr = ctr_transform(data, KEY, INITIAL)
        assert ecb_decrypt(ecb, KEY) == data
        assert ctr_transform(ctr, KEY, INITIAL) == data
        print(f"{data.decode('utf-8')!r} | {len(data)} | "
              f"{padded[len(data):].hex(' ')} | {len(ecb)} | {len(ctr)}")

    for invalid in (b"", b"abc", bytes(16), b"A" * 14 + b"\x01\x02"):
        try:
            unpad(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("Некорректный PKCS#7 принят")

    # FF + 1 должно перенести единицу в предыдущий байт счётчика.
    expected = encrypt_block(INITIAL, KEY) + encrypt_block(
        bytes.fromhex("00112233445566778899AABBCCDDEF00"), KEY
    )
    assert ctr_transform(bytes(32), KEY, INITIAL) == expected
    try:
        ctr_transform(bytes(17), KEY, b"\xff" * 16)
    except ValueError:
        pass
    else:
        raise AssertionError("Переполнение CTR принято")

    pattern = b"0123456789ABCDEF" * 32
    ecb = ecb_encrypt(pattern, KEY)
    ctr = ctr_transform(pattern, KEY, INITIAL)
    for name, data in (("ECB", ecb), ("CTR", ctr)):
        comparable = data[:len(pattern)]  # У ECB пропускаем отдельный блок паддинга.
        blocks = Counter(
            comparable[i:i + BLOCK_SIZE] for i in range(0, len(comparable), BLOCK_SIZE)
        )
        print(f"{name}: различных блоков {len(blocks)} из 32, "
              f"максимальная частота {max(blocks.values())}.")
        print("Первые три блока:", " ".join(
            comparable[i:i + BLOCK_SIZE].hex() for i in range(0, 48, BLOCK_SIZE)
        ))


def benchmark(workers, repeats):
    print(f"\nПроцессоров доступно: {os.process_cpu_count()}, процессов CTR: {workers}.")
    print("Данные | ECB, мс | CTR последовательно, мс | CTR параллельно, мс | ускорение CTR")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        # Время штатного запуска пула исключено, передача чанков включена.
        warmup = bytes(64 * 1024)
        ctr_transform(warmup, KEY, INITIAL, executor=pool, blocks_per_chunk=64)
        for kib in (4, 64, 512):
            # Последний блок неполный, что одновременно проверяет границу чанков.
            data = (bytes(range(256)) * (kib * 4))[:-3]
            timings = [[], [], []]
            for trial in range(repeats):
                operations = (
                    lambda: ecb_encrypt(data, KEY),
                    lambda: ctr_transform(data, KEY, INITIAL),
                    lambda: ctr_transform(data, KEY, INITIAL, executor=pool, blocks_per_chunk=64),
                )
                outputs = [None, None, None]
                for index in ((trial + delta) % 3 for delta in range(3)):
                    start = perf_counter()
                    outputs[index] = operations[index]()
                    timings[index].append((perf_counter() - start) * 1000)
                assert outputs[1] == outputs[2]
            assert ctr_transform(outputs[2], KEY, INITIAL, executor=pool, blocks_per_chunk=64) == data
            ecb, ctr, parallel = map(median, timings)
            print(f"{len(data):,} байт | {ecb:.2f} | {ctr:.2f} | "
                  f"{parallel:.2f} | {ctr / parallel:.2f}×")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=min(4, os.process_cpu_count() or 1))
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.workers < 1 or args.repeats < 1:
        parser.error("workers и repeats должны быть положительными")
    check()
    benchmark(args.workers, args.repeats)


if __name__ == "__main__":
    main()
