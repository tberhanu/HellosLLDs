connect_four_project/
├── main.py                  # entry point
├── conftest.py              # empty; lets pytest import the package
├── connect_four/
│   ├── __init__.py          # public exports
│   ├── constants.py         # ROWS, COLS, EMPTY, WIN_LENGTH
│   ├── color.py             # Color enum
│   ├── status.py            # GameStatus enum
│   ├── exceptions.py        # GameError, WrongTurnError, InvalidMoveError
│   ├── player.py            # Player
│   ├── board.py             # Board (stubs: drop_piece, is_full, has_winner)
│   └── game.py              # Game (stubs: play, run)
└── tests/
    └── __init__.py


A few changes beyond the file split:

One class or concept per module, with __init__.py exposing the public API so tests can use from connect_four import Board, Player, ....
Board.__str__ replaces Board.print, so the board returns text instead of printing it. That keeps display out of the game logic and makes output testable.
Board takes optional rows and cols (defaulting to 6 and 7), which makes smaller boards easy to set up in tests, such as a 4-column board for a quick draw scenario.
Player.symbol is a property derived from the color, so it can't drift out of sync.

Run tests from the project root with pytest.