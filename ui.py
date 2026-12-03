import os
import pygame
from engine import BattleEngine

BG_COLOR = (25, 25, 35)
CARD_COLOR = (45, 50, 65)
CARD_HOVER = (65, 72, 95)
DICE_COLOR = (230, 230, 235)
DICE_SELECTED = (255, 200, 50)
TEXT_COLOR = (240, 240, 240)
ACCENT_RED = (200, 60, 60)
ACCENT_BLUE = (60, 140, 220)
BTN_COLOR = (70, 160, 90)
ASSETS_DIR = "assets"


class GraphicalUI:
    def __init__(self, width: int = 1000, height: int = 600):
        pygame.init()
        self.width = 1500
        self.height = 900
        self.window_size = (width, height)
        self.fullscreen = False
        self.screen = pygame.display.set_mode(self.window_size)
        self.canvas = pygame.Surface((self.width, self.height))
        pygame.display.set_caption("GRIM ROLL")

        self.font_large = pygame.font.SysFont("arial", 26, bold=True)
        self.font_med = pygame.font.SysFont("arial", 21)
        self.font_card_title = pygame.font.SysFont("arial", 19, bold=True)
        self.font_hud_title = pygame.font.SysFont("arial", 18, bold=True)
        self.font_hud_stat = pygame.font.SysFont("arial", 14)
        self.font_small = pygame.font.SysFont("arial", 14)

        self.sprite_size = (280, 280)

        # Загружаем графику (если файла пока нет — вернётся None и ничего не сломается)
        self.bg_image = self._load_image("bg.png", size=(self.width, self.height), convert_alpha=False)
        self.player_sprite = self._load_image("player.png", size=self.sprite_size, convert_alpha=True)
        self.default_enemy_sprite = self._load_image("enemy.png", size=self.sprite_size, convert_alpha=True)
        self.enemy_sprites: dict[str, pygame.Surface | None] = {}

        # Прямоугольники для отслеживания кликов
        self.dice_rects = []
        self.card_rects = []
        self.end_turn_rect = pygame.Rect(0, 0, 210, 48)
        self.end_turn_rect.center = (self.width // 2, self.height - 36)

    def toggle_fullscreen(self):
        """Переключает полноэкранный режим по F11."""
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode(self.window_size)

    def _load_image(
        self,
        filename: str,
        size: tuple[int, int] | None = None,
        convert_alpha: bool = True,
    ) -> pygame.Surface | None:
        """Безопасно загружает картинку из папки assets и подгоняет размер."""
        path = os.path.join(ASSETS_DIR, filename)
        if not os.path.isfile(path):
            return None
        try:
            img = pygame.image.load(path)
            img = img.convert_alpha() if convert_alpha else img.convert()
            if size is not None:
                img = pygame.transform.smoothscale(img, size)
            return img
        except pygame.error:
            return None

    def _get_enemy_sprite(self, enemy_name: str) -> pygame.Surface | None:
        """Ищет спрайт под имя врага (например, assets/marrow.png), иначе берёт enemy.png."""
        key = enemy_name.strip().lower().replace(" ", "_")
        if key not in self.enemy_sprites:
            self.enemy_sprites[key] = self._load_image(
                f"{key}.png", size=self.sprite_size, convert_alpha=True
            )
        return self.enemy_sprites[key] or self.default_enemy_sprite

    def draw(self, engine: BattleEngine):
        if self.bg_image is not None:
            self.canvas.blit(self.bg_image, (0, 0))
        else:
            self.canvas.fill(BG_COLOR)

        mouse_pos = self._to_canvas_pos(pygame.mouse.get_pos())

        # 1. Верхняя панель: этап слева, подсказка строго по центру сверху
        stage_text = self.font_med.render(
            f"Этап: {engine.current_enemy_idx + 1} / {len(engine.enemies)}", True, TEXT_COLOR
        )
        self.canvas.blit(stage_text, (40, 22))

        msg_text = self.font_med.render(engine.status_message, True, DICE_SELECTED)
        msg_rect = msg_text.get_rect(center=(self.width // 2, 34))
        self.canvas.blit(msg_text, msg_rect)

        # 2. Персонажи симметрично относительно центра экрана
        enemy_sprite = self._get_enemy_sprite(engine.enemy.name)
        player_center_x = int(self.width * 0.25)
        enemy_center_x = int(self.width * 0.75)
        entities_y = 92

        self._draw_entity(
            engine.player,
            center_x=player_center_x,
            y=entities_y,
            color=ACCENT_BLUE,
            sprite=self.player_sprite,
        )
        self._draw_entity(
            engine.enemy,
            center_x=enemy_center_x,
            y=entities_y,
            color=ACCENT_RED,
            sprite=enemy_sprite,
        )

        # 3. Кубики по центру окна под персонажами
        self.dice_rects.clear()
        dice_size = 56
        dice_gap = 18
        dice_count = len(engine.dice_pool)
        if dice_count > 0:
            total_dice_w = dice_count * dice_size + (dice_count - 1) * dice_gap
            start_dice_x = (self.width - total_dice_w) // 2
            dice_y = 480

            for i, val in enumerate(engine.dice_pool):
                rect = pygame.Rect(
                    start_dice_x + i * (dice_size + dice_gap),
                    dice_y,
                    dice_size,
                    dice_size,
                )
                self.dice_rects.append(rect)

                color = DICE_SELECTED if i == engine.selected_dice_idx else DICE_COLOR
                pygame.draw.rect(self.canvas, color, rect, border_radius=10)

                val_surf = self.font_large.render(str(val), True, (20, 20, 20))
                val_rect = val_surf.get_rect(center=rect.center)
                self.canvas.blit(val_surf, val_rect)

        # 4. Карты покомпактнее внизу экрана
        self.card_rects.clear()
        card_w, card_h = 205, 185
        spacing = 22
        deck_len = len(engine.player.deck)
        if deck_len > 0:
            total_w = deck_len * card_w + (deck_len - 1) * spacing
            start_card_x = (self.width - total_w) // 2
            cards_y = 562

            for i, card in enumerate(engine.player.deck):
                rect = pygame.Rect(
                    start_card_x + i * (card_w + spacing),
                    cards_y,
                    card_w,
                    card_h,
                )
                self.card_rects.append(rect)

                color = CARD_HOVER if rect.collidepoint(mouse_pos) else CARD_COLOR
                pygame.draw.rect(self.canvas, color, rect, border_radius=12)
                pygame.draw.rect(self.canvas, (100, 110, 140), rect, width=2, border_radius=12)

                name_surf = self.font_card_title.render(card.name, True, TEXT_COLOR)
                cond_surf = self.font_small.render(f"[{card.condition_desc}]", True, DICE_SELECTED)
                self.canvas.blit(name_surf, (rect.x + 14, rect.y + 14))
                self.canvas.blit(cond_surf, (rect.x + 14, rect.y + 42))

                self._draw_wrapped_text(card.description, rect.x + 14, rect.y + 72, card_w - 28)

        # 5. Кнопка "Закончить ход" строго по центру снизу
        pygame.draw.rect(self.canvas, BTN_COLOR, self.end_turn_rect, border_radius=10)
        btn_text = self.font_med.render("Конец хода", True, TEXT_COLOR)
        self.canvas.blit(btn_text, btn_text.get_rect(center=self.end_turn_rect.center))

        # Масштабируем виртуальный холст под текущий размер окна/экрана
        out_w, out_h = self.screen.get_size()
        if (out_w, out_h) != (self.width, self.height):
            scaled = pygame.transform.smoothscale(self.canvas, (out_w, out_h))
            self.screen.blit(scaled, (0, 0))
        else:
            self.screen.blit(self.canvas, (0, 0))

        pygame.display.flip()

    def _draw_entity(
        self,
        entity,
        center_x: int,
        y: int,
        color: tuple,
        sprite: pygame.Surface | None = None,
    ):
        """Сверху — компактная плашка с именем, HP и броней; снизу ровно по центру — спрайт."""
        hud_w, hud_h = 210, 68
        hud_x = center_x - hud_w // 2
        hud_box = pygame.Rect(hud_x, y, hud_w, hud_h)

        pygame.draw.rect(self.canvas, (28, 30, 42), hud_box, border_radius=10)
        pygame.draw.rect(self.canvas, color, hud_box, width=2, border_radius=10)

        name_surf = self.font_hud_title.render(entity.name, True, TEXT_COLOR)
        hp_surf = self.font_hud_stat.render(f"HP: {entity.hp} / {entity.max_hp}", True, color)
        block_surf = self.font_hud_stat.render(f"Броня: {entity.block}", True, (180, 200, 255))

        self.canvas.blit(name_surf, (hud_x + 12, y + 7))
        self.canvas.blit(hp_surf, (hud_x + 12, y + 30))
        self.canvas.blit(block_surf, (hud_x + 12, y + 48))

        sprite_w, sprite_h = self.sprite_size
        sprite_x = center_x - sprite_w // 2
        sprite_y = y + hud_h + 10

        if sprite is not None:
            self.canvas.blit(sprite, (sprite_x, sprite_y))
        else:
            placeholder = pygame.Rect(sprite_x, sprite_y, sprite_w, sprite_h)
            pygame.draw.rect(self.canvas, (38, 40, 52), placeholder, border_radius=12)
            pygame.draw.rect(self.canvas, color, placeholder, width=2, border_radius=12)
            tag = self.font_small.render("Спрайт", True, (170, 175, 190))
            self.canvas.blit(tag, tag.get_rect(center=placeholder.center))

    def _draw_wrapped_text(self, text: str, x: int, y: int, max_width: int):
        """Перенос длинного описания карты по словам."""
        words = text.split(" ")
        lines = []
        current_line = ""
        for word in words:
            test_line = current_line + word + " "
            if self.font_small.size(test_line)[0] <= max_width:
                current_line = test_line
            else:
                lines.append(current_line)
                current_line = word + " "
        lines.append(current_line)

        for i, line in enumerate(lines):
            surf = self.font_small.render(line, True, (200, 200, 210))
            self.canvas.blit(surf, (x, y + i * 18))

    def _to_canvas_pos(self, pos: tuple[int, int]) -> tuple[int, int]:
        """Переводит координаты мыши из окна/экрана в координаты виртуального холста."""
        out_w, out_h = self.screen.get_size()
        if out_w == 0 or out_h == 0:
            return pos
        return (
            int(pos[0] * self.width / out_w),
            int(pos[1] * self.height / out_h),
        )

    def handle_click(self, pos: tuple[int, int], engine: BattleEngine):
        """Передача кликов мыши в движок."""
        mapped_pos = self._to_canvas_pos(pos)

        for i, rect in enumerate(self.dice_rects):
            if rect.collidepoint(mapped_pos):
                engine.select_dice(i)
                return

        for i, rect in enumerate(self.card_rects):
            if rect.collidepoint(mapped_pos):
                engine.try_play_card(i)
                return

        if self.end_turn_rect.collidepoint(mapped_pos):
            engine.end_player_turn()