"""Шифр БелТ (СТБ 34.101.31)."""

H = bytes.fromhex("".join([
    "B194BAC80A08F53B366D008E584A5DE4",
    "8504FA9D1BB6C7AC252E72C202FDCE0D",
    "5BE3D61217B96181FE6786AD716B890B",
    "5CB0C0FF33C356B835C405AED8E07F99",
    "E12BDC1AE28257EC703FCCF095EE8DF1",
    "C1AB76389FE678CAF7C6F860D5BB9C4F",
    "F33C657B637C306ADD4EA7799EB23D31",
    "3E98B56E27D3BCCF591E181F4C5AB793",
    "E9DEE72C8F0C0FA62DDB49F46F739647",
    "06075316ED247A3739CBA38303A98BF6",
    "92BD9B1CE5D141015445FBC95E4D0EF2",
    "682080AA227D642F2687F93490405511",
    "BE32971343FC9A48A02A885F194B09A1",
    "7ECDA4D01544AF8CA58450BF66D2E88A",
    "A2D7465242A8DFB36974C551EB232921",
    "D4EFD9B43A622875911410EA776CDA1D",
]))

MASK = 0xFFFFFFFF
BLOCK_SIZE = 16
KEY_SIZE = 32


def _rotl(x, r):
    return ((x << r) | (x >> (32 - r))) & MASK


def _g(r, u):
    # замена байтов через H и сдвиг влево на r бит
    t = (H[u & 0xFF]
         | H[(u >> 8) & 0xFF] << 8
         | H[(u >> 16) & 0xFF] << 16
         | H[(u >> 24) & 0xFF] << 24)
    return _rotl(t, r)


def _words(data):
    return [int.from_bytes(data[i:i + 4], "little") for i in range(0, len(data), 4)]


def _check(block, key):
    if len(block) != BLOCK_SIZE:
        raise ValueError("Блок должен быть длиной 16 байт")
    if len(key) != KEY_SIZE:
        raise ValueError("Ключ должен быть длиной 32 байта")


def _round_keys(key):
    # 56 подключей: слова ключа по кругу
    k = _words(key)
    return [k[i % 8] for i in range(56)]


def encrypt_block(pt_block, key):
    _check(pt_block, key)
    k = _round_keys(key)
    a, b, c, d = _words(pt_block)
    for i in range(1, 9):
        s = 7 * (i - 1)
        b ^= _g(5, (a + k[s]) & MASK)
        c ^= _g(21, (d + k[s + 1]) & MASK)
        a = (a - _g(13, (b + k[s + 2]) & MASK)) & MASK
        e = _g(21, (b + c + k[s + 3]) & MASK) ^ i
        b = (b + e) & MASK
        c = (c - e) & MASK
        d = (d + _g(13, (c + k[s + 4]) & MASK)) & MASK
        b ^= _g(21, (a + k[s + 5]) & MASK)
        c ^= _g(5, (d + k[s + 6]) & MASK)
        a, b = b, a
        c, d = d, c
        b, c = c, b
    return b"".join(w.to_bytes(4, "little") for w in (b, d, a, c))


def decrypt_block(ct_block, key):
    _check(ct_block, key)
    k = _round_keys(key)
    a, b, c, d = _words(ct_block)
    for i in range(8, 0, -1):
        s = 7 * (i - 1)
        b ^= _g(5, (a + k[s + 6]) & MASK)
        c ^= _g(21, (d + k[s + 5]) & MASK)
        a = (a - _g(13, (b + k[s + 4]) & MASK)) & MASK
        e = _g(21, (b + c + k[s + 3]) & MASK) ^ i
        b = (b + e) & MASK
        c = (c - e) & MASK
        d = (d + _g(13, (c + k[s + 2]) & MASK)) & MASK
        b ^= _g(21, (a + k[s + 1]) & MASK)
        c ^= _g(5, (d + k[s]) & MASK)
        a, b = b, a
        c, d = d, c
        a, d = d, a
    return b"".join(w.to_bytes(4, "little") for w in (c, a, d, b))
