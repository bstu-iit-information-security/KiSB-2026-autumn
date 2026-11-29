def mod_inverse(value, modulus):
    a, b = value % modulus, modulus
    x0, x1 = 1, 0
    while b:
        quotient = a // b
        a, b = b, a - quotient * b
        x0, x1 = x1, x0 - quotient * x1
    if a != 1:
        raise ValueError("Обратный элемент не существует")
    return x0 % modulus


class Point:
    __slots__ = ("x", "y", "infinity")

    def __init__(self, x=0, y=0, infinity=False):
        self.x = x
        self.y = y
        self.infinity = infinity

    @staticmethod
    def at_infinity():
        return Point(0, 0, True)

    def __eq__(self, other):
        if not isinstance(other, Point):
            return NotImplemented
        if self.infinity or other.infinity:
            return self.infinity == other.infinity
        return self.x == other.x and self.y == other.y


class Curve:
    def __init__(self, p, a, b, gx, gy, q):
        self.p = int(p, 16)
        self.a = int(a, 16)
        self.b = int(b, 16)
        self.q = int(q, 16)
        self.generator = Point(int(gx, 16), int(gy, 16))
        self.field_size = (self.p.bit_length() + 7) // 8
        self.adds = 0
        self.doubles = 0

    def reset_counters(self):
        self.adds = 0
        self.doubles = 0

    def to_hex(self, value):
        return format(value, f"0{2 * self.field_size}x")

    def contains(self, point):
        if point.infinity:
            return True
        if not (0 <= point.x < self.p and 0 <= point.y < self.p):
            return False
        left = point.y * point.y
        right = point.x * point.x * point.x + self.a * point.x + self.b
        return (left - right) % self.p == 0

    def negate(self, point):
        if point.infinity:
            return point
        return Point(point.x, (-point.y) % self.p)

    def add(self, left, right):
        if left.infinity:
            return right
        if right.infinity:
            return left
        if left.x == right.x:
            if left.y == right.y:
                return self.double(left)
            return Point.at_infinity()
        self.adds += 1
        slope = (right.y - left.y) * mod_inverse(right.x - left.x, self.p) % self.p
        x3 = (slope * slope - left.x - right.x) % self.p
        y3 = (slope * (left.x - x3) - left.y) % self.p
        return Point(x3, y3)

    def double(self, point):
        if point.infinity or point.y == 0:
            return Point.at_infinity()
        self.doubles += 1
        slope = (3 * point.x * point.x + self.a) * mod_inverse(2 * point.y, self.p) % self.p
        x3 = (slope * slope - 2 * point.x) % self.p
        y3 = (slope * (point.x - x3) - point.y) % self.p
        return Point(x3, y3)

    def multiply(self, scalar, point):
        result = Point.at_infinity()
        for position in range(scalar.bit_length() - 1, -1, -1):
            result = self.double(result)
            if (scalar >> position) & 1:
                result = self.add(result, point)
        return result
