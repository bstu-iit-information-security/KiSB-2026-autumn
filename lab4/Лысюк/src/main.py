# main.py
from module1_curve import (P, Q, point_from_affine, point_to_affine, point_add,
                           point_is_on_curve, IDENTITY)
from module2_protocols import (G, ecdh_generate, ecdh_shared, eddsa_keypair,
                               eddsa_sign, eddsa_verify, encode_point)
from module3_ct import scalar_mult_ct


def hx(b): return b.hex()


def main():
    print("=== Sanity check ===")
    print("G on curve         :", point_is_on_curve(G))
    print("1*G == G           :", encode_point(scalar_mult_ct(1, G)) == encode_point(G))
    print("2*G == G+G         :", encode_point(scalar_mult_ct(2, G)) == encode_point(point_add(G, G)))
    print("q*G == identity    :", point_to_affine(scalar_mult_ct(Q, G)) == (0, 1))

    # Отрицание на twisted Edwards (a=-1): -P = (-x, y), а НЕ (x, -y)!
    gx, gy = point_to_affine(G)
    minus_G = point_from_affine((-gx) % P, gy)   # <-- вот правильное -G

    print("G + (-G) == O      :", point_to_affine(point_add(G, minus_G)) == (0, 1))
    print("(q-1)*G == -G      :",
          encode_point(scalar_mult_ct(Q - 1, G)) == encode_point(minus_G))

    print("\n=== ECDH (Ed25519) ===")
    seedA = bytes.fromhex("a" * 64)
    seedB = bytes.fromhex("b" * 64)
    dA, QA = ecdh_generate(seedA)
    dB, QB = ecdh_generate(seedB)
    print("QA =", hx(encode_point(QA)))
    print("QB =", hx(encode_point(QB)))
    sA = ecdh_shared(dA, QB)
    sB = ecdh_shared(dB, QA)
    print("Shared Alice:", hx(sA))
    print("Shared Bob  :", hx(sB))
    print("ECDH OK:", sA == sB)

    print("\n=== EdDSA (Ed25519) ===")
    msg = bytes.fromhex("deadbeef" * 8)
    d, A_pub, prefix = eddsa_keypair(seedA)
    print("A_pub =", hx(encode_point(A_pub)))
    sig = eddsa_sign(d, prefix, A_pub, msg)
    print("sig   =", hx(sig))
    print("Verify (original)   :", eddsa_verify(A_pub, msg, sig))

    bad = bytearray(sig); bad[40] ^= 0x01
    print("Verify (S corrupted):", eddsa_verify(A_pub, msg, bytes(bad)))
    print("Verify (msg changed):", eddsa_verify(A_pub, bytes.fromhex("cafebabe" * 8), sig))


if __name__ == "__main__":
    main()