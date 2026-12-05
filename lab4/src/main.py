from ec import G, q, on_curve, mul
from ct import gen_k
from protocols import keygen, ecdh, sign, verify


HASHES = [
    "B194BAC80A08F53B366D008E584A5DE48504AA2C85B3B7E4A5E3B5D1C8B0F1A7",
    "9F86D081884C7D659A2FEAA0C55AD015A3BF4F1B2B0B822CD15D6C15B0F00A08",
    "0000000000000000000000000000000000000000000000000000000000000001",
]


assert on_curve(G) and mul(q, G) is None

# ecdh
dA, QA = keygen()
dB, QB = keygen()
KA, KB = ecdh(dA, QB), ecdh(dB, QA)

print("QA =", hex(QA[0]), hex(QA[1]))
print("QB =", hex(QB[0]), hex(QB[1]))
print("K_A =", hex(KA))
print("K_B =", hex(KB))

assert KA == KB


# k
assert all(0 < gen_k() < q for _ in range(1000))


d, Q = keygen()

for h in HASHES:
    e = int(h, 16)
    r, s = sign(e, d)

    print("e =", h)
    print("r =", hex(r))
    print("s =", hex(s))

    print("verify:", verify(e, (r, s), Q))
    print("verify (s искажён):", verify(e, (r, s ^ 0x01), Q))
