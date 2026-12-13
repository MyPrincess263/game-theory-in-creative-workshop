"""Commandes qu'un scenario peut 'yield'. Un scenario est un generateur Python :
    choix = yield Choose([...])   -> renvoie l'index choisi."""
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Say:
    speaker: str          # "narrator" | "emma" | "adam"
    text: str
    expr: str = "neutral"  # neutral | happy | sad | angry | blush | surprised
    voice: Optional[str] = None   # ex: "emma/scene01_emma01"  -> assets/audio/emma/scene01_emma01.mp3


@dataclass
class Choose:
    options: List[str]
    text: str = ""
    speaker: str = "narrator"
    expr: str = "neutral"
    voice: Optional[str] = None


@dataclass
class Stat:
    who: str       # "emma" | "adam" | "both"
    stat: str      # love | trust | mood
    delta: float


@dataclass
class Fx:
    kind: str      # heart | bubble | zzz | anger | question | sweat | star | dust
    who: str       # "emma" | "adam" | "both"
    count: int = 3


@dataclass
class Walk:
    who: str
    x: float
    y: float
    wait: bool = True   # True : on attend que tout le monde soit arrive


@dataclass
class Face:
    who: str
    direction: str


@dataclass
class Emote:
    who: str
    expr: str
    seconds: float = 3.0


@dataclass
class Furn:
    fid: str       # "couch" | "dishes"
    state: str


@dataclass
class Unlock:
    room: str


@dataclass
class Wait:
    seconds: float


@dataclass
class Sfx:
    name: str
    delay: float = 0.0     # secondes avant de jouer (pour tomber pile apres un autre son)
    vol: float = 1.0


@dataclass
class Shake:
    amount: float = 4.0
    seconds: float = 0.5


@dataclass
class Flag:
    name: str


# ---------------------------------------------------------------- narration / memoire / transitions
@dataclass
class Remember:
    """Memoire narrative (separee des calculs de theorie des jeux).
    kind : fact (Emma apprend quelque chose sur Adam) | clue (indice du dimanche) | count (compteur)
           note (evenement unique) | choice (reponse de dialogue, value = index) | signal (indice oral, value = rapport de vraisemblance)"""
    kind: str
    key: str
    value: object = 1


@dataclass
class Journal:
    key: str      # une seule entree par cle (evite les doublons)
    text: str


@dataclass
class Fade:
    to: float = 1.0       # 1 = noir complet, 0 = ecran visible
    seconds: float = 0.7


@dataclass
class CardText:
    title: str = ""
    sub: str = ""


@dataclass
class Place:
    who: str
    x: float
    y: float


@dataclass
class SetDay:
    day: int       # 0 vendredi, 1 samedi, 2 dimanche


@dataclass
class TimeOfDay:
    name: str      # morning | noon | afternoon | evening | night | outage


@dataclass
class Save:
    pass
