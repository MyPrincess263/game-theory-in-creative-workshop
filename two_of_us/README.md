# Two of Us - The Shared Space - Their First Weekend Together

## Lancer
    pip install -r requirements.txt
    python main.py

## Touches
Deplacement : WASD / ZQSD / fleches | Interagir : E | Dialogue : E / Espace / Entree | Choix : fleches + Entree ou chiffres 1-3 | Journal : J | Pause : Echap | Plein ecran : F11

## Structure
- main.py / game.py : fenetre, boucle, pile de scenes
- settings.py : constantes et couleurs
- state.py : Love / Trust / Mood (0-100), drapeaux, historique des decisions
- game_theory.py : calcul des gains, dominance, Nash, Pareto (verifie les scenarios)
- world.py : appartement, meubles, collisions, deverrouillage de la cuisine
- entities.py / sprites.py / fx.py : personnages, visages, icones, effets (tout dessine par code)
- ui.py : barres animees, dialogue (machine a ecrire), menus
- audio.py : voix MP3, musique, effets (tout est optionnel)
- scenes/ : titre, appartement (moteur de scenarios), pause + reglages
- scenarios/ : commands.py (vocabulaire), couch.py (scenario 1), dishes.py (scenario 2), flavor.py (repliques objets)

## Assets optionnels (jamais obligatoires)
Audio : voir AUDIO_GUIDE.md. Voix : assets/audio/<narrator|emma|adam>/<nom>.mp3 (noms exacts dans assets_checklist/voice_lines.csv).
Musique : assets/audio/music/theme.mp3 + menu.mp3 | Effets : assets/audio/sfx/*.wav (liste : tools/sfx_catalogue.py)
Images : assets/images/apartment_bg.png (640x360), furniture/<id>.png (ou <id>_<etat>.png, ex couch_tv.png),
portraits/<emma|adam|narrator>_<expression>.png, characters/<emma|adam>.png (grille 4x4 : lignes bas/gauche/droite/haut, 4 frames).

## Ajouter un scenario
Creer scenarios/mon_scenario.py avec une fonction run(ctx) qui "yield" des commandes (Say, Choose, Stat, Walk...),
puis l'appeler depuis ApartmentScene._interact.


## Histoire : "Their First Weekend Together" (vendredi -> dimanche)
Vendredi : thermostat -> canape -> soiree film/jeu -> telecommande. Samedi : corvees (4 manches, Tit-for-Tat) -> courses (Borda).
Dimanche : la surprise (indices + Bayes) -> defi du week-end (chasse au cerf + poule mouillee) -> revelation -> ecran de reflexion.
- story.py : memoire narrative (faits sur Adam, indices, journal, souvenirs). SEPAREE des stats et des strategies d'Adam.
- save.py : sauvegarde JSON versionnee (savegame.json), auto a chaque fin de scene ; "Continue" au menu titre.
- adam_ai.py : Adam se promene, agit, engage la conversation, est parfois occupe.
- scenarios/ : intro, thermostat, couch, movie, remote, dishes, grocery, surprise, finale (scenarios de jeu) ;
  events (voisine, panne, plante, lettre, fins de jour) ; objects (objets a explorer) ; talk (conversations) ; flow (progression).
- scenes/journal.py (touche J), scenes/reflection.py (notions de theorie des jeux, a la fin seulement).

## Tests (sans fenetre)
    python tests/unit.py            # maths, Tit-for-Tat, separation narration/strategie, sauvegarde
    python tests/playthrough.py 12  # robot qui joue 12 week-ends complets avec des choix aleatoires
