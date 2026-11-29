"""Systematic Hamming coding for part 1 of KiSB lab 2.

H = [P^T | I]; data occupy the first k positions. For distance 4 an
overall even-parity bit is appended as in equation 4.8 of the brief.
"""
from dataclasses import dataclass
from itertools import combinations
from random import Random


def checked_bits(bits, expected=None):
    word = tuple(bits)
    if expected is not None and len(word) != expected:
        raise ValueError(f'Expected {expected} bits, got {len(word)}')
    if not word or any(bit not in (0, 1) for bit in word):
        raise ValueError('A nonempty binary word is required')
    return word


def text_to_bits(text):
    """Encode actual UTF-8 bytes; support Russian and English characters."""
    return tuple(int(bit) for byte in text.encode('utf-8') for bit in f'{byte:08b}')


def bit_string(word):
    return ''.join(str(bit) for bit in word)


def flip_bits(word, positions):
    bits = list(checked_bits(word))
    positions = tuple(positions)
    if len(set(positions)) != len(positions):
        raise ValueError('Error positions must be distinct')
    if any(not isinstance(p, int) or p < 0 or p >= len(bits) for p in positions):
        raise ValueError('Error position is outside the codeword')
    for position in positions:
        bits[position] ^= 1
    return tuple(bits)


@dataclass(frozen=True)
class DecodeResult:
    corrected: tuple[int, ...]
    syndrome: tuple[int, ...]
    error_positions: tuple[int, ...]
    error_vector: tuple[int, ...]
    status: str


class HammingCode:
    """Shortened Hamming (d=3) and extended Hamming SECDED (d=4).

    The decoder uses only the received word and the known parity matrix.
    Its correction guarantee is one bit; higher-weight errors can masquerade
    as a codeword or as a single error outside the SECDED guarantee.
    """
    def __init__(self, k, distance=4):
        if not isinstance(k, int) or k < 1:
            raise ValueError('k must be a positive integer')
        if distance not in (3, 4):
            raise ValueError('Hamming distance must be 3 or 4')
        self.k = k
        self.distance = distance
        base_r = 1
        while 2 ** base_r < k + base_r + 1:
            base_r += 1
        self.base_r = base_r
        # Choose unique nonzero non-unit columns, by weight then integer value.
        data_columns = sorted(
            (v for v in range(1, 2 ** base_r) if v.bit_count() > 1),
            key=lambda v: (v.bit_count(), v),
        )[:k]
        self.column_values = tuple(data_columns) + tuple(
            1 << (base_r - 1 - row) for row in range(base_r)
        )
        base_H = tuple(
            tuple((v >> (base_r - 1 - row)) & 1 for v in self.column_values)
            for row in range(base_r)
        )
        self.r = base_r + (distance == 4)
        self.n = k + self.r
        if distance == 4:
            self.H = tuple(row + (0,) for row in base_H) + ((1,) * self.n,)
        else:
            self.H = base_H
        self._lookup = {v: index for index, v in enumerate(self.column_values)}

    @property
    def canonical_H(self):
        """Equivalent canonical matrix with an identity parity submatrix."""
        if self.distance == 3:
            return self.H
        last = tuple(
            self.H[-1][i] ^ (sum(row[i] for row in self.H[:-1]) % 2)
            for i in range(self.n)
        )
        return self.H[:-1] + (last,)

    def encode(self, data):
        data = checked_bits(data, self.k)
        parity = tuple(
            sum(bit * check for bit, check in zip(data, row[:self.k])) % 2
            for row in self.H[:self.base_r]
        )
        word = data + parity
        if self.distance == 4:
            word += (sum(word) % 2,)
        return word

    def syndrome(self, received):
        word = checked_bits(received, self.n)
        return tuple(sum(a * b for a, b in zip(row, word)) % 2 for row in self.H)

    def decode(self, received):
        received = checked_bits(received, self.n)
        syndrome = self.syndrome(received)
        upper = sum(bit << (self.base_r - 1 - i) for i, bit in enumerate(syndrome[:self.base_r]))
        positions = ()
        status = 'no_error_detected'
        if self.distance == 4:
            odd = syndrome[-1]
            if not odd and upper:
                status = 'detected_double'
            elif odd and not upper:
                positions = (self.n - 1,)
                status = 'corrected_single'
            elif odd:
                if upper in self._lookup:
                    positions = (self._lookup[upper],)
                    status = 'corrected_single'
                else:
                    status = 'detected_uncorrectable'
        elif upper:
            if upper in self._lookup:
                positions = (self._lookup[upper],)
                status = 'corrected_single'
            else:
                status = 'detected_uncorrectable'
        corrected = flip_bits(received, positions)
        error_vector = tuple(int(i in positions) for i in range(self.n))
        return DecodeResult(corrected, syndrome, positions, error_vector, status)


def analyze_text(text, seed=2026):
    """Reproducible full trace for 0, 1 and 2 errors in both Hamming codes."""
    data = text_to_bits(text)
    if len(data) < 16:
        raise ValueError('The text message must contain at least 16 UTF-8 bits')
    rng = Random(seed)
    traces = []
    for distance in (3, 4):
        code = HammingCode(len(data), distance)
        sent = code.encode(data)
        cases = []
        for count in (0, 1, 2):
            positions = tuple(sorted(rng.sample(range(code.n), count)))
            received = flip_bits(sent, positions)
            result = code.decode(received)
            recalc = code.encode(received[:code.k])[code.k:]
            cases.append({
                'errors': count, 'injected_positions_1based': [p + 1 for p in positions],
                'Xk': bit_string(data), 'Xr': bit_string(sent[code.k:]),
                'Xn': bit_string(sent), 'Yk': bit_string(received[:code.k]),
                'Yr': bit_string(received[code.k:]), 'Yn': bit_string(received),
                'recomputed_check_bits': bit_string(recalc),
                # The primary matrix and S are canonical, so S = Yr XOR Xr'.
                # SECDED decisions use the equivalent extended coordinates.
                'S': bit_string(tuple(a ^ b for a, b in zip(received[code.k:], recalc))),
                'S_extended': bit_string(result.syndrome), 'En': bit_string(result.error_vector),
                'inferred_positions_1based': [p + 1 for p in result.error_positions],
                'Y_corrected': bit_string(result.corrected), 'status': result.status,
                'restored': result.corrected == sent,
            })
        # Exhaustive research is useful for short messages, but must not make
        # normal arbitrary-length file processing quadratic/cubic in length.
        exhaustive = code.n <= 256
        research_rng = Random(seed + distance)
        single_positions = range(code.n) if exhaustive else research_rng.sample(range(code.n), 64)
        if exhaustive:
            double_positions = tuple(combinations(range(code.n), 2))
        else:
            pairs = set()
            while len(pairs) < 128:
                pairs.add(tuple(sorted(research_rng.sample(range(code.n), 2))))
            double_positions = tuple(sorted(pairs))
        singles = sum(
            code.decode(flip_bits(sent, (i,))).corrected == sent for i in single_positions
        )
        doubles_detected = sum(
            code.decode(flip_bits(sent, pair)).status == 'detected_double'
            for pair in double_positions
        )
        traces.append({
            'k': code.k, 'r': code.r, 'n': code.n, 'distance': distance,
            'H': code.canonical_H, 'H_canonical': code.canonical_H, 'H_extended': code.H,
            'rate': code.k / code.n, 'relative_redundancy': code.r / code.n,
            'cases': cases, 'single_cases': len(single_positions), 'singles_restored': singles,
            'double_cases': len(double_positions),
            'possible_single_cases': code.n, 'possible_double_cases': code.n * (code.n - 1) // 2,
            'verification_mode': 'exhaustive' if exhaustive else 'sampled',
            'doubles_identified_as_double': doubles_detected,
        })
    return {'source_text': text, 'encoding': 'UTF-8', 'seed': seed, 'codes': traces}
