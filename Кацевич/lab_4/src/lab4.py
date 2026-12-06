"""ЛР №4, вариант 5. ECDH, ЭЦП по формулам методички, Point Blinding."""
import argparse
import hashlib
import secrets

# 1. Арифметика эллиптической кривой secp256k1.
p = int('FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F', 16)
a, b = int('00', 16), int('07', 16)
q = int('FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141', 16)
SIZE = 32
BITS = 256


class Point(bytes):
    """65 байт: признак конечной точки, x и y (big-endian)."""
    def __new__(cls, x=0, y=0, finite=0):
        return bytes.__new__(cls, bytes([finite]) + x.to_bytes(SIZE, 'big')
                             + y.to_bytes(SIZE, 'big'))

    def coords(self):
        return (int.from_bytes(self[1:33], 'big'),
                int.from_bytes(self[33:65], 'big'), self[0])


O = Point()
G = Point(int('79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798', 16),
          int('483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8', 16), 1)


def valid(P):
    x, y, f = P.coords()
    return (P == O or (f == 1 and x < p and y < p
                      and (y*y - x*x*x - a*x - b) % p == 0))


def inv(x):
    # Для ненулевого x: обратный элемент; 0 служит заглушкой.
    return pow(x % p, p - 2, p)


def choose(P, Q, bit):
    # Выбор Q при bit=1; иначе P. Без ветвления по bit.
    u = int.from_bytes(P, 'big')
    v = int.from_bytes(Q, 'big')
    z = u ^ ((u ^ v) & -int(bit))
    return bytes.__new__(Point, z.to_bytes(65, 'big'))


def neg(P):
    x, y, f = P.coords()
    return Point(x, -y % p, f)


def double(P):
    x, y, f = P.coords()
    m = (3*x*x + a) * inv(2*y) % p
    X = (m*m - 2*x) % p
    Y = (m*(x-X) - y) % p
    return choose(O, Point(X, Y, 1), f & int(y != 0))


def add(P, Q):
    x, y, f = P.coords()
    u, v, g = Q.coords()
    m = (v-y) * inv(u-x) % p
    X = (m*m-x-u) % p
    Y = (m*(x-X)-y) % p
    R = choose(Point(X, Y, 1), O, x == u)
    R = choose(R, double(P), (x == u) & (y == v))
    R = choose(R, Q, 1-f)
    return choose(R, P, 1-g)


def multiply(k, P):
    """Обычный Double-and-Add для публичных скаляров."""
    R = O
    while k:
        if k & 1:
            R = add(R, P)
        P = double(P)
        k >>= 1
    return R


# 3. Защита: фиксированная лестница и ослепление точки.
def ladder(k, P):
    R0, R1 = O, P
    for i in range(BITS-1, -1, -1):
        bit = (k >> i) & 1
        U = choose(R0, R1, bit)
        V = choose(R1, R0, bit)
        A, D = add(U, V), double(U)
        R0 = choose(D, A, bit)
        R1 = choose(A, D, bit)
    return R0


def random_scalar():
    return secrets.randbelow(q-1) + 1


def secure_multiply(k, P):
    # R — новая случайная точка на каждом вызове.
    R = ladder(random_scalar(), G)
    return add(ladder(k, add(P, R)), neg(ladder(k, R)))


# 2. ECDH и схема ЭЦП из раздела 3 методички.
def public_key(d):
    if not 0 < d < q:
        raise ValueError('Недопустимый секретный ключ')
    return secure_multiply(d, G)


def check_public(Q):
    # secp256k1 имеет кофактор 1: конечная точка на кривой в группе q.
    return Q != O and valid(Q)


def ecdh(d, Q):
    if not 0 < d < q or not check_public(Q):
        raise ValueError('Недопустимый ключ ECDH')
    S = secure_multiply(d, Q)
    return S.coords()[0].to_bytes(SIZE, 'big')


def hash_scalar(digest):
    return int.from_bytes(digest, 'big') % q or 1


def sign(d, digest):
    if not 0 < d < q:
        raise ValueError('Недопустимый секретный ключ')
    e = hash_scalar(digest)
    while True:
        k = random_scalar()
        r = secure_multiply(k, G).coords()[0] % q
        s = (r*d + k*e) % q
        if r and s:
            return r, s


def verify(Q, digest, signature):
    r, s = signature
    if not check_public(Q) or not (0 < r < q and 0 < s < q):
        return False
    v = pow(hash_scalar(digest), -1, q)
    C = add(multiply(s*v % q, G), multiply(-r*v % q, Q))
    return C != O and C.coords()[0] % q == r


def show_point(name, P):
    x, y, _ = P.coords()
    print(f'{name}.x = {x:064x}\n{name}.y = {y:064x}')


def check(name, result):
    print(f'{name}: {"OK" if result else "FAIL"}')
    if not result:
        raise AssertionError(name)


def main():
    parser = argparse.ArgumentParser(description='Лабораторная №4, вариант 5')
    parser.add_argument('--message-hex', default='4c61622034202d2076617269616e742035')
    args = parser.parse_args()
    try:
        message = bytes.fromhex(args.message_hex)
    except ValueError:
        parser.error('Сообщение должно быть задано в Hex')
    digest = hashlib.sha256(message).digest()
    expected = bytes.fromhex('ed6422e937b93fefdbd75ac229afddef0fc37faedde4730a5f29d0ce917eea39')
    print('Лабораторная работа №4, вариант 5')
    print('secp256k1 / ECDH / ЭЦП по методичке / Point Blinding')
    check('Базовая точка', valid(G))
    check('Порядок qG = O', multiply(q, G) == O)
    check('G + (-G) = O', add(G, neg(G)) == O)
    check('G + O = G', add(G, O) == G and add(O, G) == G)
    check('Удвоение', add(G, G) == double(G) and valid(double(G)))
    check('Лестница', ladder(17, G) == multiply(17, G))
    check('Граница q-1', ladder(q-1, G) == neg(G))
    check('Ослепление произвольной точки', secure_multiply(3, double(G)) == multiply(6, G))
    check('Ослепление (3 повторения)', all(secure_multiply(17, G) == multiply(17, G)
                                             for _ in range(3)))
    if message.hex() == '4c61622034202d2076617269616e742035':
        check('Контрольный SHA-256', digest == expected)
    dA, dB = random_scalar(), random_scalar()
    QA, QB = public_key(dA), public_key(dB)
    print('\nECDH:')
    show_point('QA', QA)
    show_point('QB', QB)
    KA, KB = ecdh(dA, QB), ecdh(dB, QA)
    print('KA =', KA.hex(), '\nKB =', KB.hex())
    check('Совпадение общего секрета', KA == KB)
    print('\nЭЦП:')
    print('M =', message.hex(), '\nH =', digest.hex())
    r, s = sign(dA, digest)
    print(f'r = {r:064x}\ns = {s:064x}')
    check('Подпись принята', verify(QA, digest, (r, s)))
    altered = s ^ 1  # Изменяем один бит последнего байта s.
    print(f's (искажённое) = {altered:064x}')
    check('Искажённая подпись отклонена', not verify(QA, digest, (r, altered)))
    check('Изменённое сообщение отклонено', not verify(QA, hashlib.sha256(message+b'!').digest(), (r, s)))
    check('Нулевой параметр r отклонён', not verify(QA, digest, (0, s)))
    check('Нулевая публичная точка отклонена', not verify(O, digest, (r, s)))
    second = bytes.fromhex('48656c6c6f2045434448')
    h2 = bytes.fromhex('ac277997d9dd64e4145696122951011f07c3d54561b9554495aceab1303d2455')
    check('SHA-256 второго сообщения', hashlib.sha256(second).digest() == h2)
    check('Подпись второго сообщения', verify(QB, h2, sign(dB, h2)))
    print('\nВсе проверки пройдены.')


if __name__ == '__main__':
    main()
