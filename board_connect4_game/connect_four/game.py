from typing import Optional

from .board import Board
from .exceptions import GameError, InvalidMoveError, WrongTurnError
from .player import Player
from .status import GameStatus


class Game:
    def __init__(self, player1: Player, player2: Player):
        self.board = Board()
        self.players = (player1, player2)
        self.last_player: Optional[Player] = None
        self.status = GameStatus.IN_PROGRESS
        self.winner: Optional[Player] = None

    def play(self, player: Player, col: int) -> GameStatus:
        """Drop player's piece in col and update the game state.
        Raise WrongTurnError if player also made the last move,
        or GameError if the game is already over.
        Return the new GameStatus."""
        if self.status != GameStatus.IN_PROGRESS:
            raise GameError("The game is already over")
        if player is self.last_player:
            raise WrongTurnError(f"{player.name} played the last move")

        row = self.board.drop_piece(col, player)
        self.last_player = player  # switch turns, only after a valid move

        # check the win first: the last piece can fill the board and win
        if self.board.has_winner(row, col):
            self.status = GameStatus.WIN
            self.winner = player
        elif self.board.is_full():
            self.status = GameStatus.DRAW

        return self.status

    def run(self) -> None:
        """Interactive loop: alternate turns, print the board, announce result."""
        player, opponent = self.players

        while self.status == GameStatus.IN_PROGRESS:
            print(f"\n{self.board}\n")
            choice = input(
                f"{player.name} ({player.symbol}), "
                f"choose a column (1-{self.board.cols}): "
            )
            try:
                self.play(player, int(choice) - 1)  # shown 1-based, stored 0-based
            except ValueError:
                print("Please enter a number.")
            except InvalidMoveError:
                print("That column is full or out of range. Try again.")
            else:
                player, opponent = opponent, player

        print(f"\n{self.board}\n")
        if self.winner:
            print(f"{self.winner.name} wins!")
        else:
            print("It's a draw!")
