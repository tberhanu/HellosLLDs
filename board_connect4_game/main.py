from LLDS.LLD.connect_four import Color, Game, Player


def main() -> None:
    player1 = Player("Player 1", Color.GREEN)
    player2 = Player("Player 2", Color.RED)
    Game(player1, player2).run()


if __name__ == "__main__":
    main()