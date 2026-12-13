"""Renomme et range tes voix generees : evite de taper 400 noms de fichiers a la main.

Principe : tu generes les repliques d'UN personnage DANS L'ORDRE de assets_checklist/VOICE_SCRIPT_<perso>.txt, tu telecharges tout dans un
dossier, puis :
    python tools/import_voices.py adam  C:/Users/toi/Downloads/voix_adam            (apercu seulement)
    python tools/import_voices.py adam  C:/Users/toi/Downloads/voix_adam --apply    (copie vers assets/audio/adam/ avec les bons noms)
Les fichiers sont pris dans l'ordre de leur date de creation (ou --by-name pour l'ordre alphabetique : utile si tu les nommes 001, 002...).
Securite : si le nombre de fichiers ne correspond pas au nombre de repliques, rien n'est copie (sauf --allow-partial, qui prend les N premieres).
--include-prompts : compte aussi les textes de choix optionnels [opt]."""
import csv, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT = {".mp3", ".wav", ".ogg"}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    if len(args) != 2 or args[0] not in ("adam", "emma", "narrator"):
        print(__doc__)
        return
    who, folder = args[0], Path(args[1])
    rows = [r for r in csv.DictReader((ROOT / "assets_checklist" / "voice_lines.csv").open(encoding="utf-8")) if r["speaker"] == who]
    if "--include-prompts" not in flags:
        rows = [r for r in rows if r["kind"] != "prompt"]
    files = [f for f in folder.iterdir() if f.suffix.lower() in EXT]
    files.sort(key=(lambda f: f.name.lower()) if "--by-name" in flags else (lambda f: (f.stat().st_mtime, f.name)))
    print(f"{who}: {len(rows)} repliques attendues, {len(files)} fichiers trouves dans {folder}")
    if len(files) != len(rows) and "--allow-partial" not in flags:
        print("Le nombre ne correspond pas : rien n'a ete fait. (Ajoute --allow-partial pour prendre les premiers fichiers dans l'ordre.)")
        return
    pairs = list(zip(files, rows))
    for f, r in pairs[:6]:
        print(f"  {f.name}  ->  {r['save_as']}   [{r['text'][:50]}]")
    if len(pairs) > 6:
        print(f"  ... ({len(pairs) - 6} autres)")
    if "--apply" not in flags:
        print("\nApercu seulement. Verifie que les 1res lignes correspondent bien, puis relance avec --apply.")
        return
    for f, r in pairs:
        dest = ROOT / r["save_as"]
        dest = dest.with_suffix(f.suffix.lower())
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dest)
    print(f"{len(pairs)} fichiers copies. Lance : python tools/check_assets.py")


if __name__ == "__main__":
    main()
