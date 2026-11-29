"""Independent affine oracle; only Python standard library is required."""
import hashlib
import random
import subprocess
import sys

P = 2**256 - 2**32 - 977
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
     0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)


def add(a, b):
    if a is None:
        return b
    if b is None:
        return a
    x, y = a
    u, v = b
    if x == u and (y + v) % P == 0:
        return None
    m = ((v-y) * pow(u-x, -1, P) if x != u
         else 3*x*x * pow(2*y, -1, P)) % P
    w = (m*m - u - x) % P
    return w, (m*(x-w)-y) % P


def mul(k, point=G):
    res = None
    for b in bin(k)[2:]:
        res = add(res, res)
        if b == '1':
            res = add(res, point)
    return res


def enc(*values):
    return [f'{n:064x}' for n in values]


def main(binary):
    total = 0

    def check(expected, cmd, *values, code=0):
        nonlocal total
        arg = [x if isinstance(x, str) else enc(x)[0] for x in values]
        p = subprocess.run([binary, cmd, *arg], capture_output=True, text=True, check=False)
        assert p.returncode == code, (cmd, p.returncode, p.stderr, p.stdout)
        assert p.stdout.split() == expected, (cmd, expected, p.stdout, p.stderr)
        total += 1

    rng = random.Random(11)
    for k in [0, 1, 2, 3, 7, 2**64, 2**127, 2**255, N-1, N, N+1, 2**256-1] + [rng.randrange(N) for _ in range(12)]:
        pt = mul(k)
        for cmd in ['mul', 'ref']:
            check(enc(*pt) if pt else ['INFINITY'], cmd, k)
    for a, b in [(1, 2), (N-1, N-1), (5, 9)] + [(rng.randrange(1, N), rng.randrange(1, N)) for _ in range(7)]:
        q = mul(b)
        check(enc(mul(a*b)[0]), 'ecdh', a, *q)
        check(enc(mul(a*b)[0]), 'ecdh', b, *mul(a))
    d = 0x12345678
    q = mul(d)
    for message in (b'', b'Lab4', bytes(range(255))):
        e = int.from_bytes(hashlib.sha256(message).digest(), 'big')
        k = rng.randrange(1, N)
        r = mul(k)[0] % N
        s = (pow(k, -1, N)*(e+r*d)) % N
        check(['OK'], 'verify', *q, e, r, s)
        check(['INVALID'], 'verify', *q, e, r, s ^ 1, code=1)
        check(['INVALID'], 'verify', *q, e ^ 1, r, s, code=1)
        p = subprocess.run([binary, 'sign', *enc(d, e)], text=True, capture_output=True, check=True)
        rr, ss = map(lambda x: int(x, 16), p.stdout.split())
        assert 0 < rr < N and 0 < ss < N
        w = pow(ss, -1, N)
        reconstructed = add(mul(e*w % N), mul(rr*w % N, q))
        assert reconstructed and reconstructed[0] % N == rr
        total += 1
    for bad in (0, N, 2**256-1):
        check([], 'sign', bad, 0, code=2)
        check(['INVALID'], 'verify', *q, 1, bad, 1, code=1)
        check(['INVALID'], 'verify', *q, 1, 1, bad, code=1)
    check([], 'ecdh', 1, P, 1, code=2)
    check([], 'ecdh', 1, 0, 0, code=2)
    for bad in ('0x1', '-1', 'xyz', '1'*65, ''):
        check([], 'mul', bad, code=2)
    print(f'{total} проверок независимым аффинным эталоном: OK')


if __name__ == '__main__':
    main(sys.argv[1])
