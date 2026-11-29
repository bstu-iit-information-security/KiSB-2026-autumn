"""Iterative parity codes for table 5.2, row 3 of KiSB lab 2.

2D: rows, columns, non-wrapping diagonals. 3D: rows and columns of
each plane, two wrapped diagonal directions, then inter-plane checks.
Decoding searches unique minimum-weight syndrome patterns of weight <= 4.
"""
from dataclasses import dataclass
from itertools import combinations
from math import prod
from random import Random

from hamming import bit_string, checked_bits, flip_bits


@dataclass(frozen=True)
class IterativeResult:
    corrected: tuple[int, ...]
    syndrome: tuple[int, ...]
    error_positions: tuple[int, ...]
    inferred_weight: int | None
    status: str


class IterativeCode:
    def __init__(self, dimensions, groups=2, k=None, checksum=False):
        dimensions = tuple(dimensions)
        if len(dimensions) not in (2, 3) or any(
            not isinstance(v, int) or v < 1 for v in dimensions
        ):
            raise ValueError('Use two or three positive integer dimensions')
        allowed = (2, 3) if len(dimensions) == 2 else (2, 3, 4, 5)
        if groups not in allowed:
            raise ValueError(f'For this matrix groups must be one of {allowed}')
        self.dimensions = dimensions
        self.capacity = prod(dimensions)
        self.k = self.capacity if k is None else k
        if not isinstance(self.k, int) or not 1 <= self.k <= self.capacity:
            raise ValueError('Information length must fit the matrix')
        self.padding = self.capacity - self.k
        self.groups = groups
        self.checksum = bool(checksum)
        self.supports = []
        self.check_labels = []
        rows, cols = dimensions[:2]
        planes = dimensions[2] if len(dimensions) == 3 else 1

        def cell(z, row, col):
            return z * rows * cols + row * cols + col

        def add(label, support):
            self.check_labels.append(label)
            self.supports.append(tuple(support))

        # Groups 1 and 2: all row checks, then all column checks.
        for z in range(planes):
            for row in range(rows):
                add(f'row:{z}:{row}', (cell(z, row, col) for col in range(cols)))
        for z in range(planes):
            for col in range(cols):
                add(f'column:{z}:{col}', (cell(z, row, col) for row in range(rows)))
        if len(dimensions) == 2 and groups == 3:
            # Figure 5.3: diagonals with constant row+column.
            for diagonal in range(rows + cols - 1):
                add(f'diagonal:{diagonal}', (
                    cell(0, row, col) for row in range(rows) for col in range(cols)
                    if row + col == diagonal
                ))
        elif len(dimensions) == 3:
            # Figure 5.4 extended to rectangles by wrapping column indices.
            for number, direction in ((3, -1), (4, 1)):
                if groups >= number:
                    for z in range(planes):
                        for diagonal in range(cols):
                            add(f'diagonal{number - 2}:{z}:{diagonal}', (
                                cell(z, row, col) for row in range(rows) for col in range(cols)
                                if (col + direction * row) % cols == diagonal
                            ))
            if groups == 5:
                for row in range(rows):
                    for col in range(cols):
                        add(f'z:{row}:{col}', (cell(z, row, col) for z in range(planes)))
        if checksum:
            for z in range(planes):
                add(f'checksum:{z}', (
                    cell(z, row, col) for row in range(rows) for col in range(cols)
                ))
        self.r = len(self.supports)
        self.n = self.capacity + self.r
        # H = [P^T | I]. Padding positions remain transmitted matrix cells.
        self.H = tuple(
            tuple(int(i in support) for i in range(self.capacity))
            + tuple(int(j == row) for j in range(self.r))
            for row, support in enumerate(self.supports)
        )
        self._columns = tuple(
            sum(self.H[row][col] << row for row in range(self.r))
            for col in range(self.n)
        )
        self._singles = {value: (i,) for i, value in enumerate(self._columns)}
        if len(self._singles) != self.n or 0 in self._singles:
            raise ValueError('The parity scheme cannot locate every single error')
        self._pairs = {}
        self._indexed_pairs = []
        for i, j in combinations(range(self.n), 2):
            value = self._columns[i] ^ self._columns[j]
            pair = (i, j)
            self._pairs.setdefault(value, []).append(pair)
            self._indexed_pairs.append((pair, value))
        self._solutions = {}

    def _matching_patterns(self, syndrome, weight):
        if weight == 2:
            yield from self._pairs.get(syndrome, ())
            return
        if weight == 3:
            prefixes = (((i,), value) for i, value in enumerate(self._columns))
        else:
            prefixes = self._indexed_pairs
        for prefix, value in prefixes:
            for suffix in self._pairs.get(syndrome ^ value, ()):
                # A sorted pattern is split into its prefix and last two positions.
                if prefix[-1] < suffix[0]:
                    yield prefix + suffix

    def _minimum_pattern(self, syndrome):
        if syndrome not in self._solutions:
            solution = (None, ())
            for weight in range(2, 5):
                patterns = self._matching_patterns(syndrome, weight)
                first = next(patterns, ())
                if first:
                    solution = (weight, () if next(patterns, ()) else first)
                    break
            self._solutions[syndrome] = solution
        return self._solutions[syndrome]

    def matrix(self, data):
        data = checked_bits(data, self.k) + (0,) * self.padding
        rows, cols = self.dimensions[:2]
        planes = self.dimensions[2] if len(self.dimensions) == 3 else 1
        return tuple(tuple(
            data[z * rows * cols + row * cols:z * rows * cols + (row + 1) * cols]
            for row in range(rows)
        ) for z in range(planes))

    def encode(self, data):
        data = checked_bits(data, self.k) + (0,) * self.padding
        parity = tuple(sum(data[i] for i in support) % 2 for support in self.supports)
        return data + parity

    def syndrome(self, received):
        received = checked_bits(received, self.n)
        value = 0
        for bit, column in zip(received, self._columns):
            if bit:
                value ^= column
        return tuple((value >> i) & 1 for i in range(self.r))

    def decode(self, received):
        """No original word, actual error weight or injected positions are inputs."""
        received = checked_bits(received, self.n)
        syndrome = self.syndrome(received)
        value = sum(bit << i for i, bit in enumerate(syndrome))
        positions = ()
        weight = None
        status = 'uncorrectable'
        if value == 0:
            status, weight = 'no_error_detected', 0
        elif value in self._singles:
            positions = self._singles[value]
            status, weight = 'corrected', 1
        else:
            weight, positions = self._minimum_pattern(value)
            if positions:
                status = 'corrected'
            elif weight is not None:
                status = 'ambiguous'

        return IterativeResult(flip_bits(received, positions), syndrome, positions, weight, status)

    def parameters(self):
        return {
            'dimensions': self.dimensions, 'groups': self.groups, 'k': self.k,
            'capacity': self.capacity, 'padding': self.padding, 'r': self.r,
            'n': self.n, 'rate': self.k / self.n,
            'relative_redundancy': (self.n - self.k) / self.n,
            'checksum': self.checksum, 'check_labels': self.check_labels,
        }


def configurations(padding=None):
    """Valid row-3 configurations; disputed 3x3x4 requires an explicit choice.

    padding='zero': literal 3x3x4 with k=24 and 12 zero fill cells.
    padding='corrected': assumed typo replaced by 3x2x4, with k=24.
    None: omit only the disputed matrix, preserving all unambiguous rows.
    """
    if padding not in (None, 'zero', 'corrected'):
        raise ValueError('Padding policy must be zero or corrected')
    dimensions = [(4, 6), (3, 8), (6, 2, 2)]
    if padding is not None:
        dimensions.insert(2, (3, 3, 4) if padding == 'zero' else (3, 2, 4))
    return [
        {'dimensions': dims, 'groups': groups, 'k': 24}
        for dims in dimensions
        for groups in ((2, 3) if len(dims) == 2 else (2, 3, 4, 5))
    ]


def trace(code, data, errors=1, seed=2026):
    if not isinstance(errors, int) or not 0 <= errors <= code.n:
        raise ValueError('Error count must lie between zero and codeword length')
    rng = Random(seed)
    sent = code.encode(data)
    positions = tuple(sorted(rng.sample(range(code.n), errors)))
    received = flip_bits(sent, positions)
    result = code.decode(received)
    return {
        **code.parameters(), 'seed': seed, 'errors': errors, 'matrix': code.matrix(data),
        'Xk': bit_string(data), 'Xn': bit_string(sent),
        'Xr': bit_string(sent[code.capacity:]), 'Yn': bit_string(received),
        'S': bit_string(result.syndrome),
        'recomputed_check_bits': bit_string(tuple(
            sum(received[i] for i in support) % 2 for support in code.supports
        )),
        'En': bit_string(tuple(int(i in result.error_positions) for i in range(code.n))),
        'injected_positions_1based': [i + 1 for i in positions],
        'inferred_positions_1based': [i + 1 for i in result.error_positions],
        'inferred_weight': result.inferred_weight, 'status': result.status,
        'Y_corrected': bit_string(result.corrected), 'restored': result.corrected == sent,
    }


def experiment(code, trials=1000, max_errors=4, seed=2026, data=None):
    if not isinstance(trials, int) or trials < 1:
        raise ValueError('Trials must be positive')
    if not isinstance(max_errors, int) or not 1 <= max_errors <= code.n:
        raise ValueError('Maximum error count must lie between 1 and n')
    rng = Random(seed)
    if data is None:
        data = tuple(rng.randrange(2) for _ in range(code.k))
    sent = code.encode(data)
    rows = []
    for errors in range(1, max_errors + 1):
        identified = restored = detected = located = 0
        for _ in range(trials):
            positions = tuple(sorted(rng.sample(range(code.n), errors)))
            result = code.decode(flip_bits(sent, positions))
            detected += any(result.syndrome)
            identified += result.inferred_weight == errors
            located += result.error_positions == positions
            # Compare the WHOLE transmitted codeword, not only its data part.
            restored += result.corrected == sent
        rows.append({
            'errors': errors, 'N1': trials, 'N2': identified, 'N3': restored,
            'N2_over_N1': identified / trials, 'N3_over_N1': restored / trials,
            'detected_nonzero_syndrome': detected, 'positions_identified': located,
        })
    return rows
