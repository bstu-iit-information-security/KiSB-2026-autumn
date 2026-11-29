"""Exercise the actual CLI and its saved evidence, with temporary outputs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class ConsoleTests(unittest.TestCase):
    def test_iterative_cli_saves_full_trace_and_reproducible_statistics(self):
        with tempfile.TemporaryDirectory() as temp:
            result = subprocess.run([
                sys.executable, str(ROOT / 'main.py'), 'iterative',
                '--padding', 'zero', '--trials', '10', '--max-errors', '2',
                '--bits', '101010101010101010101010', '--output-dir', temp,
            ], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 0, result.stderr)
            analysis = json.loads((Path(temp) / 'iterative_analysis.json').read_text(encoding='utf-8'))
            self.assertEqual(len(analysis['configurations']), 12)
            self.assertEqual(analysis['table_row'], 3)
            for config in analysis['configurations']:
                self.assertEqual(config['trace']['Xk'], '10' * 12)
                self.assertTrue(config['trace']['restored'])
                self.assertEqual(config['statistics'][0]['N3'], 10)
            self.assertTrue((Path(temp) / 'iterative_statistics.csv').is_file())

    def test_hamming_cli_reads_actual_utf8_file(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'message.txt'
            source.write_text('Кот 123!', encoding='utf-8')
            result = subprocess.run([
                sys.executable, str(ROOT / 'main.py'), 'hamming',
                '--input-file', str(source), '--output-dir', temp,
            ], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 0, result.stderr)
            saved = json.loads((Path(temp) / 'hamming_analysis.json').read_text(encoding='utf-8'))
            self.assertEqual(saved['source_text'], 'Кот 123!')
            self.assertEqual(saved['codes'][0]['k'], 88)


if __name__ == '__main__':
    unittest.main()
