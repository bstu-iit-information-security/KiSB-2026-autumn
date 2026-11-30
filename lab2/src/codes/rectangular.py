"""Прямоугольный итеративный код: k = rows*cols."""
from __future__ import annotations
from utils import parity

class RectangularCode:
    def __init__(self, rows: int, cols: int):
        self.rows = rows
        self.cols = cols
        self.k = rows * cols
        self.n = self.k + rows + cols + 1

    def encode(self, message: list[int]) -> list[int]:
        assert len(message) == self.k
        grid = [message[i * self.cols : (i + 1) * self.cols] for i in range(self.rows)]
        row_par = [parity(row) for row in grid]
        col_par = [parity([grid[i][j] for i in range(self.rows)]) for j in range(self.cols)]
        total = parity(message)
        return list(message) + row_par + col_par + [total]

    def decode(self, received: list[int]) -> tuple[list[int], bool]:
        info = received[: self.k]
        row_par = received[self.k : self.k + self.rows]
        col_par = received[self.k + self.rows : self.k + self.rows + self.cols]
        total = received[-1]

        grid = [info[i * self.cols : (i + 1) * self.cols] for i in range(self.rows)]
        calc_row = [parity(row) for row in grid]
        calc_col = [parity([grid[i][j] for i in range(self.rows)]) for j in range(self.cols)]
        calc_total = parity(info)

        srow = [a ^ b for a, b in zip(row_par, calc_row)]
        scol = [a ^ b for a, b in zip(col_par, calc_col)]
        stotal = total ^ calc_total

        n_errors = sum(srow) + sum(scol) + stotal
        if n_errors == 0:
            return info, True

        if sum(srow) == 1 and sum(scol) == 1:
            i = srow.index(1)
            j = scol.index(1)
            corrected = info[:]
            corrected[i * self.cols + j] ^= 1
            if self._verify(corrected):
                return corrected, True
        return info, False

    def _verify(self, info: list[int]) -> bool:
        grid = [info[i * self.cols : (i + 1) * self.cols] for i in range(self.rows)]
        for row in grid:
            if parity(row) != 0:
                return False
        for j in range(self.cols):
            if parity([grid[i][j] for i in range(self.rows)]) != 0:
                return False
        return parity(info) == 0