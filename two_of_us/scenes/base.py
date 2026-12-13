class Scene:
    overlay = False   # True : la scene du dessous reste visible (menu pause...)

    def __init__(self, game):
        self.game = game

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, surface):
        pass
