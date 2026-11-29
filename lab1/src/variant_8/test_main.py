import csv
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import main


class LabOneTests(unittest.TestCase):
    def test_prime_search_completes_at_previously_stalled_bit_lengths(self):
        program = Path(main.__file__).resolve()
        with TemporaryDirectory() as temporary:
            for bits in (128, 256):
                with self.subTest(bits=bits):
                    try:
                        subprocess.run(
                            [sys.executable, '-B', str(program), '--output-dir', temporary,
                             'prime', '--bits', str(bits), '--witness-seed', '2026'],
                            cwd=temporary, check=True, capture_output=True, timeout=6,
                        )
                    except subprocess.TimeoutExpired:
                        self.fail(f'Поиск кандидата на {bits} бит не завершился')
                    log = (Path(temporary) / 'prime_search_log.txt').read_text(encoding='utf-8')
                    candidate = int(log.split('Кандидат: ', 1)[1].splitlines()[0])
                    self.assertEqual(candidate.bit_length(), bits)
                    self.assertEqual(candidate % 2, 1)

    def test_analysis_compares_statistics_for_multiple_seeds(self):
        with TemporaryDirectory() as temporary:
            main.run_analysis(600, Path(temporary))
            with (Path(temporary) / 'period_comparison.csv').open(encoding='utf-8') as stream:
                rows = list(csv.DictReader(stream))
        reference = next(row for row in rows if row['x0'] == '0' and row['x1'] == '1')
        self.assertIn('chi_square', reference)
        self.assertEqual(float(reference['chi_square']), 87.5)
        self.assertGreater(len({float(row['chi_square']) for row in rows}), 1)
        self.assertEqual(reference['uniformity_at_0_05'], 'reject')
