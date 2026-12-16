import pytest

from LLDS.LLD.connect_four import GameStatus, InvalidMoveError, WrongTurnError
from LLD.ConnectFour.tests.helpers import load_layout

# A completely filled 6x7 board with no four in a row for either color,
# except the top-left cell, which is left empty for the final move.
ALMOST_DRAW = [
    ".RGRGRG",
    "GRGRGRG",
    "RGRGRGR",
    "RGRGRGR",
    "GRGRGRG",
    "GRGRGRG",
]


class TestNewGame:
    def test_starts_in_progress_with_no_winner(self, game):
        assert game.status == GameStatus.IN_PROGRESS
        assert game.winner is None
        assert game.last_player is None


class TestPlay:
    def test_play_drops_the_piece_and_stays_in_progress(self, game, green):
        status = game.play(green, 3)
        assert status == GameStatus.IN_PROGRESS
        assert game.board.grid[game.board.rows - 1][3] == green.symbol

    def test_players_can_alternate(self, game, green, red):
        game.play(green, 0)
        game.play(red, 1)
        game.play(green, 2)
        assert game.board.grid[game.board.rows - 1][1] == red.symbol

    def test_same_player_twice_in_a_row_raises(self, game, green):
        game.play(green, 0)
        with pytest.raises(WrongTurnError):
            game.play(green, 1)

    def test_wrong_turn_does_not_change_the_board(self, game, green):
        game.play(green, 0)
        with pytest.raises(WrongTurnError):
            game.play(green, 1)
        assert game.board.grid[game.board.rows - 1][1] == "."

    def test_invalid_move_does_not_use_up_the_turn(self, game, green, red):
        with pytest.raises(InvalidMoveError):
            game.play(green, 99)
        game.play(green, 0)  # must not raise WrongTurnError


class TestWin:
    def test_vertical_four_wins(self, game, green, red):
        for _ in range(3):
            game.play(green, 0)
            game.play(red, 1)
        status = game.play(green, 0)
        assert status == GameStatus.WIN
        assert game.status == GameStatus.WIN
        assert game.winner is green

    def test_horizontal_four_wins(self, game, green, red):
        for col in range(3):
            game.play(green, col)
            game.play(red, col)
        status = game.play(green, 3)
        assert status == GameStatus.WIN
        assert game.winner is green

    def test_red_can_win_too(self, game, green, red):
        game.play(green, 6)
        for _ in range(3):
            game.play(red, 0)
            game.play(green, 1)
        status = game.play(red, 0)
        assert status == GameStatus.WIN
        assert game.winner is red


class TestDraw:
    def test_full_board_without_a_winner_is_a_draw(self, game, green, red):
        load_layout(game.board, ALMOST_DRAW)
        game.last_player = red
        status = game.play(green, 0)
        assert status == GameStatus.DRAW
        assert game.status == GameStatus.DRAW
        assert game.winner is None