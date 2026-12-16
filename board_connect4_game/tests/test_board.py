import copy

import pytest

from LLDS.LLD.connect_four import Board, InvalidMoveError
from LLDS.LLD.connect_four.constants import COLS, EMPTY, ROWS
from LLDS.LLD.tests.helpers import place


class TestNewBoard:
    def test_has_default_dimensions(self, board):
        assert board.rows == ROWS == 6
        assert board.cols == COLS == 7
        assert len(board.grid) == 6
        assert all(len(row) == 7 for row in board.grid)

    def test_every_cell_is_empty(self, board):
        assert all(cell == EMPTY for row in board.grid for cell in row)


class TestDropPiece:
    def test_piece_lands_on_the_bottom_row(self, board, green):
        row = board.drop_piece(3, green)
        assert row == board.rows - 1
        assert board.grid[board.rows - 1][3] == green.symbol

    def test_next_piece_stacks_on_top(self, board, green, red):
        board.drop_piece(3, green)
        row = board.drop_piece(3, red)
        assert row == board.rows - 2
        assert board.grid[board.rows - 2][3] == red.symbol

    def test_columns_are_independent(self, board, green, red):
        board.drop_piece(0, green)
        board.drop_piece(1, red)
        assert board.grid[board.rows - 1][0] == green.symbol
        assert board.grid[board.rows - 1][1] == red.symbol

    def test_full_column_raises(self, board, green, red):
        for i in range(board.rows):
            board.drop_piece(2, green if i % 2 == 0 else red)
        with pytest.raises(InvalidMoveError):
            board.drop_piece(2, green)

    @pytest.mark.parametrize("col", [-1, 7, 100])
    def test_out_of_range_column_raises(self, board, green, col):
        with pytest.raises(InvalidMoveError):
            board.drop_piece(col, green)

    def test_rejected_drop_leaves_board_unchanged(self, board, green):
        before = copy.deepcopy(board.grid)
        with pytest.raises(InvalidMoveError):
            board.drop_piece(99, green)
        assert board.grid == before


class TestIsFull:
    def test_new_board_is_not_full(self, board):
        assert board.is_full() is False

    def test_board_with_one_empty_cell_is_not_full(self, board, green):
        for row in range(board.rows):
            for col in range(board.cols):
                board.grid[row][col] = green.symbol
        board.grid[0][0] = EMPTY
        assert board.is_full() is False

    def test_board_with_no_empty_cells_is_full(self, green, red):
        small = Board(rows=2, cols=2)
        for col in range(2):
            small.drop_piece(col, green)
            small.drop_piece(col, red)
        assert small.is_full() is True


WINNING_LINES = {
    "horizontal-left": [(5, 0), (5, 1), (5, 2), (5, 3)],
    "horizontal-right-edge": [(5, 3), (5, 4), (5, 5), (5, 6)],
    "vertical": [(2, 0), (3, 0), (4, 0), (5, 0)],
    "diagonal-rising": [(5, 0), (4, 1), (3, 2), (2, 3)],
    "diagonal-falling": [(2, 0), (3, 1), (4, 2), (5, 3)],
}


class TestHasWinner:
    @pytest.mark.parametrize(
        "cells", WINNING_LINES.values(), ids=WINNING_LINES.keys()
    )
    def test_four_in_a_line_wins(self, board, green, cells):
        place(board, green, cells)
        # any piece in the line could have been the last one dropped
        assert all(board.has_winner(row, col) for row, col in cells)

    def test_more_than_four_still_wins(self, board, green):
        place(board, green, [(5, c) for c in range(5)])
        assert board.has_winner(5, 2) is True

    @pytest.mark.parametrize(
        "cells",
        [
            [(5, 0), (5, 1), (5, 2)],
            [(3, 0), (4, 0), (5, 0)],
            [(5, 0), (4, 1), (3, 2)],
        ],
        ids=["three-horizontal", "three-vertical", "three-diagonal"],
    )
    def test_three_in_a_line_does_not_win(self, board, green, cells):
        place(board, green, cells)
        assert not any(board.has_winner(row, col) for row, col in cells)

    def test_line_broken_by_opponent_does_not_win(self, board, green, red):
        place(board, green, [(5, 0), (5, 1), (5, 3), (5, 4)])
        place(board, red, [(5, 2)])
        assert not any(board.has_winner(5, col) for col in range(5))

    def test_four_of_one_color_is_not_a_win_for_the_other(self, board, green, red):
        place(board, green, WINNING_LINES["horizontal-left"])
        place(board, red, [(4, 0)])
        assert board.has_winner(4, 0) is False

    def test_empty_board_has_no_winner(self, board):
        assert board.has_winner(5, 0) is False