import secrets
from ec import q

ITER = 100
BITS = 256


def gen_k():
    result = 0
    found = 0

    for _ in range(ITER):
        k = secrets.randbits(BITS)

        lt_q = (k - q) >> BITS
        nz = (-k) >> BITS
        valid = lt_q & nz

        take = valid & ~found
        result = (result & ~take) | (k & take)
        found |= valid

    if found == 0:
        raise RuntimeError("k not found")

    return result
