import secrets
import unittest
from curve import *
import curve
from ct import cswap, ct_point_eq, montgomery_ladder, secure_multiply
import protocol as pr

# Тестовые векторы RFC 8032, раздел 7.1
VECTORS = [
    ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
     "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
     "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
    ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
     "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72",
     "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
]


class CurveTests(unittest.TestCase):
    def test_generator_on_curve(self):
        self.assertTrue(on_curve(generator()))

    def test_group_order(self):
        self.assertTrue(in_subgroup(generator()))
        self.assertEqual(scalar_mult_public(Q, generator()).X % P, 0)

    def test_unified_add_equals_double(self):
        G = generator()
        self.assertEqual(ct_point_eq(add(G, G), double(G)), 1)

    def test_identity(self):
        G = generator()
        self.assertEqual(ct_point_eq(add(G, identity()), G), 1)

    def test_projective_equivalence(self):
        G = generator()
        self.assertEqual(ct_point_eq(G, Point(4 * GX % P, 4 * GY % P, 4)), 1)
        self.assertEqual(ct_point_eq(G, double(G)), 0)

    def test_encode_decode(self):
        G = generator()
        self.assertEqual(ct_point_eq(decode(encode(G)), G), 1)
        self.assertEqual(encode(G).hex(), "5866666666666666666666666666666666666666666666666666666666666666")

    def test_cswap(self):
        G, H = generator(), double(generator())
        a, b = cswap(0, G, H)
        self.assertEqual((a.X, b.X), (G.X, H.X))
        a, b = cswap(1, G, H)
        self.assertEqual((a.X, b.X), (H.X, G.X))

    def test_ladder_equals_double_and_add(self):
        G = generator()
        for k in [0, 1, 2, 3, Q - 1, Q, 2**255 + 12345] + [secrets.randbelow(Q) for _ in range(20)]:
            self.assertEqual(ct_point_eq(montgomery_ladder(k, G), scalar_mult_public(k, G)), 1, k)

    def test_constant_operation_count(self):
        counts = set()
        for k in [1, 2**255 - 1, secrets.randbelow(Q)]:
            curve.OPS["add"] = curve.OPS["double"] = 0
            montgomery_ladder(k, generator())
            counts.add((curve.OPS["add"], curve.OPS["double"]))
        self.assertEqual(counts, {(256, 256)})


class ProtocolTests(unittest.TestCase):
    def test_ecdh(self):
        dA, QA = pr.ecdh_keypair()
        dB, QB = pr.ecdh_keypair()
        KA, KB = pr.ecdh_shared(dA, QB), pr.ecdh_shared(dB, QA)
        self.assertEqual(ct_point_eq(KA, KB), 1)
        self.assertEqual(to_affine(KA)[0], to_affine(KB)[0])

    def test_rfc8032(self):
        for sk, pk, msg, sig in VECTORS:
            sk, msg = bytes.fromhex(sk), bytes.fromhex(msg)
            self.assertEqual(pr.public_key(sk).hex(), pk)
            self.assertEqual(pr.sign(sk, msg).hex(), sig)
            self.assertTrue(pr.verify(bytes.fromhex(pk), msg, bytes.fromhex(sig)))

    def test_tamper(self):
        sk = secrets.token_bytes(32)
        pub, msg = pr.public_key(sk), b"lab4"
        sig = pr.sign(sk, msg)
        self.assertTrue(pr.verify(pub, msg, sig))
        for pos in (0, 31, 32, 63):
            bad = bytearray(sig)
            bad[pos] ^= 1
            self.assertFalse(pr.verify(pub, msg, bytes(bad)), pos)
        self.assertFalse(pr.verify(pub, b"lab5", sig))

    def test_bad_public_key(self):
        with self.assertRaises(ValueError):
            pr.ecdh_shared(5, Point(1, 1, 1))


if __name__ == "__main__":
    unittest.main(verbosity=2)
