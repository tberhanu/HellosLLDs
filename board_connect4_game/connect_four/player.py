from .color import Color


class Player:
    def __init__(self, name: str, color: Color):
        self.name = name
        self.color = color

    @property
    def symbol(self) -> str:
        return self.color.value