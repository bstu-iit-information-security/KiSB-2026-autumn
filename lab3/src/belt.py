"""128-bit block primitive from STB 34.101.31 (256-bit key)."""
from struct import pack, unpack

H = bytes.fromhex("""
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
MASK = (1 << 32) - 1
BLOCK_SIZE = 16


def g(value, shift):
    substituted = int.from_bytes((value & MASK).to_bytes(4, "little").translate(H), "little")
    return ((substituted << shift) | (substituted >> (32 - shift))) & MASK


class Belt:
    def __init__(self, key):
        if len(key) != 32:
            raise ValueError("Ключ БелТ должен занимать 32 байта")
        self.subkeys = unpack("<8I", key) * 7

    def encrypt_block(self, block):
        if len(block) != BLOCK_SIZE:
            raise ValueError("Блок должен занимать 16 байт")
        a, b, c, d = unpack("<4I", block)
        for i in range(8):
            k1, k2, k3, k4, k5, k6, k7 = self.subkeys[7*i:7*i+7]
            b ^= g(a + k1, 5)
            c ^= g(d + k2, 21)
            a = (a - g(b + k3, 13)) & MASK
            e = g(b + c + k4, 21) ^ (i + 1)
            b = (b + e) & MASK
            c = (c - e) & MASK
            d = (d + g(c + k5, 13)) & MASK
            b ^= g(a + k6, 21)
            c ^= g(d + k7, 5)
            a, b, c, d = b, d, a, c
        return pack("<4I", b, d, a, c)

    def decrypt_block(self, block):
        if len(block) != BLOCK_SIZE:
            raise ValueError("Блок должен занимать 16 байт")
        b, d, a, c = unpack("<4I", block)
        for i in reversed(range(8)):
            k1, k2, k3, k4, k5, k6, k7 = self.subkeys[7*i:7*i+7]
            b, d, a, c = a, b, c, d
            c ^= g(d + k7, 5)
            b ^= g(a + k6, 21)
            d = (d - g(c + k5, 13)) & MASK
            e = g(b + c + k4, 21) ^ (i + 1)
            c = (c + e) & MASK
            b = (b - e) & MASK
            a = (a + g(b + k3, 13)) & MASK
            c ^= g(d + k2, 21)
            b ^= g(a + k1, 5)
        return pack("<4I", a, b, c, d)


def encrypt_block(pt_block, key):
    return Belt(key).encrypt_block(pt_block)


def decrypt_block(ct_block, key):
    return Belt(key).decrypt_block(ct_block)
