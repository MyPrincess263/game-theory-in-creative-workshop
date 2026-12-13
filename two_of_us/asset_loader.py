"""Chargeur d'assets OPTIONNELS. Si un fichier n'existe pas -> None, et le jeu
utilise ses graphismes dessines par code. Aucun fichier n'est jamais obligatoire."""
from pathlib import Path
import pygame

IMG_DIR = Path(__file__).parent / "assets" / "images"
CHAR_FRAME = (28, 42)      # taille a l'ecran d'un personnage (largeur, hauteur) ; pieds = bas-centre


class Assets:
    def __init__(self):
        self._img = {}
        self._sheets = {}

    def image(self, rel):
        if rel not in self._img:
            surf = None
            p = IMG_DIR / rel
            if p.exists():
                try:
                    surf = pygame.image.load(str(p)).convert_alpha()
                except pygame.error:
                    surf = None
            self._img[rel] = surf
        return self._img[rel]

    def scaled(self, rel, size):
        """Image redimensionnee a 'size' (logique 640x360). Fournis tes images en HAUTE resolution : elles sont reduites ici."""
        k = (rel, size)
        if k not in self._img:
            img = self.image(rel)
            self._img[k] = pygame.transform.smoothscale(img, size) if img else None
        return self._img[k]

    def sheet(self, key):
        """characters/<key>.png : grille 4x4, lignes = bas, gauche, droite, haut ; colonnes = 4 frames."""
        if key not in self._sheets:
            img = self.image(f"characters/{key}.png")
            frames = None
            if img:
                fw, fh = img.get_width() // 4, img.get_height() // 4
                frames = {}
                for row, d in enumerate(("down", "left", "right", "up")):
                    frames[d] = [pygame.transform.smoothscale(img.subsurface((c * fw, row * fh, fw, fh)), CHAR_FRAME) for c in range(4)]
            self._sheets[key] = frames
        return self._sheets[key]


assets = Assets()
