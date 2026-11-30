"""Декодер по таблице смежных классов (лидер минимального веса)."""
from utils import xor, weight

class CosetLeaderDecoder:
    def __init__(self, code_words: list[list[int]]):
        self.n = len(code_words[0])
        self.code_words = [tuple(w) for w in code_words]
        self._build_table()

    def _build_table(self):
        used = set()
        self.leader_of = {}
        from itertools import product
        all_vecs = sorted(product([0, 1], repeat=self.n), key=weight)
        for v in all_vecs:
            if v in used:
                continue
            for c in self.code_words:
                w = tuple(xor(list(v), list(c)))
                if w in used:
                    continue
                used.add(w)
                self.leader_of[w] = v

    def decode(self, received: list[int]) -> tuple[list[int], bool]:
        v = tuple(received)
        if v not in self.leader_of:
            return list(received), False
        leader = self.leader_of[v]
        corrected = xor(list(v), list(leader))
        return corrected, weight(list(leader)) == 0