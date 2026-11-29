"""СТБ 34.101.31, блочное преобразование с 256-битным ключом."""

from struct import Struct

BLOCK_SIZE = 16
KEY_SIZE = 32
_WORD_MASK = 0xFFFFFFFF
_BLOCK = Struct("<4I")
_KEY = Struct("<8I")

# Таблица H из СТБ 34.101.31, по возрастанию индекса от 00 до FF.
_H = bytes.fromhex("""
B194BAC80A08F53B366D008E584A5DE4
8504FA9D1BB6C7AC252E72C202FDCE0D
5BE3D61217B96181FE6786AD716B890B
5CB0C0FF33C356B835C405AED8E07F99
E12BDC1AE28257EC703FCCF095EE8DF1
C1AB76389FE678CAF7C6F860D5BB9C4F
F33C657B637C306ADD4EA7799EB23D31
3E98B56E27D3BCCF591E181F4C5AB793
E9DEE72C8F0C0FA62DDB49F46F739647
06075316ED247A3739CBA38303A98BF6
92BD9B1CE5D141015445FBC95E4D0EF2
682080AA227D642F2687F93490405511
BE32971343FC9A48A02A885F194B09A1
7ECDA4D01544AF8CA58450BF66D2E88A
A2D7465242A8DFB36974C551EB232921
D4EFD9B43A622875911410EA776CDA1D
""")


def _g(value, shift):
    value &= _WORD_MASK
    substituted = (
        _H[value & 0xFF]
        | (_H[(value >> 8) & 0xFF] << 8)
        | (_H[(value >> 16) & 0xFF] << 16)
        | (_H[value >> 24] << 24)
    )
    return ((substituted << shift) | (substituted >> (32 - shift))) & _WORD_MASK


class Belt:
    """Переиспользует развёрнутый ключ при обработке нескольких блоков."""

    def __init__(self, key: bytes):
        if len(key) != KEY_SIZE:
            raise ValueError("Ключ БелТ должен содержать 32 байта")
        words = _KEY.unpack(key)
        self._subkeys = words * 7

    def encrypt_block(self, pt_block: bytes) -> bytes:
        if len(pt_block) != BLOCK_SIZE:
            raise ValueError("Блок БелТ должен содержать 16 байт")
        a, b, c, d = _BLOCK.unpack(pt_block)
        for number in range(1, 9):
            offset = (number - 1) * 7
            k1, k2, k3, k4, k5, k6, k7 = self._subkeys[offset:offset + 7]
            b ^= _g(a + k1, 5)
            c ^= _g(d + k2, 21)
            a = (a - _g(b + k3, 13)) & _WORD_MASK
            e = _g(b + c + k4, 21) ^ number
            b = (b + e) & _WORD_MASK
            c = (c - e) & _WORD_MASK
            d = (d + _g(c + k5, 13)) & _WORD_MASK
            b ^= _g(a + k6, 21)
            c ^= _g(d + k7, 5)
            a, b, c, d = b, d, a, c
        return _BLOCK.pack(b, d, a, c)

    def decrypt_block(self, ct_block: bytes) -> bytes:
        if len(ct_block) != BLOCK_SIZE:
            raise ValueError("Блок БелТ должен содержать 16 байт")
        b, d, a, c = _BLOCK.unpack(ct_block)
        for number in range(8, 0, -1):
            offset = (number - 1) * 7
            k1, k2, k3, k4, k5, k6, k7 = self._subkeys[offset:offset + 7]
            b, d, a, c = a, b, c, d
            c ^= _g(d + k7, 5)
            b ^= _g(a + k6, 21)
            d = (d - _g(c + k5, 13)) & _WORD_MASK
            # Сумма b + c сохранилась при прибавлении и вычитании e.
            e = _g(b + c + k4, 21) ^ number
            b = (b - e) & _WORD_MASK
            c = (c + e) & _WORD_MASK
            a = (a + _g(b + k3, 13)) & _WORD_MASK
            c ^= _g(d + k2, 21)
            b ^= _g(a + k1, 5)
        return _BLOCK.pack(a, b, c, d)


def encrypt_block(pt_block: bytes, key: bytes) -> bytes:
    return Belt(key).encrypt_block(pt_block)


def decrypt_block(ct_block: bytes, key: bytes) -> bytes:
    return Belt(key).decrypt_block(ct_block)
