import os

from ec_algebra import Point


def cswap(bit, left, right):
    dummy = (-bit) & (left ^ right)
    return left ^ dummy, right ^ dummy


def cswap_points(bit, first, second):
    x_first, x_second = cswap(bit, first.x, second.x)
    y_first, y_second = cswap(bit, first.y, second.y)
    i_first, i_second = cswap(bit, int(first.infinity), int(second.infinity))
    return Point(x_first, y_first, bool(i_first)), Point(x_second, y_second, bool(i_second))


def secure_compare(left, right):
    if len(left) != len(right):
        return False
    accumulator = 0
    for a, b in zip(left, right):
        accumulator |= a ^ b
    return accumulator == 0


def point_bytes(curve, point):
    infinity = bytes([int(point.infinity)])
    return infinity + point.x.to_bytes(curve.field_size, "big") + point.y.to_bytes(curve.field_size, "big")


def secure_compare_points(curve, first, second):
    return secure_compare(point_bytes(curve, first), point_bytes(curve, second))


def random_scalar(curve, entropy=os.urandom):
    length = (curve.q.bit_length() + 7) // 8
    excess = 8 * length - curve.q.bit_length()
    while True:
        value = int.from_bytes(entropy(length), "big") >> excess
        if 0 < value < curve.q:
            return value


def fix_scalar_length(curve, scalar):
    q = curve.q
    length = q.bit_length()
    extended = scalar % q + q
    carry = (extended >> length) & 1
    return extended + (q & (carry - 1))


def ladder_multiply(curve, scalar, point):
    length = curve.q.bit_length()
    fixed = fix_scalar_length(curve, scalar)
    first = point
    second = curve.double(point)
    for position in range(length - 1, -1, -1):
        bit = (fixed >> position) & 1
        first, second = cswap_points(bit, first, second)
        second = curve.add(first, second)
        first = curve.double(first)
        first, second = cswap_points(bit, first, second)
    return first


def blinding_point(curve, entropy=os.urandom):
    while True:
        blind = ladder_multiply(curve, random_scalar(curve, entropy), curve.generator)
        if not blind.infinity:
            return blind


def point_blinded_multiply(curve, scalar, point, entropy=os.urandom):
    while True:
        blind = blinding_point(curve, entropy)
        shifted = curve.add(point, blind)
        if shifted.infinity:
            continue
        masked = ladder_multiply(curve, scalar, shifted)
        correction = ladder_multiply(curve, scalar, blind)
        return curve.add(masked, curve.negate(correction))


def secure_multiply(curve, scalar, point, entropy=os.urandom):
    return point_blinded_multiply(curve, scalar, point, entropy)
