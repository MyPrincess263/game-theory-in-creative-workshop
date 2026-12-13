"""Audio : voix (une par replique), musique, effets. Un fichier manquant ne plante JAMAIS le jeu.

Dossiers (tous sous assets/audio/) :
    adam/ emma/ narrator/   -> une voix par replique  (nom exact : voir assets_checklist/voice_lines.csv)
    music/                  -> theme.mp3 (jeu), menu.mp3 (menu titre)
    sfx/                    -> effets (liste : tools/sfx_catalogue.py)

Ce module s'occupe de tout ce qui rend le son "propre" :
  - la musique baisse toute seule quand une voix parle (ducking) et change de piste en fondu ;
  - les effets sont regles un par un (SFX_GAIN) et ont des variantes (step_1..step_4 -> "step") ;
  - un effet peut etre differe (delay) pour tomber pile apres un autre ;
  - la voix est lue sur un canal reserve : jamais coupee par un effet.
"""
import math
import random
import time
from array import array
from collections import OrderedDict
from pathlib import Path
import pygame

AUDIO_DIR = Path(__file__).parent / "assets" / "audio"
INSTANCE = None            # le gestionnaire unique (permet sfx("tick") depuis n'importe ou)

# ----------------------------------------------------------------------------- reglages d'equilibre
DEFAULT_MUSIC, DEFAULT_VOICE, DEFAULT_SFX = 0.3, 1.0, 0.6
# Les musiques fournies sont tres fortes (theme : -9.5 LUFS, menu : -12 LUFS avec crete a +2.6 dBFS) : 0.3 les met a ~-20 LUFS,
# au niveau d'un fond de musique sous une voix (~-16 LUFS). Si tu remplaces les musiques, ajuste ici.
DUCK_LEVEL = 0.45          # la musique tombe a 45 % pendant qu'une voix parle
DUCK_ATTACK, DUCK_RELEASE = 10.0, 1.8      # vitesse de descente / remontee (par seconde)
MUSIC_FADE_OUT, MUSIC_FADE_IN = 0.45, 1.2  # secondes

# Gain par effet (0..1), multiplie par le volume "Effects" des reglages. Un son trop fort ? baisse sa ligne.
SFX_GAIN = {
    "blip": .5, "blip_narrator": .5, "blip_emma": .5, "blip_adam": .5,
    "tick": .7, "confirm": .8, "back": .7, "choose": .8, "pause": .8, "page_turn": .9, "journal_write": .8, "card": .8,
    "start": .9, "pop": .9,
    "good": .85, "bad": .85, "clue": .8, "stat_up": .55, "stat_down": .55, "womp": .8, "found": .8, "reveal": .85,
    "drumroll": .8, "caught": .9,
    "heart": .6, "anger": .6, "question": .6, "sweat": .6, "sparkle": .6, "bubbles": .6, "dust": .6, "zzz": .5,
    "step": .55, "tile": .55,
    "interact": .7, "birds": .5,
    # textures douces : plus presentes que le reste
    "paper_rustle": 1.0, "bag_rustle": 1.0, "plastic_rustle": 1.0, "cushion": 1.0, "drawer": 1.0, "phone_buzz": 1.0,
    "fridge_open": 1.0, "box_shuffle": 1.0, "plant_repot": 1.0, "water_pour": 1.0,
    # gros bruits : un peu moins
    "dish_crash": .75, "plant_crash": .75, "door_knock": .8, "couch_stuck": .8, "couch_drag": .8, "power_down": .8,
}
DEFAULT_GAIN = 0.85
STINGERS = {"good", "bad", "found", "womp", "reveal", "caught", "clue"}     # jingles : ils masquent les petits sons de jauge
MIN_GAP = {"blip": .045, "blip_narrator": .045, "blip_emma": .045, "blip_adam": .045, "tick": .05, "step": .1, "tile": .1,
           "stat_up": .4, "stat_down": .4}


def sfx(name, vol=1.0, delay=0.0):
    """Raccourci : joue un effet depuis n'importe quel module (ne fait rien si l'audio est indisponible)."""
    if INSTANCE and name:
        INSTANCE.play_sfx(name, vol, delay)


def stat_feedback(up, down):
    if INSTANCE:
        INSTANCE.stat_feedback(up, down)


def dim_music(level, seconds=None):
    if INSTANCE:
        INSTANCE.dim_music(level)


class AudioManager:
    def __init__(self):
        global INSTANCE
        self.ok = False
        self.channels = 2
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2, 512)
            self.channels = pygame.mixer.get_init()[2]
            pygame.mixer.set_num_channels(24)
            pygame.mixer.set_reserved(1)                 # canal 0 = voix uniquement
            self._voice_ch = pygame.mixer.Channel(0)
            self.ok = True
        except pygame.error:
            print("[audio] mixer indisponible : le jeu tourne sans son.")
        self.music_vol, self.voice_vol, self.sfx_vol = DEFAULT_MUSIC, DEFAULT_VOICE, DEFAULT_SFX
        self.voice_enabled = True
        self._voice = None
        self._sfx = {}              # effets generes par code (repli)
        self._files = {}            # effets : nom -> Sound (ou None)
        self._variants = {}         # "step" -> [Sound, ...]
        self._last_var = {}
        self._voice_cache = OrderedDict()    # les voix sont lourdes (decodees en memoire) : on n'en garde que quelques-unes
        self._last_play = {}
        self._last_stinger = -9.0
        self._sched = []            # effets differes : [secondes restantes, nom, volume]
        # musique
        self._mus_cur, self._mus_req = None, None
        self._mus_fade, self._mus_dim, self._mus_dim_target, self._duck = 1.0, 1.0, 1.0, 1.0
        if self.ok:
            try:
                self._build_sfx()
            except Exception as exc:  # jamais bloquant
                print("[audio] sfx proceduraux ignores:", exc)
        INSTANCE = self

    # ---------- effets generes par code (aucun fichier requis) ----------
    def _tone(self, notes, dur=0.08, vol=0.3, noise=False):
        rate, buf = 44100, array("h")
        for f in notes:
            n = int(rate * dur)
            for i in range(n):
                env = 1 - i / n
                if noise:
                    v = random.uniform(-1, 1)
                else:
                    v = 1 if (i * f / rate) % 1 < 0.5 else -1
                s = int(32767 * vol * env * v)
                for _ in range(self.channels):
                    buf.append(s)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _build_sfx(self):
        self._sfx = {
            "blip": self._tone([900], 0.025, 0.10),
            "tick": self._tone([600], 0.03, 0.15),
            "pop": self._tone([500, 760], 0.05, 0.22),
            "good": self._tone([523, 659, 784], 0.09, 0.22),
            "bad": self._tone([330, 262], 0.13, 0.22),
            "splash": self._tone([1], 0.18, 0.12, noise=True),
        }

    # ---------- boucle : ducking, fondus musicaux, effets differes ----------
    def update(self, dt):
        if not self.ok:
            return
        for s in self._sched:
            s[0] -= dt
        due = [s for s in self._sched if s[0] <= 0]
        if due:
            self._sched = [s for s in self._sched if s[0] > 0]
            for _, name, vol in due:
                self.play_sfx(name, vol)
        talking = self.voice_busy()
        target = DUCK_LEVEL if talking else 1.0
        rate = DUCK_ATTACK if target < self._duck else DUCK_RELEASE
        self._duck += (target - self._duck) * min(1.0, dt * rate)
        self._mus_dim += (self._mus_dim_target - self._mus_dim) * min(1.0, dt * 3.0)
        if self._mus_req:                                   # on baisse l'ancienne piste, puis on lance la nouvelle
            self._mus_fade = max(0.0, self._mus_fade - dt / MUSIC_FADE_OUT)
            if self._mus_fade <= 0.0:
                name, start = self._mus_req
                self._mus_req = None
                pygame.mixer.music.stop()
                self._start_music(name, start)
        else:
            self._mus_fade = min(1.0, self._mus_fade + dt / MUSIC_FADE_IN)
        self._apply_music_volume()

    def _apply_music_volume(self):
        if self.ok:
            pygame.mixer.music.set_volume(max(0.0, min(1.0, self.music_vol * self._duck * self._mus_dim * self._mus_fade)))

    # ---------- effets ----------
    def play_sfx(self, name, vol=1.0, delay=0.0):
        if not self.ok:
            return
        if delay > 0:
            self._sched.append([delay, name, vol])
            return
        snd = self._pick_sfx(name)
        if not snd:
            return
        now = time.monotonic()
        if now - self._last_play.get(name, -9.0) < MIN_GAP.get(name, 0.02):
            return
        self._last_play[name] = now
        gain = SFX_GAIN.get(name, DEFAULT_GAIN)
        snd.set_volume(max(0.0, min(1.0, self.sfx_vol * gain * vol)))
        snd.play()
        if name in STINGERS:
            self._last_stinger = now

    def stat_feedback(self, up, down):
        """Petit ping quand une jauge Amour/Confiance bouge, sauf si un jingle vient de jouer (il dit deja la meme chose)."""
        if time.monotonic() - self._last_stinger < 0.7:
            return
        if down:
            self.play_sfx("stat_down")
        elif up:
            self.play_sfx("stat_up")

    def _pick_sfx(self, name):
        if name not in self._variants:
            found = []
            base = self._file_sound("sfx/" + name)
            if base:
                found = [base]
            else:
                for i in range(1, 10):
                    v = self._file_sound(f"sfx/{name}_{i}")
                    if not v:
                        break
                    found.append(v)
            if not found and name in self._sfx:
                found = [self._sfx[name]]
            if not found and name.startswith("blip_"):       # blip_adam absent -> blip
                alt = self._pick_sfx("blip")
                found = [alt] if alt else []
            self._variants[name] = found
        lst = self._variants[name]
        if not lst:
            return None
        if len(lst) == 1:
            return lst[0]
        idx = random.randrange(len(lst))
        if idx == self._last_var.get(name):                   # jamais deux fois la meme variante de suite
            idx = (idx + 1) % len(lst)
        self._last_var[name] = idx
        return lst[idx]

    def _find(self, rel):
        for ext in (".mp3", ".ogg", ".wav"):
            p = AUDIO_DIR / (rel + ext)
            if p.exists():
                return p
        return None

    def _file_sound(self, rel):
        if rel in self._files:
            return self._files[rel]
        snd = None
        p = self._find(rel)
        if p:
            try:
                snd = pygame.mixer.Sound(str(p))
            except pygame.error:
                snd = None
        self._files[rel] = snd
        return snd

    # ---------- voix ----------
    def play_voice(self, key):
        """Joue assets/audio/<key>.mp3 (ex: adam/why_is_it_so_cold_in_here_289e22). Renvoie la duree en secondes (0 si pas de fichier)."""
        self.stop_voice()
        if not (self.ok and self.voice_enabled and key):
            return 0.0
        snd = self._voice_cache.get(key)
        if snd is None:
            p = self._find(key)
            if not p:
                return 0.0
            try:
                snd = pygame.mixer.Sound(str(p))
            except pygame.error:
                return 0.0
            self._voice_cache[key] = snd
            while len(self._voice_cache) > 12:
                self._voice_cache.popitem(last=False)
        else:
            self._voice_cache.move_to_end(key)
        snd.set_volume(self.voice_vol)
        self._voice_ch.play(snd)
        self._voice = snd
        return snd.get_length()

    def voice_busy(self):
        return bool(self.ok and self._voice_ch.get_busy())

    def stop_voice(self):
        if self.ok:
            self._voice_ch.stop()
        self._voice = None

    # ---------- musique ----------
    def play_music(self, name, start=0.0):
        if not self.ok:
            return
        if self._mus_req and self._mus_req[0] == name:
            return
        if self._mus_cur == name and not self._mus_req:
            return                                  # deja en train de jouer : pas de redemarrage
        if self._mus_cur is None:
            self._start_music(name, start)
        else:
            self._mus_req = (name, start)

    def _start_music(self, name, start):
        self._mus_cur = None
        p = self._find("music/" + name)
        if not p:
            return
        try:
            pygame.mixer.music.load(str(p))
            pygame.mixer.music.set_volume(0.0)
            pygame.mixer.music.play(-1, start=start)
            self._mus_cur = name
            self._mus_fade = 0.0                    # monte en fondu (update)
        except pygame.error:
            pass

    def dim_music(self, level):
        """1.0 = normal ; 0.15 = presque silence (ex: panne d'electricite)."""
        self._mus_dim_target = max(0.0, min(1.0, level))

    def set_music(self, v):
        self.music_vol = max(0.0, min(1.0, round(v, 1)))
        self._apply_music_volume()

    def set_voice(self, v):
        self.voice_vol = max(0.0, min(1.0, round(v, 1)))
        if self._voice:
            self._voice.set_volume(self.voice_vol)

    def set_sfx(self, v):
        self.sfx_vol = max(0.0, min(1.0, round(v, 1)))

    def toggle_voice(self):
        self.voice_enabled = not self.voice_enabled
        if not self.voice_enabled:
            self.stop_voice()
