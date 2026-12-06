"""Scalar blinding with a fixed outer ladder schedule."""
from secrets import randbits
from curve import INFINITY, Point, Q, add, double


def swap(left, right, bit):
    mask = -bit
    dx = (left.x ^ right.x) & mask
    dy = (left.y ^ right.y) & mask
    dz = (left.z ^ right.z) & mask
    return (Point(left.x ^ dx, left.y ^ dy, left.z ^ dz),
            Point(right.x ^ dx, right.y ^ dy, right.z ^ dz))


def blinded_multiply(scalar, point):
    """Multiply a validated subgroup point by scalar + random_multiple*q."""
    if not 0 < scalar < Q:
        raise ValueError("Требуется скаляр в диапазоне 1..q−1")
    multiplier = randbits(64) | (1 << 64)
    blinded = scalar + multiplier * Q
    left, right = INFINITY, point
    for offset in range(Q.bit_length()+64, -1, -1):
        bit = blinded >> offset & 1
        left, right = swap(left, right, bit)
        right = add(left, right)
        left = double(left)
        left, right = swap(left, right, bit)
    return left
