# VoixLocale

Application de bureau Windows, hors ligne et gratuite : synthèse vocale (texte → voix) et transcription (voix → texte) en français, anglais et arabe.

## Pile technique

| Fonction | Moteur | Licence | Poids |
|---|---|---|---|
| Voix FR / EN | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) en ONNX via `kokoro-onnx` | Apache 2.0 | 337 Mo |
| Voix AR | [Piper](https://github.com/OHF-Voice/piper1-gpl) `ar_JO-clartts-medium` (défaut) et `ar_JO-kareem-medium`, diacritisation tashkeel | GPL-3.0 / CC BY 4.0 | 60 Mo chacune |
| Transcription | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (CTranslate2, int8) | MIT | 464 Mo à 1,6 Go |
| Interface | PySide6 (Qt 6) | LGPL-3.0 | — |

Aucune dépendance à un service en ligne : les modèles sont téléchargés une fois, puis tout tourne en local.

## Structure

```
voixlocale/
  app.py         interface (PySide6), deux onglets, workers en arrière-plan
  engine.py      moteurs : synthèse, transcription, téléchargement des modèles
  __main__.py    point d'entrée
voixlocale.ico   icône du raccourci et de l'exécutable
Installer/
  Installer-VoixLocale.bat   double-clic : lance install.ps1
  install.ps1                Python privé + dépendances + raccourci Bureau
requirements.txt
Notice-FR.md     notice utilisateur en français
```

Les modèles sont stockés dans `%LOCALAPPDATA%\VoixLocale\models` (ou `$VOIXLOCALE_MODELS` si la variable est définie).

## Lancer en développement

```bash
python -m venv venv
venv/bin/pip install -r requirements.txt
python voixlocale/__main__.py
```

## Voix proposées

| Langue | Voix | Remarque |
|---|---|---|
| Français | `ff_siwis` | une seule voix disponible dans Kokoro |
| Anglais | `af_heart`, `am_michael`, `bf_emma` | deux accents : américain et britannique |
| Arabe | `ar_JO-clartts` (défaut), `ar_JO-kareem` | ClArTTS vient d'un corpus arabe de lecture dédié, Kareem d'un ajustement d'une voix flamande : ClArTTS sonne plus posée |

## Licence

**GPL-3.0** pour l'ensemble du projet. Contrainte subie, pas choisie : les voix arabes passent par `piper-tts`, qui est en GPL-3.0, et une application qui le distribue doit donc être en GPL-3.0. Kokoro (Apache 2.0), faster-whisper (MIT) et Qt/PySide6 (LGPL-3.0, lié dynamiquement) sont compatibles avec ce choix. Un dépôt sous MIT aurait été plus attirant mais incorrect.

## Notes d'implémentation

- La synthèse et la transcription tournent dans des `QThread`, l'interface ne gèle pas.
- Kokoro attend des codes de langue espeak (`fr-fr`, `en-us`), Piper attend `use_tashkeel = True` pour l'arabe.
- Le premier appel à un moteur charge le modèle (2 à 8 s) ; les appels suivants le réutilisent.
