# Тесты: сверка с Double-and-Add, ECDH, подпись/проверка, искажение s
import secrets
from jacobi import G, Q, Point, mul_naive
from fixwin import mul_fixed
from stb import keygen, ecdh, sign, verify

assert G.on_curve() and mul_fixed(Q, G).is_inf()
for _ in range(10):
    k = secrets.randbelow(Q)
    assert mul_fixed(k, G).to_affine() == mul_naive(k, G).to_affine()

dA, QA = keygen()
dB, QB = keygen()
print("QA =", *map(hex, QA.to_affine()))
print("QB =", *map(hex, QB.to_affine()))
print("K_A =", hex(ecdh(dA, QB)))
print("K_B =", hex(ecdh(dB, QA)))

d, pub = keygen()
for h in ["B194BAC80A08F53B366D008E584A5DE48504AA2C85B3B7E4A5E3B5D1C8B0F1A7",
          "9F86D081884C7D659A2FEAA0C55AD015A3BF4F1B2B0B822CD15D6C15B0F00A08",
          "0000000000000000000000000000000000000000000000000000000000000001"]:
    e = int(h, 16)
    r, s = sign(e, d)
    print("e =", h)
    print("r =", hex(r))
    print("s =", hex(s))
    print("verify:", verify(e, (r, s), pub), "| s искажён:", verify(e, (r, s ^ 1), pub))
