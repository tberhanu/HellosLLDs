import secrets
import string
from abc import ABC, abstractmethod


class KeyCodeGenerator(ABC):
    @abstractmethod
    def generate(self) -> str:
        """Return a new key code. The station ensures it is not already in use."""


class RandomKeyCodeGenerator(KeyCodeGenerator):
    """Generates random numeric codes from a secure source."""

    def __init__(self, length: int = 6) -> None:
        self._length = length

    def generate(self) -> str:
        return "".join(secrets.choice(string.digits) for _ in range(self._length))
