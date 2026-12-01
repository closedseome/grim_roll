import pygame
import sys

from entities import Player, Enemy
from cards import build_starting_deck, build_starting_hand
from engine import (
    BattleEngine,
    GameError,
    NoDiceSelectedError,
    InvalidDiceForCardError,
    GameOverError,
)
from ui import GraphicalUI


def create_game() -> BattleEngine:
    player = Player(name="Искатель", max_hp=50)

    # Новая система карт: колода из реестра, стартовая рука в player.deck
    # (ui.py рисует именно player.deck). 3 карты — чтобы помещались в окно.
    deck = build_starting_deck()
    player.deck = build_starting_hand(deck, hand_size=3)

    enemies = [
        Enemy(name="Скелет-воин", max_hp=20, base_damage=5),
        Enemy(name="Темный рыцарь", max_hp=30, base_damage=7),
        Enemy(name="Некромант (Босс)", max_hp=45, base_damage=9),
    ]

    return BattleEngine(player, enemies)


def main():
    ui = GraphicalUI(width=900, height=600)
    engine = create_game()
    clock = pygame.time.Clock()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                try:
                    ui.handle_click(event.pos, engine)
                except NoDiceSelectedError as e:
                    engine.status_message = str(e)
                except InvalidDiceForCardError as e:
                    engine.status_message = str(e)
                except GameOverError as e:
                    engine.status_message = str(e)
                except GameError as e:
                    engine.status_message = f"Ошибка: {e}"

            # Рестарт игры на клавишу R после победы или поражения
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                if engine.game_state in ("VICTORY", "GAME_OVER"):
                    engine = create_game()

        ui.draw(engine)
        clock.tick(60)


if __name__ == "__main__":
    main()