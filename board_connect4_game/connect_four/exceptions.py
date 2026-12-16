class GameError(Exception):
    """Base class for rule violations."""


class WrongTurnError(GameError):
    """Raised when the same player plays twice in a row."""


class InvalidMoveError(GameError):
    """Raised when the column is out of range or already full."""