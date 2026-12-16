import pytest

from LLDS.LLD.connect_four import Board, Color, Game, Player


@pytest.fixture
def green():
    return Player("Alice", Color.GREEN)


@pytest.fixture
def red():
    return Player("Bob", Color.RED)


@pytest.fixture
def board():
    return Board()


@pytest.fixture
def game(green, red):
    return Game(green, red)