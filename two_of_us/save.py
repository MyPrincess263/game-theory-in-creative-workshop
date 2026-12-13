"""Sauvegarde JSON (savegame.json a cote du jeu). Ne plante jamais : en cas d'erreur le jeu continue.
Chaque sauvegarde porte un numero de version ; load() migre les anciennes versions sans rien effacer."""
import json
from pathlib import Path

SAVE_VERSION = 1
PATH = Path(__file__).parent / "savegame.json"


def exists():
    return PATH.exists()


def save(app):
    try:
        data = app.snapshot()
        data["version"] = SAVE_VERSION
        tmp = PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        tmp.replace(PATH)
        return True
    except Exception as exc:
        print("[save] impossible de sauvegarder :", exc)
        return False


def migrate(data):
    """Ajoute les champs manquants des anciennes versions (jamais de remise a zero silencieuse)."""
    v = data.get("version", 0)
    data.setdefault("state", {})
    data.setdefault("world", {})
    data.setdefault("chars", {})
    data["version"] = SAVE_VERSION if v <= SAVE_VERSION else v
    return data


def load():
    try:
        if not PATH.exists():
            return None
        return migrate(json.loads(PATH.read_text(encoding="utf-8")))
    except Exception as exc:
        print("[save] sauvegarde illisible, ignoree (fichier conserve) :", exc)
        return None


def delete():
    try:
        PATH.unlink()
    except OSError:
        pass
