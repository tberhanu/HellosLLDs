from LLDS.LLD.connect_four.constants import EMPTY


def place(board, player, cells):
    """Put player's symbol directly on the grid at (row, col) positions.
    Bypasses drop_piece so win-detection tests don't depend on it."""
    for row, col in cells:
        board.grid[row][col] = player.symbol


def load_layout(board, layout):
    """Fill the grid from strings, top row first. '.' means empty."""
    for r, line in enumerate(layout):
        for c, ch in enumerate(line):
            board.grid[r][c] = EMPTY if ch == "." else ch