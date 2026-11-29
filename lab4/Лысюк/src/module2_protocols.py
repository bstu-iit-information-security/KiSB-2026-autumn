# module2_protocols.py
import hashlib
from module1_curve import (P, A, D, Q, GX, GY, f_add, f_sub, f_mul, f_inv,
                           point_from_affine, point_to_affine, point_add,
                           point_is_on_curve, IDENTITY)
from module3_ct import scalar_mult_ct

G = point_from_affine(GX, GY)


def sha512_mod_q(data: bytes) -> int:
    return int.from_bytes(hashlib.sha512(data).digest(), 'little') % Q


def encode_point(pt) -> bytes:
    x, y = point_to_affine(pt)
    b = bytearray(y.to_bytes(32, 'little'))
    if x & 1:
        b[31] |= 0x80
    return bytes(b)


def decode_point(data: bytes):
    b = bytearray(data)
    sign = (b[31] >> 7) & 1
    b[31] &= 0x7f
    y = int.from_bytes(bytes(b), 'little')
    if y >= P:
        return None
    y2 = f_mul(y, y)
    num = f_sub(y2, 1)
    den = f_add(f_mul(D, y2), 1)
    x2 = f_mul(num, f_inv(den))
    x = pow(x2, (P + 3) // 8, P)
    if f_mul(x, x) != x2:
        x = f_mul(x, pow(2, (P - 1) // 4, P))
    if f_mul(x, x) != x2:
        return None
    if (x & 1) != sign:
        x = P - x
    return point_from_affine(x, y)


def ecdh_generate(seed: bytes):
    h = hashlib.sha512(seed).digest()
    a = bytearray(h[:32])
    a[0]  &= 248; a[31] &= 127; a[31] |= 64
    d = int.from_bytes(bytes(a), 'little')
    return d, scalar_mult_ct(d, G)


def ecdh_shared(d, Qpeer):
    K = scalar_mult_ct(d, Qpeer)
    x, y = point_to_affine(K)
    return x.to_bytes(32, 'little')


def eddsa_keypair(seed: bytes):
    h = hashlib.sha512(seed).digest()
    a = bytearray(h[:32])
    a[0] &= 248; a[31] &= 127; a[31] |= 64
    d = int.from_bytes(bytes(a), 'little')
    return d, scalar_mult_ct(d, G), h[32:]


def eddsa_sign(d, prefix, A_pub, msg: bytes):
    r = sha512_mod_q(prefix + msg)
    R = scalar_mult_ct(r, G)
    R_enc = encode_point(R)
    A_enc = encode_point(A_pub)
    h = sha512_mod_q(R_enc + A_enc + msg)
    S = (r + h * d) % Q
    return R_enc + S.to_bytes(32, 'little')


def eddsa_verify(A_pub, msg: bytes, sig: bytes) -> bool:
    if len(sig) != 64:
        return False
    R_enc = sig[:32]
    S = int.from_bytes(sig[32:], 'little')
    if S >= Q:
        return False
    R = decode_point(R_enc)
    if R is None:
        return False
    h = sha512_mod_q(R_enc + encode_point(A_pub) + msg)
    left  = scalar_mult_ct(S, G)
    right = point_add(R, scalar_mult_ct(h, A_pub))
    return encode_point(left) == encode_point(right)