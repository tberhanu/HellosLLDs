from .constants import COLS, EMPTY, ROWS, WIN_LENGTH
from .exceptions import InvalidMoveError
from .player import Player


class Board:
    def __init__(self, rows: int = ROWS, cols: int = COLS):
        self.rows = rows
        self.cols = cols
        self.grid = [[EMPTY for _ in range(cols)] for _ in range(rows)]

    def __str__(self) -> str:
        header = " ".join(str(c + 1) for c in range(self.cols))
        body = "\n".join(" ".join(row) for row in self.grid)
        return f"{header}\n{body}"

    def drop_piece(self, col: int, player: Player) -> int:
        """Place the piece in the lowest empty row of col (0-indexed).
        Return the row used. Raise InvalidMoveError if col is invalid or full."""
        if not 0 <= col < self.cols:
            raise InvalidMoveError(f"Column {col} is out of range")

        for row in range(self.rows - 1, -1, -1):
            if self.grid[row][col] == EMPTY:
                self.grid[row][col] = player.symbol
                return row

        raise InvalidMoveError(f"Column {col} is full")

    def is_full(self) -> bool:
        """Return True if no empty cells remain."""
        return all(cell != EMPTY for row in self.grid for cell in row)

    def has_winner(self, row: int, col: int) -> bool:
        """Return True if the piece at (row, col) is part of a line of
        WIN_LENGTH or more (horizontal, vertical, or diagonal)."""
        if self.grid[row][col] == EMPTY:
            return False

        # horizontal, vertical, and the two diagonals
        for d_row, d_col in [(0, 1), (1, 0), (1, 1), (1, -1)]:
            # the piece itself + matches on one side + matches on the other
            count = (
                1
                + self._count_matches(row, col, d_row, d_col)
                + self._count_matches(row, col, -d_row, -d_col)
            )
            if count >= WIN_LENGTH:
                return True
        return False

    def _count_matches(self, row: int, col: int, d_row: int, d_col: int) -> int:
        """Count same-color pieces next to (row, col) in one direction,
        stopping at the first different cell or the edge of the board."""
        symbol = self.grid[row][col]
        count = 0
        row, col = row + d_row, col + d_col
        while (
            0 <= row < self.rows
            and 0 <= col < self.cols
            and self.grid[row][col] == symbol
        ):
            count += 1
            row, col = row + d_row, col + d_col
        return count
