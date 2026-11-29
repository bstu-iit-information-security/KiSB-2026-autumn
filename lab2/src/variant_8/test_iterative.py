"""Independent fixtures for parity encoding and syndrome decoding."""
import unittest
from itertools import combinations, product

from hamming import flip_bits

try:
    from iterative import IterativeCode, configurations, experiment
except ImportError:
    IterativeCode = configurations = experiment = None


class IterativeTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(IterativeCode, 'Iterative codec is not implemented')

    def test_hand_calculated_2d_checks(self):
        # 1 0 1 / 0 1 1: rows 0,0; columns 1,1,0; r+c diagonals 1,0,0,1.
        data = (1, 0, 1, 0, 1, 1)
        code = IterativeCode((2, 3), groups=3)
        self.assertEqual(code.encode(data), data + (0, 0, 1, 1, 0, 1, 0, 0, 1))
        self.assertEqual(code.syndrome(code.encode(data)), (0,) * 9)

    def test_hand_calculated_3d_checks(self):
        # Layer 0: 1 0 / 0 0. Layer 1: 0 1 / 0 0.
        data = (1, 0, 0, 0, 0, 1, 0, 0)
        expected = (1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 1, 0, 0)
        code = IterativeCode((2, 2, 2), groups=5)
        self.assertEqual(code.encode(data), data + expected)

    def test_all_messages_and_single_errors_small_grid(self):
        for groups in (2, 3):
            code = IterativeCode((2, 2), groups=groups)
            for data in product((0, 1), repeat=4):
                sent = code.encode(data)
                for position in range(code.n):
                    result = code.decode(flip_bits(sent, (position,)))
                    self.assertEqual(result.corrected, sent)
                    self.assertEqual(result.error_positions, (position,))

    def test_rectangle_is_invisible_without_diagonal_checks(self):
        code = IterativeCode((4, 6), groups=2)
        sent = code.encode((0,) * 24)
        received = flip_bits(sent, (0, 1, 6, 7))
        result = code.decode(received)
        self.assertEqual(result.syndrome, (0,) * code.r)
        self.assertEqual(result.status, 'no_error_detected')
        self.assertNotEqual(result.corrected, sent)

    def test_ambiguous_pair_is_not_guessed(self):
        code = IterativeCode((4, 6), groups=2)
        sent = code.encode((0,) * 24)
        received = flip_bits(sent, (0, 7))
        result = code.decode(received)
        self.assertEqual(result.status, 'ambiguous')
        # Both possible locations have weight 2; location ambiguity does not
        # prevent inferring the minimum weight under the decoder's model.
        self.assertEqual(result.inferred_weight, 2)
        self.assertEqual(result.corrected, received)

    def test_all_assigned_configurations_have_unique_single_syndromes(self):
        for config in configurations():
            code = IterativeCode(**config)
            sent = code.encode((0, 1) * 12)
            self.assertEqual(code.syndrome(sent), (0,) * code.r)
            for position in range(code.n):
                self.assertEqual(code.decode(flip_bits(sent, (position,))).corrected, sent)

    def test_h_matrix_matches_every_encoded_basis_vector(self):
        code = IterativeCode((6, 2, 2), groups=5)
        for i in range(code.k):
            data = tuple(int(j == i) for j in range(code.k))
            word = code.encode(data)
            for row in code.H:
                self.assertEqual(sum(a * b for a, b in zip(row, word)) % 2, 0)

    def test_input_rejection_and_error_count(self):
        for dims, groups in (((4, 6), 4), ((6, 2, 2), 6), ((0, 3), 2)):
            with self.assertRaises(ValueError):
                IterativeCode(dims, groups=groups)
        code = IterativeCode((4, 6), groups=2)
        for data in ((0,) * 23, (2,) * 24):
            with self.assertRaises(ValueError):
                code.encode(data)
        with self.assertRaises(ValueError):
            experiment(code, trials=0, max_errors=2)
        with self.assertRaises(ValueError):
            experiment(code, trials=10, max_errors=code.n + 1)

    def test_real_experiment_is_reproducible_and_counts_full_codeword(self):
        code = IterativeCode((4, 6), groups=2)
        first = experiment(code, trials=30, max_errors=2, seed=77)
        second = experiment(code, trials=30, max_errors=2, seed=77)
        self.assertEqual(first, second)
        row = first[0]
        self.assertEqual((row['N1'], row['N2'], row['N3']), (30, 30, 30))
        self.assertEqual((row['N2_over_N1'], row['N3_over_N1']), (1.0, 1.0))

    def test_checksum_increases_small_2d_minimum_distance(self):
        for checksum, expected in ((False, 3), (True, 4)):
            code = IterativeCode((2, 2), groups=2, checksum=checksum)
            weights = [sum(code.encode(bits)) for bits in product((0, 1), repeat=4) if any(bits)]
            self.assertEqual(min(weights), expected)

    def test_explicit_padding_preserves_24_information_bits(self):
        code = IterativeCode((3, 3, 4), groups=5, k=24)
        sent = code.encode((1,) * 24)
        self.assertEqual(sent[:36], (1,) * 24 + (0,) * 12)
        self.assertEqual((code.r, code.n), (57, 93))
        for position in range(code.n):
            self.assertEqual(code.decode(flip_bits(sent, (position,))).corrected, sent)

    def test_table_policy_is_explicit_and_not_silently_assumed(self):
        self.assertEqual(len(configurations()), 8)
        self.assertEqual(len(configurations('zero')), 12)
        self.assertEqual(len(configurations('corrected')), 12)
        with self.assertRaises(ValueError):
            configurations('unknown')


if __name__ == '__main__':
    unittest.main()
