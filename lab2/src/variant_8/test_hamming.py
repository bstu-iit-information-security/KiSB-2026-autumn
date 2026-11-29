"""Independent checks for systematic Hamming and extended Hamming codes."""
import itertools
import unittest

from hamming import HammingCode, analyze_text, flip_bits, text_to_bits


class HammingTests(unittest.TestCase):
    def test_known_7_4_matrix_and_word(self):
        code = HammingCode(4, 3)
        self.assertEqual(code.H, (
            (0, 1, 1, 1, 1, 0, 0),
            (1, 0, 1, 1, 0, 1, 0),
            (1, 1, 0, 1, 0, 0, 1),
        ))
        self.assertEqual(code.encode((1, 0, 0, 1)), (1, 0, 0, 1, 1, 0, 0))

    def test_all_messages_and_single_errors(self):
        for distance in (3, 4):
            code = HammingCode(4, distance)
            for data in itertools.product((0, 1), repeat=4):
                sent = code.encode(data)
                self.assertEqual(code.syndrome(sent), (0,) * code.r)
                self.assertEqual(code.decode(sent).corrected, sent)
                for position in range(code.n):
                    received = flip_bits(sent, (position,))
                    result = code.decode(received)
                    self.assertEqual(result.corrected, sent)
                    self.assertEqual(result.error_positions, (position,))
                    self.assertEqual(result.status, 'corrected_single')

    def test_extended_detects_every_double_error(self):
        code = HammingCode(4, 4)
        for data in itertools.product((0, 1), repeat=4):
            sent = code.encode(data)
            for positions in itertools.combinations(range(code.n), 2):
                received = flip_bits(sent, positions)
                result = code.decode(received)
                self.assertEqual(result.status, 'detected_double')
                self.assertEqual(result.corrected, received)
                self.assertEqual(result.error_positions, ())

    def test_minimum_distance_by_exhaustive_codebook(self):
        for distance in (3, 4):
            code = HammingCode(4, distance)
            weights = [sum(code.encode(data)) for data in itertools.product((0, 1), repeat=4) if any(data)]
            self.assertEqual(min(weights), distance)

    def test_general_lengths_and_minimal_redundancy(self):
        for k in (1, 6, 8, 9, 10, 15, 16, 40, 128):
            for distance in (3, 4):
                code = HammingCode(k, distance)
                r0 = code.r - (distance == 4)
                self.assertGreaterEqual(2 ** r0, k + r0 + 1)
                self.assertLess(2 ** (r0 - 1), k + r0)
                data = tuple(i % 2 for i in range(k))
                word = code.encode(data)
                self.assertEqual(len(word), code.n)
                for position in range(code.n):
                    self.assertEqual(code.decode(flip_bits(word, (position,))).corrected, word)

    def test_double_error_is_not_claimed_corrected_in_hamming_3(self):
        code = HammingCode(4, 3)
        sent = code.encode((1, 0, 0, 1))
        result = code.decode(flip_bits(sent, (0, 1)))
        self.assertNotEqual(result.corrected, sent)

    def test_text_encoding_and_input_validation(self):
        self.assertEqual(text_to_bits('PM'), tuple(map(int, '0101000001001101')))
        self.assertEqual(len(text_to_bits('Пекун')), len('Пекун'.encode('utf-8')) * 8)
        for k, d in ((0, 3), (4, 2), (-1, 4)):
            with self.assertRaises(ValueError):
                HammingCode(k, d)
        code = HammingCode(4, 3)
        for bad in ((1, 0), (1, 0, 0, 2)):
            with self.assertRaises(ValueError):
                code.encode(bad)
        with self.assertRaises(ValueError):
            code.decode((0, 1))
        for positions in ((0, 0), (-1,), (code.n,)):
            with self.assertRaises(ValueError):
                flip_bits((0,) * code.n, positions)

    def test_saved_syndrome_agrees_with_saved_matrix_and_recomputed_parity(self):
        analysis = analyze_text('PEKUN\n')
        for code in analysis['codes']:
            for case in code['cases']:
                from_matrix = ''.join(str(sum(a * int(b) for a, b in zip(row, case['Yn'])) % 2)
                                      for row in code['H'])
                from_parity = ''.join(str(int(a) ^ int(b)) for a, b in
                                      zip(case['Yr'], case['recomputed_check_bits']))
                self.assertEqual(case['S'], from_matrix)
                self.assertEqual(case['S'], from_parity)

    def test_long_message_research_is_bounded_and_not_called_exhaustive(self):
        result = analyze_text('A' * 34)
        for code in result['codes']:
            self.assertLessEqual(code['single_cases'], 64)
            self.assertLessEqual(code['double_cases'], 128)
            self.assertEqual(code['verification_mode'], 'sampled')


if __name__ == '__main__':
    unittest.main()
