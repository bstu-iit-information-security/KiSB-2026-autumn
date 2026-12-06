"""Known-answer and boundary checks for lab 3."""
from belt import H, decrypt_block, encrypt_block
from modes import ctr, ecb_decrypt, ecb_encrypt, pad, unpad

KEY = H[128:160]
COUNTER = bytes.fromhex("000000000000000000000000000000fe")


def rejects(operation, *args):
    try:
        operation(*args)
    except ValueError:
        return
    raise AssertionError("Ожидался отказ при неправильном вводе")


def main():
    expected = bytes.fromhex("69CCA1C93557C9E3D66BC3E0FA88FA6E"
                             "5F23102EF109710775017F73806DA9DC"
                             "46FB2ED2CE771F26DCB5E5D1569F9AB0")
    assert b"".join(encrypt_block(H[i:i+16], KEY) for i in range(0, 48, 16)) == expected
    assert b"".join(decrypt_block(expected[i:i+16], KEY) for i in range(0, 48, 16)) == H[:48]
    print("БелТ: три контрольных блока совпали с таблицей А.9 (в обе стороны)")
    print("Длина входа, байт | ECB, байт | CTR, байт")
    for data in (b"", b"short", bytes(16), bytes(17), "Батулин, АС 66".encode(), H):
        ecb = ecb_encrypt(data, KEY)
        stream = ctr(data, KEY, COUNTER)
        assert ecb_decrypt(ecb, KEY) == data and ctr(stream, KEY, COUNTER) == data
        assert len(ecb) == (len(data)//16+1)*16 and len(stream) == len(data)
        print(f"{len(data)} | {len(ecb)} | {len(stream)}")
    assert pad(bytes(16))[16:] == b"\x10" * 16
    rejects(unpad, b"")
    rejects(unpad, bytes(16))
    rejects(unpad, bytes(15) + b"\x02")
    rejects(ecb_decrypt, bytes(15), KEY)
    rejects(ctr, bytes(1), KEY, bytes(15))
    rejects(ctr, bytes(17), KEY, b"\xff" * 16)
    rejects(encrypt_block, bytes(15), KEY)
    rejects(encrypt_block, bytes(16), bytes(31))
    assert ctr(bytes(48), KEY, COUNTER) == b"".join(
        encrypt_block(n.to_bytes(16, "big"), KEY) for n in (254, 255, 256)
    )
    source = b"ABCD" * 64
    ecb = ecb_encrypt(source, KEY)[:-16]
    stream = ctr(source, KEY, COUNTER)
    distinct = lambda value: len({value[i:i+16] for i in range(0, len(value), 16)})
    assert distinct(ecb) == 1 and distinct(stream) == 16
    print("Перенос счётчика FE → FF → 0100, отклонение 8 неверных входов: OK")
    print(f"Повторяющийся вход, 16 блоков: ECB {distinct(ecb)} уникальный, CTR {distinct(stream)} уникальных")


if __name__ == "__main__":
    main()
