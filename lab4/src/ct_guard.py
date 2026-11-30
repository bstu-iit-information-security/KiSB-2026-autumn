"""Модуль 3. Регулярная лестница, маски, контроль Fault Injection.
Python BigInt не гарантирует машинное constant-time или heap-free.
"""
import secrets
from ec_algebra import Point, O


class FaultInjectionError(Exception): pass


def select(bit, a, b):
    return b ^ ((a ^ b) & -bit)


def pick(bit, P, Q):
    return Point(select(bit, P.x, Q.x), select(bit, P.y, Q.y),
                 select(bit, P.inf, Q.inf))


def cswap(bit, P, Q):
    return pick(bit, Q, P), pick(bit, P, Q)


def point_equal(P, Q):
    acc = 0
    for a, b in zip(P, Q):
        acc |= a ^ b
    return acc == 0


def add_regular(c, P, Q):
    """Маски выбирают сложение, удвоение, O и нейтральные случаи."""
    p = c.p
    x, y, X, Y = P.x, P.y, Q.x, Q.y
    same = int(x == X) & int(y == Y)
    num = select(same, (3*x*x+c.a) % p, (Y-y) % p)
    den = select(same, 2*y % p, (X-x) % p)
    zero = int(den == 0)
    # Безопасный знаменатель 1, если формальный знаменатель нулевой.
    s = num * pow(den | zero, p-2, p) % p
    u = (s*s-x-X) % p
    R = Point(u, (s*(x-u)-y) % p)
    R = pick(zero, O, R)
    R = pick(P.inf, Q, R)
    return pick(Q.inf, P, R)


def secure_multiply(c, k, P):
    """256 шагов для данной кривой; нет if по битам k."""
    if not 0 <= k < (1 << c.q.bit_length()):
        raise FaultInjectionError('Scalar out of range')
    R0, R1 = O, P
    for i in range(c.q.bit_length()-1, -1, -1):
        bit = (k >> i) & 1
        R0, R1 = cswap(bit, R0, R1)
        R1 = add_regular(c, R0, R1)
        R0 = add_regular(c, R0, R0)
        R0, R1 = cswap(bit, R0, R1)
    return R0


def random_scalar(q):
    k = found = 0
    for _ in range(100):
        candidate = secrets.randbits(q.bit_length())
        valid = int(0 < candidate) & int(candidate < q)
        k = select(valid & (1 ^ found), candidate, k)
        found |= valid
    if not found: raise FaultInjectionError('Random sampling failed')
    return k


def guard_scalar(c, d):
    if not 0 < d < c.q:
        raise FaultInjectionError('Secret scalar out of range')


def guard_point(c, P, name='P'):
    if P.inf or not c.on_curve(P):
        raise FaultInjectionError(name + ': invalid point')


def guard_public(c, P, name='Q'):
    guard_point(c, P, name)
    if c.multiply(c.q, P) != O:
        raise FaultInjectionError(name + ': wrong subgroup')


def guard_keypair(c, d, Q):
    guard_scalar(c, d)
    guard_point(c, c.G, 'G')
    guard_point(c, Q, 'Q')
    # Повторный расчёт по иному скаляру: -(q-d)G = dG.
    expected = secure_multiply(c, c.q-d, c.G)
    expected = Point(expected.x, -expected.y % c.p)
    if not point_equal(Q, expected):
        raise FaultInjectionError('Q != d*G')
