"""Dit exactement ce qui est present / manquant / mal dimensionne.   python tools/check_assets.py"""
import os, sys
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame
from pathlib import Path
import asset_spec as S
ROOT = Path(__file__).resolve().parent.parent
IMG, AUD = ROOT / "assets" / "images", ROOT / "assets" / "audio"
pygame.init()
present = missing = warn = 0
print("=== IMAGES (assets/images) ===")
for rel, logical, rec, desc in S.images():
    p = IMG / rel
    if not p.exists():
        missing += 1
        print(f"  [ ] {rel}")
        continue
    try:
        w, h = pygame.image.load(str(p)).get_size()
    except pygame.error as exc:
        warn += 1; print(f"  [!] {rel}: illisible ({exc})"); continue
    target = logical or (rec[0], rec[1])
    if rel.startswith("characters/"):
        ok = abs((w / 4) / (h / 4) - 28 / 42) < 0.06 and w % 4 == 0 and h % 4 == 0
        note = "frame doit etre 2:3 et la largeur/hauteur divisibles par 4"
    else:
        ok = abs(w / h - target[0] / target[1]) < 0.06
        note = f"ratio attendu {target[0]}:{target[1]}"
    if ok:
        present += 1; print(f"  [x] {rel}  ({w}x{h})")
    else:
        warn += 1; print(f"  [!] {rel}  ({w}x{h}) -> {note}")
print("\n=== AUDIO (assets/audio) ===")
def has(rel):
    return any((AUD / (rel + e)).exists() for e in (".mp3", ".ogg", ".wav"))
for rel, desc in S.audio():
    print(f"  [{'x' if has(rel) else ' '}] {rel}")
csv = ROOT / "assets_checklist" / "voice_lines.csv"
if csv.exists():
    import csv as C
    rows = list(C.DictReader(csv.open(encoding="utf-8")))
    print("\n=== VOIX ===")
    known = {r["key"] for r in rows}
    for sp in ("adam", "emma", "narrator"):
        mine = [r for r in rows if r["speaker"] == sp]
        got = [r for r in mine if has(r["key"])]
        need = [r for r in mine if r["kind"] != "prompt"]
        got_need = sum(1 for r in need if has(r["key"]))
        print(f"  {sp:9s} {got_need}/{len(need)} repliques  (+ {len(got) - got_need}/{len(mine) - len(need)} textes de choix optionnels)")
        for r in need:
            if not has(r["key"]) and "--missing" in sys.argv:
                print(f"      manque {r['id']}: {r['save_as']}")
    orphans = []
    for sp in ("adam", "emma", "narrator"):
        d = AUD / sp
        if d.exists():
            for f in sorted(d.iterdir()):
                if f.suffix.lower() in (".mp3", ".ogg", ".wav") and f"{sp}/{f.stem}" not in known:
                    orphans.append(f"{sp}/{f.name}")
    if orphans:
        print(f"\n  [!] {len(orphans)} fichier(s) de voix que le jeu n'appellera jamais (nom faux, ou la replique a change depuis) :")
        for o in orphans[:40]:
            print("      ", o)
    print("  (python tools/check_assets.py --missing  -> liste les fichiers qui manquent)")
else:
    print("\n  Voix : lance d'abord  python tools/export_checklist.py  pour obtenir la liste complete des repliques.")
print(f"\nImages presentes OK: {present}   manquantes (le jeu dessine alors par code): {missing}   a corriger: {warn}")
font = ROOT / "assets" / "fonts" / "main.ttf"
print("Police personnalisee :", "oui" if font.exists() else "non (police par defaut)")
