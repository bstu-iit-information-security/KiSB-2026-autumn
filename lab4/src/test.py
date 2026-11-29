import ast
import inspect
import random
import unittest

import ct_secure
import ec_protocols as pr
from ec_algebra import (BIGN256, Point, infinity, generator, from_affine, add, double,
                        neg, multiply, to_affine, on_curve, equal)
from ct_secure import (ct_add, ct_eq, ct_is_zero, ct_select_int, secure_compare, build_table,
                       ct_lookup, secure_multiply, reset_ops, OPS)

C = BIGN256
G = generator(C)
p, q = C.p, C.q


def is_prime(n, rounds=20):
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for _ in range(rounds):
        a = random.randrange(2, n - 1)
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def aff_add(P, Q):
    if P is None:
        return Q
    if Q is None:
        return P
    (x1, y1), (x2, y2) = P, Q
    if x1 == x2:
        if (y1 + y2) % p == 0:
            return None
        s = (3 * x1 * x1 + C.a) * pow(2 * y1, p - 2, p) % p
    else:
        s = (y2 - y1) * pow(x2 - x1, p - 2, p) % p
    x3 = (s * s - x1 - x2) % p
    return (x3, (s * (x1 - x3) - y1) % p)


def aff_mul(k, P):
    R = None
    while k:
        if k & 1:
            R = aff_add(R, P)
        P = aff_add(P, P)
        k >>= 1
    return R


class TestCurve(unittest.TestCase):
    def test_params(self):
        self.assertTrue(is_prime(p) and is_prime(q))
        self.assertTrue(on_curve(G, C))
        self.assertEqual(multiply(q, G, C).Z, 0)           
        self.assertLess(p - q, 1 << 129)                   
        self.assertEqual(p % 4, 3)

    def test_jacobian_vs_affine(self):
        Ga = (C.Gx, C.Gy)
        for _ in range(8):
            k1, k2 = random.randrange(1, q), random.randrange(1, q)
            P1, P2 = aff_mul(k1, Ga), aff_mul(k2, Ga)
            J1, J2 = multiply(k1, G, C), multiply(k2, G, C)
            self.assertEqual(to_affine(add(J1, J2, C), C), aff_add(P1, P2))
            self.assertEqual(to_affine(double(J1, C), C), aff_add(P1, P1))
            self.assertEqual(to_affine(multiply(k1, G, C), C), P1)


class TestConstantTimePrimitives(unittest.TestCase):
    def test_masks(self):
        self.assertEqual(ct_is_zero(0), 1)
        self.assertEqual(ct_is_zero(1), 0)
        self.assertEqual(ct_is_zero(1 << 255), 0)
        self.assertEqual(ct_is_zero(p - 1), 0)
        self.assertEqual(ct_eq(7, 7), 1)
        self.assertEqual(ct_eq(7, 8), 0)
        self.assertEqual(ct_select_int(-1, 5, 9), 5)
        self.assertEqual(ct_select_int(0, 5, 9), 9)

    def test_secure_compare(self):
        self.assertEqual(secure_compare(b"abc", b"abc"), 1)
        self.assertEqual(secure_compare(b"abc", b"abd"), 0)
        self.assertEqual(secure_compare(b"abc", b"ab"), 0)
        self.assertEqual(secure_compare(123, 123), 1)
        self.assertEqual(secure_compare(123, 124), 0)

    def test_ct_add_special_cases(self):
        P = multiply(random.randrange(1, q), G, C)
        Q = multiply(random.randrange(1, q), G, C)
        O = infinity()
        cases = [(P, Q), (P, P), (P, neg(P, C)), (O, P), (P, O), (O, O), (G, G)]
        for A, B in cases:
            self.assertTrue(equal(ct_add(A, B, C), add(A, B, C), C), (A, B))

    def test_lookup_reads_correct_entry(self):
        table = build_table(G, C)
        self.assertEqual(len(table), 48)                   
        self.assertTrue(all(isinstance(v, int) for v in table))  
        for i in range(16):
            T = ct_lookup(table, i)
            self.assertTrue(equal(T, multiply(i, G, C), C), i)

    def test_no_branches_in_secret_paths(self):
        for name in ("ct_mask", "ct_nonzero", "ct_is_zero", "ct_eq", "ct_select_int",
                     "ct_select_point", "ct_add", "ct_lookup"):
            tree = ast.parse(inspect.getsource(getattr(ct_secure, name)))
            bad = [n for n in ast.walk(tree) if isinstance(n, (ast.If, ast.IfExp, ast.While))]
            self.assertEqual(bad, [], name)
        tree = ast.parse(inspect.getsource(secure_multiply))
        loop = next(n for n in ast.walk(tree) if isinstance(n, ast.For))
        bad = [n for n in ast.walk(loop) if isinstance(n, (ast.If, ast.IfExp, ast.While))]
        self.assertEqual(bad, [])


class TestFixedWindow(unittest.TestCase):
    def test_equals_double_and_add(self):
        ks = [0, 1, 2, 15, 16, 17, q - 1, q, q + 1, 1 << 255, (1 << 256) - 1]
        ks += [random.getrandbits(256) for _ in range(10)]
        for k in ks:
            self.assertEqual(to_affine(secure_multiply(k, G, C), C),
                             to_affine(multiply(k, G, C), C), hex(k))

    def test_other_base_point(self):
        P = multiply(random.randrange(1, q), G, C)
        k = random.randrange(1, q)
        self.assertTrue(equal(secure_multiply(k, P, C), multiply(k, P, C), C))

    def test_same_operation_profile(self):
        profiles = set()
        for k in (1, 1 << 255, (1 << 256) - (1 << 126) - 1, random.randrange(1, q)):
            reset_ops()
            secure_multiply(k, G, C)
            profiles.add((OPS["dbl"], OPS["add"], OPS["lookup_entries"]))
        self.assertEqual(profiles, {(256, 64, 1024)})

    def test_range(self):
        with self.assertRaises(ValueError):
            secure_multiply(1 << 256, G, C)
        with self.assertRaises(ValueError):
            secure_multiply(-1, G, C)


class TestProtocols(unittest.TestCase):
    def test_ecdh(self):
        dA, QA = pr.generate_keypair(C)
        dB, QB = pr.generate_keypair(C)
        self.assertEqual(pr.ecdh_shared_secret(dA, QB, C), pr.ecdh_shared_secret(dB, QA, C))

    def test_ecdh_rejects_bad_point(self):
        dA, QA = pr.generate_keypair(C)
        bad = (QA[0], pr.i2h((pr.h2i(QA[1]) + 1) % p))
        with self.assertRaises(ValueError):
            pr.ecdh_shared_secret(dA, bad, C)

    def test_sign_verify(self):
        d, Q = pr.generate_keypair(C)
        for _ in range(5):
            e = pr.i2h(random.getrandbits(256))
            sig = pr.sign(d, e, C)
            self.assertTrue(pr.verify(Q, e, sig, C))

    def test_tamper_rejected(self):
        d, Q = pr.generate_keypair(C)
        e = pr.i2h(random.getrandbits(256))
        r, s = pr.sign(d, e, C)
        flip = lambda h: h[:-2] + format(int(h[-2:], 16) ^ 0xFF, "02x")
        self.assertFalse(pr.verify(Q, e, (r, flip(s)), C))
        self.assertFalse(pr.verify(Q, e, (flip(r), s), C))
        self.assertFalse(pr.verify(Q, flip(e), (r, s), C))
        _, Q2 = pr.generate_keypair(C)
        self.assertFalse(pr.verify(Q2, e, (r, s), C))

    def test_range_checks(self):
        d, Q = pr.generate_keypair(C)
        e = pr.i2h(12345)
        r, s = pr.sign(d, e, C)
        zero, big = pr.i2h(0), pr.i2h(q)
        self.assertFalse(pr.verify(Q, e, (zero, s), C))
        self.assertFalse(pr.verify(Q, e, (r, zero), C))
        self.assertFalse(pr.verify(Q, e, (r, big), C))

    def test_zero_hash_replaced_by_one(self):
        d, Q = pr.generate_keypair(C)
        sig = pr.sign(d, pr.i2h(0), C)
        self.assertTrue(pr.verify(Q, pr.i2h(0), sig, C))
        self.assertTrue(pr.verify(Q, pr.i2h(1), sig, C))    

    def test_signature_equation(self):
        d, k = random.randrange(1, q), random.randrange(1, q)
        e = random.randrange(1, q)
        Q = multiply(d, G, C)
        C0 = multiply(k, G, C)
        r = to_affine(C0, C)[0] % q
        s = (r * d + k * e) % q
        v = pow(e, q - 2, q)
        z1, z2 = s * v % q, (-r * v) % q
        Cp = add(multiply(z1, G, C), multiply(z2, Q, C), C)
        self.assertTrue(equal(Cp, C0, C))


if __name__ == "__main__":
    unittest.main(verbosity=2)
