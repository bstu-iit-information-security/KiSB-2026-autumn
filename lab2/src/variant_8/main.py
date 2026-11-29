"""KiSB lab 2: Hamming and iterative parity coding, standard library only.

python main.py hamming --input-file message.txt
python main.py iterative --padding zero --trials 1000
python main.py test
"""
import argparse
import csv
import json
from pathlib import Path
import sys
import unittest
from itertools import combinations
from random import Random

from hamming import analyze_text, flip_bits
from iterative import IterativeCode, configurations, experiment, trace


ROOT = Path(__file__).resolve().parent


def run_hamming(input_file, output_dir, seed):
    text = input_file.read_text(encoding='utf-8')
    result = analyze_text(text, seed)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / 'hamming_analysis.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8'
    )
    for code in result['codes']:
        distance = code['distance']
        for key in ('H', 'H_canonical', 'H_extended'):
            with (output_dir / f'hamming_d{distance}_{key}.csv').open('w', encoding='utf-8', newline='') as stream:
                writer = csv.writer(stream)
                writer.writerows(code[key])
        print(f"d={distance}: k={code['k']}, r={code['r']}, n={code['n']}")
        for case in code['cases']:
            print(f"  errors={case['errors']}; S={case['S']}; "
                  f"status={case['status']}; restored={case['restored']}")
        print(f"  {code['verification_mode']} singles restored: "
              f"{code['singles_restored']}/{code['single_cases']}")
        if distance == 4:
            print(f"  {code['verification_mode']} doubles identified: "
                  f"{code['doubles_identified_as_double']}/{code['double_cases']}")
    print(f'Results: {output_dir}')


def run_iterative(args):
    if args.bits is not None:
        if len(args.bits) != 24 or any(c not in '01' for c in args.bits):
            raise ValueError('--bits must contain exactly 24 binary digits')
        data = tuple(int(c) for c in args.bits)
    else:
        rng = Random(args.seed)
        data = tuple(rng.randrange(2) for _ in range(24))
    configs = configurations(args.padding)
    if args.dimensions:
        configs = [c for c in configs if c['dimensions'] == tuple(args.dimensions)]
        if not configs:
            raise ValueError('Dimensions are not in the selected row-3 policy')
    if args.groups is not None:
        configs = [c for c in configs if c['groups'] == args.groups]
        if not configs:
            raise ValueError('Parity group count is not valid for the selected dimensions')
    args.output_dir.mkdir(parents=True, exist_ok=True)
    analysis = {
        'student_variant': 8, 'table_row': 3, 'padding_policy': args.padding,
        'seed': args.seed, 'trials_per_weight': args.trials,
        'decoder': 'unique minimum-weight syndrome, weight <= 4', 'configurations': [],
    }
    flat_rows = []
    for config in configs:
        code = IterativeCode(**config)
        name = 'x'.join(map(str, code.dimensions)) + f'_g{code.groups}'
        demo = trace(code, data, args.errors, args.seed)
        statistics = experiment(code, args.trials, args.max_errors, args.seed, data)
        sent = code.encode(data)
        single_count = sum(
            code.decode(flip_bits(sent, (i,))).corrected == sent for i in range(code.n)
        )
        double_count = sum(
            code.decode(flip_bits(sent, pair)).corrected == sent
            for pair in combinations(range(code.n), 2)
        )
        analysis['configurations'].append({
            'name': name, **code.parameters(), 'trace': demo, 'statistics': statistics,
            'single_cases': code.n, 'singles_restored': single_count,
            'double_cases': code.n * (code.n - 1) // 2, 'doubles_restored': double_count,
        })
        with (args.output_dir / f'iterative_{name}_H.csv').open('w', encoding='utf-8', newline='') as stream:
            csv.writer(stream).writerows(code.H)
        for row in statistics:
            flat_rows.append({'configuration': name, 'k': code.k, 'r': code.r, 'n': code.n, **row})
        print(f'{name}: k={code.k}, padding={code.padding}, r={code.r}, n={code.n}; '
              f'single errors restored {single_count}/{code.n}')
        for row in statistics:
            print(f"  i={row['errors']}: N1={row['N1']}, N2={row['N2']}, N3={row['N3']}; "
                  f"N2/N1={row['N2_over_N1']:.3f}, N3/N1={row['N3_over_N1']:.3f}")
    (args.output_dir / 'iterative_analysis.json').write_text(
        json.dumps(analysis, ensure_ascii=False, indent=2), encoding='utf-8'
    )
    with (args.output_dir / 'iterative_statistics.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat_rows[0]))
        writer.writeheader()
        writer.writerows(flat_rows)
    print(f'Results: {args.output_dir}')


def main():
    parser = argparse.ArgumentParser(description='KiSB lab 2: Hamming and iterative codes')
    commands = parser.add_subparsers(dest='command', required=True)
    hamming = commands.add_parser('hamming', help='Analyze a UTF-8 text file with d=3 and d=4')
    hamming.add_argument('--input-file', type=Path, default=ROOT / 'message.txt')
    hamming.add_argument('--output-dir', type=Path, default=ROOT / 'results')
    hamming.add_argument('--seed', type=int, default=2026)
    iterative = commands.add_parser('iterative', help='Analyze all row-3 parity configurations')
    iterative.add_argument('--padding', required=True, choices=('zero', 'corrected'),
                           help='Resolve 24-bit / 3x3x4 inconsistency explicitly')
    iterative.add_argument('--bits', help='Exactly 24 binary digits; otherwise generated from seed')
    iterative.add_argument('--dimensions', nargs='+', type=int)
    iterative.add_argument('--groups', type=int)
    iterative.add_argument('--errors', type=int, default=1, help='Error weight in the full trace, 0..n')
    iterative.add_argument('--trials', type=int, default=1000)
    iterative.add_argument('--max-errors', type=int, default=4)
    iterative.add_argument('--seed', type=int, default=2026)
    iterative.add_argument('--output-dir', type=Path, default=ROOT / 'results')
    commands.add_parser('test', help='Run independent automatic checks')
    args = parser.parse_args()
    if args.command == 'test':
        suite = unittest.defaultTestLoader.discover(str(ROOT), pattern='test_*.py')
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if result.wasSuccessful() else 1
    try:
        if args.command == 'hamming':
            run_hamming(args.input_file, args.output_dir, args.seed)
        else:
            run_iterative(args)
    except (ValueError, OSError, UnicodeError) as error:
        parser.error(str(error))
    return 0


if __name__ == '__main__':
    sys.exit(main())
