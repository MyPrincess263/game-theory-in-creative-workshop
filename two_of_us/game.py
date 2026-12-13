import sys
import pygame
from settings import *
from audio import AudioManager


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.window = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.audio = AudioManager()
        from scenes.title import TitleScene
        self.stack = [TitleScene(self)]

    def push(self, scene):
        self.stack.append(scene)

    def pop(self):
        if len(self.stack) > 1:
            self.stack.pop()

    def change_scene(self, scene):
        self.stack = [scene]

    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                self.stack[-1].handle_event(e)
            self.stack[-1].update(dt)
            self.audio.update(dt)
            start = max(i for i, sc in enumerate(self.stack) if not sc.overlay)
            for sc in self.stack[start:]:
                sc.draw(self.window)
            pygame.display.flip()
