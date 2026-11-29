import os

from ct_protection import random_scalar, secure_multiply
from ec_algebra import mod_inverse


def generate_keypair(curve, entropy=os.urandom):
    private = random_scalar(curve, entropy)
    return private, secure_multiply(curve, private, curve.generator, entropy)


def ecdh_shared_secret(curve, private, public, entropy=os.urandom):
    if public.infinity or not curve.contains(public):
        raise ValueError("Открытый ключ не принадлежит кривой")
    shared = secure_multiply(curve, private, public, entropy)
    if shared.infinity:
        raise ValueError("Общий секрет является бесконечно удалённой точкой")
    return shared.x


def hash_to_scalar(curve, hash_hex):
    value = int(hash_hex, 16) % curve.q
    return value if value else 1


def sign(curve, private, hash_hex, entropy=os.urandom):
    q = curve.q
    e = hash_to_scalar(curve, hash_hex)
    while True:
        k = random_scalar(curve, entropy)
        point = secure_multiply(curve, k, curve.generator, entropy)
        r = point.x % q
        if r == 0:
            continue
        s = (r * private + k * e) % q
        if s == 0:
            continue
        return r, s


def verify(curve, public, hash_hex, r, s):
    q = curve.q
    if not (0 < r < q and 0 < s < q):
        return False
    if public.infinity or not curve.contains(public):
        return False
    e = hash_to_scalar(curve, hash_hex)
    v = mod_inverse(e, q)
    z1 = s * v % q
    z2 = (-r * v) % q
    point = curve.add(curve.multiply(z1, curve.generator), curve.multiply(z2, public))
    if point.infinity:
        return False
    return point.x % q == r
