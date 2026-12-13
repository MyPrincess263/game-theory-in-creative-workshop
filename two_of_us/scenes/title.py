import sys
import pygame
from settings import *
from scenes.base import Scene
from sprites import draw_text
from entities import Character
from ui import Menu, MenuItem
import save


TITLE_COL = (200, 62, 120); MENU_COL = (110, 90, 130)
#TITLE_COL = (46, 110, 140); MENU_COL = (96, 100, 130)
#TITLE_COL = (112, 64, 160); MENU_COL = (120, 104, 150)

def make_title_bg():
    bg = pygame.Surface((W, H))
    top, bottom = (196, 184, 232), (255, 214, 214)   # lavande -> rose pêche
    for y in range(250):
        k = y / 250
        pygame.draw.line(bg, tuple(int(top[i] + (bottom[i] - top[i]) * k) for i in range(3)), (0, y), (W, y))
    pygame.draw.rect(bg, (186, 228, 206), (0, 250, W, H - 250))   # sol vert menthe
    for x in range(0, W, 40):
        pygame.draw.line(bg, (160, 208, 186), (x, 250), (x, H))
    pygame.draw.line(bg, (160, 208, 186), (0, 250), (W, 250), 3)
    return bg


class TitleScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        from scenes.apartment import ApartmentScene
        from scenes.menus import SettingsScene
        self.t = 0.0
        game.audio.play_music("menu", start=20)
        self.bg = make_title_bg()
        self.emma = Character("emma", 270, 262)
        self.adam = Character("adam", 372, 262)
        def new():
            game.audio.play_sfx("start")
            save.delete()
            game.change_scene(ApartmentScene(game))
        items = []
        if save.exists():
            data = save.load()
            if data:
                items.append(MenuItem("Continue", on_select=lambda: game.change_scene(ApartmentScene(game, load=data))))
        items.append(MenuItem("New Game", on_select=new))
        self.menu = Menu(items + [
            MenuItem("Settings", on_select=lambda: game.push(SettingsScene(game))),
            MenuItem("Exit", on_select=lambda: (pygame.quit(), sys.exit())),
        ], y=160, gap=30, size=28, col=MENU_COL, sel_col=TITLE_COL)

    def handle_event(self, e):
        self.menu.handle_event(e)

    def update(self, dt):
        self.t += dt
        for c in (self.emma, self.adam):
            c.dir = "down"
            c.update(dt, None, "happy")

    def draw(self, s):
        s.blit(self.bg, (0, 0))
        draw_text(s, "Two of Us", (W // 2, 54), 74, TITLE_COL, "center")
        draw_text(s, "The Shared Space", (W // 2, 100), 28, TITLE_COL, "center")
        self.emma.draw(s)
        self.adam.draw(s)
        self.menu.draw(s)
        draw_text(s, "Move: WASD / ZQSD / arrows   Interact: E   Journal: J   Pause: Esc", (W // 2, H - 14), 17, COL_TEXT, "center", max_w=W - 16)
