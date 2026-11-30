"""Лабораторная №4, вариант 10. python main.py --test; --help."""
import sys
from ec_algebra import GOST_256_TEST as c, Point, O
import ct_guard as ct
from protocols import (generate_keypair, ecdh_shared, gost_sign, gost_verify,
                       streebog256, hash_to_int)

# Контрольный вектор ГОСТ Р 34.10-2012, RFC 7091, раздел 7.1.
D = '7A929ADE789BB9BE10ED359DD39A72C11B60961F49397EEE1D19CE9891EC3B28'
QX = '7F2B49E270DB6D90D8595BEC458B50C58585BA1D4E9B788F6689DBD8E56FD80B'
QY = '26F1B489D6701DD185C8413A977B3CBBAF64D1C593D26627DFFB101A87FF77DA'
E = '2DFBC1B372D89A1188C09C52E0EEC61FCE52032AB1022E8E67ECE6672B043EE5'
K = '77105C9B20BCD3122823C8CF6FCC7B956DE33814E95B7FE64FED924594DCEAB3'
R = '41AA28D2F1AB148280CD9ED56FEDA41974053554A42767B83AD043FD39DC0493'
S = '01456C64BA4642A1653C235A98A60249BCD6D3F746B631DF928014F6C5BF9C40'
# Hex сообщения и заранее рассчитанные Стрибог-256 (порядок байтов digest).
M1, H1 = '', '3F539A213E97C802CC229D474C6AA32A825A360B2A933A949FD925208D9CE1BB'
M2, H2 = '616263', '4E2919CF137ED41EC4FB6270C61826CC4FFFB660341E0AF3688CD0626D23B481'
M3 = '4C6162342056617269616E74203130'
H3 = '50B73D17B83B82E8E2EB9F5128A7C8D7FC58E4CE440A944FF6487DC69E2D7D2A'


def raw_hex(s):
    if len(s) % 2 or any(x not in '0123456789ABCDEFabcdef' for x in s):
        raise ValueError('Expected even-length raw hex')
    return bytes.fromhex(s)


def number(s):
    if not 1 <= len(s) <= 64 or any(x not in '0123456789ABCDEFabcdef' for x in s):
        raise ValueError('Expected 1..64 hex digits')
    return int(s, 16)


def point(x, y): return Point(number(x), number(y))


def show(name, value): print(f'{name}={value:064X}')


def selftest():
    count = 0
    def check(ok, name):
        nonlocal count
        if not ok: raise AssertionError(name)
        count += 1
        print('PASS', name)
    def reject(name, fn):
        try: fn()
        except (ct.FaultInjectionError, ValueError) as ex:
            check(True, name + ' | ' + str(ex))
        else: raise AssertionError(name + ': accepted')

    print('=== FIELD AND POINTS ===')
    check(c.on_curve(c.G), 'G on curve')
    check(c.multiply(c.q, c.G) == O, 'qG = O')
    check(c.add_mod(c.p-1, 2) == 1, 'field add')
    check(c.sub_mod(1, 2) == c.p-1, 'field subtract')
    check(c.mul_mod(c.p-1, c.p-1) == 1, 'field multiply')
    check(c.mul_mod(3, c.inv(3)) == 1, 'field inverse')
    reject('inverse zero', lambda: c.inv(0))
    check(c.add(c.G, O) == c.add(O, c.G) == c.G, 'neutral element')
    check(c.add(c.G, c.neg(c.G)) == O, 'inverse point')
    check(c.double(O) == O, 'double O')
    check(c.add(c.G, c.G) == c.double(c.G), 'add = double')
    check(ct.add_regular(c, c.G, c.neg(c.G)) == O, 'regular inverse')
    check(ct.add_regular(c, O, O) == O, 'regular O + O')
    check(ct.add_regular(c, c.G, O) == c.G, 'regular neutral')
    check(ct.add_regular(c, c.G, c.double(c.G)) == c.multiply(3, c.G), 'regular distinct points')
    check(len(c.G) == 65, 'fixed point payload')
    for k in (0, 1, 2, 3, 17, c.q-2, c.q-1, c.q, (1<<256)-1):
        check(ct.secure_multiply(c, k, c.G) == c.multiply(k, c.G), f'ladder k={k:X}')
    reject('negative scalar', lambda: c.multiply(-1, c.G))
    print('=== GOST STANDARD VECTOR ===')
    d, Q, e, k = number(D), point(QX, QY), number(E), number(K)
    check(c.multiply(d, c.G) == Q, 'reference public key / classic')
    check(ct.secure_multiply(c, d, c.G) == Q, 'reference public key / ladder')
    r, s = gost_sign(c, d, Q, e, k)
    show('r', r); show('s', s)
    check(r == number(R), 'reference r')
    check(s == number(S), 'reference s')
    check(gost_verify(c, Q, e, r, s), 'reference signature')
    print('=== ECDH ===')
    da, A = generate_keypair(c); db, B = generate_keypair(c)
    print('QA:\n'+A.hex()); print('QB:\n'+B.hex())
    sa, sb = ecdh_shared(c, da, B), ecdh_shared(c, db, A)
    show('Shared_A', sa); show('Shared_B', sb)
    check(sa == sb, 'ECDH equal secrets')
    check(sa == c.multiply(da*db % c.q, c.G).x, 'ECDH algebraic reference')
    reject('ECDH invalid public', lambda: ecdh_shared(c, da, Point(0, 0)))
    reject('ECDH infinity', lambda: ecdh_shared(c, da, O))
    reject('ECDH d=0', lambda: ecdh_shared(c, 0, B))
    reject('keygen d=0', lambda: generate_keypair(c, 0))
    reject('keygen d=q', lambda: generate_keypair(c, c.q))
    print('=== STREEBOG AND SIGNATURES ===')
    for m, h in ((M1,H1), (M2,H2), (M3,H3)):
        digest = streebog256(raw_hex(m))
        print('message='+m+'\nhash='+digest.hex().upper())
        check(digest.hex().upper() == h, 'Streebog-256 expected hash')
        e = hash_to_int(digest)
        r, s = gost_sign(c, da, A, e)
        show('e', e % c.q or 1); show('r', r); show('s', s)
        bad = bytearray(s.to_bytes(32, 'big')); bad[-1] ^= 1
        changed = int.from_bytes(bad, 'big'); show('s_changed', changed)
        check(gost_verify(c, A, e, r, s), 'valid signature')
        check(not gost_verify(c, A, e, r, changed), 'one byte of s changed: rejected')
        check(not gost_verify(c, A, hash_to_int(streebog256(raw_hex(m)+bytes(1))), r, s), 'changed message rejected')
        check(not gost_verify(c, B, e, r, s), 'wrong public key rejected')
    r, s = gost_sign(c, da, A, 0)
    check(gost_verify(c, A, 1, r, s), 'e=0 normalized to 1')
    check(not gost_verify(c, A, 1, 0, 1), 'r=0 rejected')
    check(not gost_verify(c, A, 1, 1, c.q), 's=q rejected')
    check(not gost_verify(c, O, 1, 1, 1), 'infinity rejected')
    check(not gost_verify(c, Point(c.p, 0), 1, 1, 1), 'coordinate outside field rejected')
    reject('sign k=0', lambda: gost_sign(c, d, Q, e, 0))
    reject('sign k=q', lambda: gost_sign(c, d, Q, e, c.q))
    reject('hex prefix', lambda: number('0x01'))
    reject('odd message hex', lambda: raw_hex('F'))
    print('=== FAULT INJECTION ===')
    # Стандартные ключи, k и e только для воспроизводимой симуляции.
    e, k = number(E), number(K)
    flip = lambda v: v ^ (1 << 77)
    def bad_point(P): return Point(flip(P.x), P.y)
    def fault(stage, transform):
        return lambda st, v: transform(v) if st == stage else v
    for stage, transform in (('d_pre', flip), ('Q_pre', bad_point),
                             ('Q_pre', c.neg), ('C', bad_point), ('C', c.neg),
                             ('k', flip), ('d_mid', flip), ('s', flip),
                             ('s', lambda v: 0), ('Q_final', bad_point),
                             ('Q_final', c.neg), ('d_final', flip)):
        reject('fault '+stage+' / '+getattr(transform, '__name__', ''),
               lambda: gost_sign(c, d, Q, e, k, fault(stage, transform)))
    check(gost_sign(c, d, Q, e, k) == (number(R), number(S)), 'no fault: signature issued')
    print(f'ALL TESTS PASSED: {count}')


HELP = '''python main.py --test
python main.py keygen
python main.py pub D
python main.py hash MESSAGE_HEX
python main.py ecdh D QX QY
python main.py sign D E_HEX
python main.py verify QX QY E_HEX R S
E_HEX is the numerical hash (big-endian hex). hash prints it as H_int.
For empty message use "". No 0x prefixes.'''


def main(args):
    if not args or args == ['--test']: selftest()
    elif args == ['--help']: print(HELP)
    elif args == ['keygen'] or len(args) == 2 and args[0] == 'pub':
        d, Q = generate_keypair(c, None if args[0] == 'keygen' else number(args[1]))
        show('d', d); print(Q.hex())
    elif len(args) == 2 and args[0] == 'hash':
        h = streebog256(raw_hex(args[1])); print('digest='+h.hex().upper())
        show('H_int', hash_to_int(h))
    elif len(args) == 4 and args[0] == 'ecdh':
        show('shared', ecdh_shared(c, number(args[1]), point(*args[2:])))
    elif len(args) == 3 and args[0] == 'sign':
        d, Q = generate_keypair(c, number(args[1]))
        r, s = gost_sign(c, d, Q, number(args[2])); show('r', r); show('s', s)
    elif len(args) == 6 and args[0] == 'verify':
        print('valid='+str(int(gost_verify(c, point(*args[1:3]), *map(number, args[3:])))))
    else: raise ValueError(HELP)


if __name__ == '__main__':
    try: main(sys.argv[1:])
    except (ValueError, AssertionError, ct.FaultInjectionError) as ex:
        print('ERROR:', ex, file=sys.stderr); sys.exit(1)
