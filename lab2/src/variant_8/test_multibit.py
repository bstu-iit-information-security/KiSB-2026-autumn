import unittest

from hamming import flip_bits
from iterative import IterativeCode


class MultiBitDecodingTests(unittest.TestCase):
    def setUp(self):
        self.code = IterativeCode((4, 6), 3)
        self.sent = self.code.encode((0, 1) * 12)

    def test_recovers_unique_triples_and_quadruples(self):
        for pattern in ((0, 1, 2), (0, 1, 2, 3)):
            with self.subTest(weight=len(pattern)):
                result = self.code.decode(flip_bits(self.sent, pattern))
                self.assertEqual(result.inferred_weight, len(pattern))
                self.assertEqual(result.error_positions, pattern)
                self.assertEqual(result.corrected, self.sent)

    def test_ambiguous_triple_is_left_unchanged(self):
        received = flip_bits(self.sent, (0, 1, 6))
        result = self.code.decode(received)
        self.assertEqual(result.inferred_weight, 3)
        self.assertEqual(result.status, 'ambiguous')
        self.assertEqual(result.corrected, received)
