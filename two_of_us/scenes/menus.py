import pygame
from settings import *
from scenes.base import Scene
from sprites import draw_text
from ui import Menu, MenuItem


class SettingsScene(Scene):
    overlay = True

    def __init__(self, game):
        super().__init__(game)
        a = game.audio
        self.menu = Menu([
            MenuItem(lambda: f"Music volume: {int(a.music_vol * 100)}%", on_adjust=lambda d: a.set_music(a.music_vol + 0.1 * d)),
            MenuItem(lambda: f"Voice volume: {int(a.voice_vol * 100)}%", on_adjust=lambda d: a.set_voice(a.voice_vol + 0.1 * d)),
            MenuItem(lambda: f"Effects volume: {int(a.sfx_vol * 100)}%", on_adjust=lambda d: (a.set_sfx(a.sfx_vol + 0.1 * d), a.play_sfx("pop"))),
            MenuItem(lambda: f"Voice: {'ON' if a.voice_enabled else 'OFF'} (text stays)", on_select=a.toggle_voice, on_adjust=lambda d: a.toggle_voice()),
            MenuItem("Fullscreen (F11)", on_select=pygame.display.toggle_fullscreen),
            MenuItem("Back", on_select=game.pop),
        ], y=120, gap=32, size=26)

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.game.audio.play_sfx("back")
            self.game.pop()
        else:
            self.menu.handle_event(e)

    def draw(self, s):
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((20, 14, 22, 215))
        s.blit(dim, (0, 0))
        draw_text(s, "Settings", (W // 2, 60), 44, COL_ACCENT, "center")
        self.menu.draw(s)


class PauseScene(Scene):
    overlay = True

    def __init__(self, game):
        super().__init__(game)
        def open_journal():
            from scenes.journal import JournalScene
            game.pop()
            game.push(JournalScene(game, game.stack[-1].state))

        def to_title():
            from scenes.title import TitleScene
            game.change_scene(TitleScene(game))
        self.menu = Menu([
            MenuItem("Resume", on_select=game.pop),
            MenuItem("Journal", on_select=open_journal),
            MenuItem("Settings", on_select=lambda: game.push(SettingsScene(game))),
            MenuItem("Main menu", on_select=to_title),
        ], y=135, gap=38, size=32)

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.game.audio.play_sfx("back")
            self.game.pop()
        else:
            self.menu.handle_event(e)

    def draw(self, s):
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((20, 14, 22, 170))
        s.blit(dim, (0, 0))
        draw_text(s, "Paused", (W // 2, 90), 52, COL_ACCENT, "center")
        self.menu.draw(s)
