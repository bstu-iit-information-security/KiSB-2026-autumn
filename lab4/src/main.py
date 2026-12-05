import secrets
from curve import G, q, on_curve, mul_plain
from wnaf import mul_wnaf
from ecdsa import keygen, ecdh, sign, verify

assert on_curve(G) and mul_wnaf(q, G)[2] == 1
for _ in range(20):
    k = secrets.randbelow(q)
    assert mul_wnaf(k, G) == mul_plain(k, G)

dA, QA = keygen()
dB, QB = keygen()
print("Q_A =", hex(QA[0]), hex(QA[1]))
print("Q_B =", hex(QB[0]), hex(QB[1]))
KA, KB = ecdh(dA, QB), ecdh(dB, QA)
print("\nK_A =", hex(KA))
print("K_B =", hex(KB))
assert KA == KB

HASHES = [
    "B194BAC80A08F53B366D008E584A5DE48504AA2C85B3B7E4A5E3B5D1C8B0F1A7",
    "9F86D081884C7D659A2FEAA0C55AD015A3BF4F1B2B0B822CD15D6C15B0F00A08",
    "0000000000000000000000000000000000000000000000000000000000000001",
]
d, Q = keygen()
for h in HASHES:
    e = int(h, 16)
    r, s = sign(e, d)
    print("\ne =", h)
    print("r =", hex(r))
    print("s =", hex(s))
    print("verify:", verify(e, (r, s), Q), "| s искажён:", verify(e, (r, s ^ 1), Q))
