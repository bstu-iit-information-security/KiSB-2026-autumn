"""Модуль 3. Защита ключевых операций: лестница Монтгомери и защита от Fault Injection."""

import ec


class FaultError(Exception):
    pass


def on_curve(c, P):
    if P.inf:
        return True
    return (P.y * P.y - (P.x ** 3 + c.a * P.x + c.b)) % c.p == 0


def ct_equal(A, B):
    # сравнение без раннего выхода: XOR-аккумулятор
    acc = (A.x ^ B.x) | (A.y ^ B.y) | (A.inf ^ B.inf)
    return acc == 0


def cswap(bit, A, B):
    # обмен точек по секретному биту через маску, без if
    mask = -bit
    dx = mask & (A.x ^ B.x)
    dy = mask & (A.y ^ B.y)
    di = mask & (A.inf ^ B.inf)
    return (ec.Point(A.x ^ dx, A.y ^ dy, A.inf ^ di),
            ec.Point(B.x ^ dx, B.y ^ dy, B.inf ^ di))


def ladder(c, k, P):
    # лестница Монтгомери: на каждый бит одно сложение и одно удвоение
    R0 = ec.Point(0, 0, 1)
    R1 = ec.Point(P.x, P.y, P.inf)
    for i in range(c.q.bit_length() - 1, -1, -1):
        bit = (k >> i) & 1
        R0, R1 = cswap(bit, R0, R1)
        R1 = ec.add(c, R0, R1)
        R0 = ec.double(c, R0)
        R0, R1 = cswap(bit, R0, R1)
    return R0


def secure_multiply(c, k, P, tamper=None):
    # tamper нужен только для имитации сбоя в тестах
    R = ladder(c, k, P)
    if tamper:
        R = tamper(R)
    if not on_curve(c, R):
        raise FaultError("результат не лежит на кривой")
    return R


def validate_keypair(c, d, Q):
    # перед подписью проверяем, что Q на кривой и Q = d*G
    if not on_curve(c, Q):
        raise FaultError("открытый ключ не лежит на кривой")
    if not ct_equal(Q, ec.multiply(c, d, c.G)):
        raise FaultError("Q не равно d*G")
