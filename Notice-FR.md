# VoixLocale — notice d'utilisation

VoixLocale est une application Windows qui fait deux choses, entièrement sur ton PC, sans internet :

1. **Texte → voix** : tu écris un texte, l'application le lit avec une voix naturelle, en français, en anglais ou en arabe, et tu enregistres le résultat en WAV.
2. **Voix → texte** : tu donnes un fichier audio ou vidéo, l'application le transcrit en français, en anglais ou en arabe.

Aucune donnée ne sort de ton ordinateur. Aucune clé, aucun compte, aucun abonnement.

---

## 1. Installation (une seule fois)

1. Décompresse le dossier `VoixLocale` où tu veux (par exemple `Documents`).
2. Double-clique sur `Installer/Installer-VoixLocale.bat`.
3. Attends la fin : l'installateur crée un Python privé dans `%LOCALAPPDATA%\VoixLocale`, installe les composants (environ 400 Mo) et pose une icône **VoixLocale** sur le Bureau et dans le menu Démarrer.

Il ne demande pas les droits administrateur et ne touche pas au Python que tu utilises pour tes cours.

Au **premier lancement**, l'application télécharge les modèles (environ 400 Mo) : le compteur s'affiche en haut à droite. Ensuite, tout fonctionne hors ligne.

## 2. Utilisation

**Onglet Texte → Voix**

- Choisis la langue et la voix (le français et l'arabe ont une seule voix pour l'instant, l'anglais en a trois).
- La vitesse va de 0,60× à 1,40×.
- Écris le texte, clique sur **Générer la voix**. La ligne du bas indique la durée produite et le temps de calcul.
- **Écouter** ouvre le WAV, **Enregistrer en WAV** le sauvegarde où tu veux.

**Onglet Voix → Texte**

- Glisse un fichier dans la fenêtre, ou clique sur **Choisir un fichier…** (WAV, MP3, M4A, OGG, FLAC, MP4, MKV, MOV, WEBM).
- Choisis le modèle : *Rapide* (464 Mo), *Précis* (1,5 Go) ou *Très précis* (1,6 Go). Les deux gros se téléchargent au premier usage.
- Laisse la langue sur *Détection automatique*, ou force-la si le fichier est bruité.
- **Transcrire**, puis **Copier** ou **Enregistrer en .txt**.

## 3. Poids et modèles

| Élément | Poids | Rôle |
|---|---|---|
| Kokoro-82M (`kokoro-v1.0.onnx`) | 310 Mo | voix françaises et anglaises |
| Voix Kokoro (`voices-v1.0.bin`) | 27 Mo | les timbres |
| Piper `ar_JO-kareem-medium` | 60 Mo | voix arabe |
| Whisper *small* | 464 Mo | transcription rapide |
| Whisper *medium* | 1,5 Go | transcription précise |
| Whisper *large-v3-turbo* | 1,6 Go | transcription la plus précise |

Tout est gratuit et libre : Kokoro est sous Apache 2.0, Piper sous GPL-3.0 (données des voix arabes sous CC BY 4.0), Whisper et faster-whisper sous MIT.

Le projet lui-même est publié sous **GPL-3.0**, et ce n'est pas un hasard : Piper, qui fournit les voix arabes, est en GPL-3.0, et distribuer une application qui l'utilise impose cette licence à l'ensemble. Choisir MIT aurait été plus permissif mais faux. Kokoro (Apache 2.0) et Whisper (MIT) sont compatibles avec la GPL.

## 4. Ce qui a été testé, et ce qui ne l'a pas été

Testé pour de vrai, sur une machine de test Linux à un seul cœur (pas sur ton PC) :

- génération française avec Kokoro, génération arabe avec Piper, les deux fichiers écoutables ;
- transcription des deux fichiers par Whisper *small*, langue correctement détectée ;
- un test de bout en bout dans l'interface : clic sur **Générer la voix**, calcul dans le fil séparé, 4,5 s d'audio produites en 3,7 s, WAV écrit sur le disque, boutons Écouter et Enregistrer activés ;
- un test de bout en bout en transcription : fichier choisi, transcription française rendue presque mot pour mot, langue détectée `fr`.

Testé aussi, sur un Windows Server réel (runner GitHub Actions, dépôt public) :

- construction de l'exécutable avec PyInstaller, puis lancement réel : le binaire démarre et sa fenêtre s'ouvre ;
- construction de l'installateur avec Inno Setup, puis installation en silence et vérification que le binaire installé est bien là. Les trois tests sont verts et font échouer la construction s'ils échouent.

Non testé, et je te le dis franchement :

- les modèles *medium* et *turbo* n'ont pas pu tourner dans mon environnement de test (limité à 1 Go de mémoire) : leur poids est vérifié, leur vitesse ne l'est pas ;
- la vitesse sur ton i7 n'est pas mesurée : les chiffres de la section 5 viennent d'un seul cœur, ton processeur en a douze.

## 5. Vitesse mesurée (machine de test, un cœur)

| Tâche | Audio produit / traité | Temps de calcul | Ratio |
|---|---|---|---|
| Voix française (Kokoro) | 4,5 s | 3,7 s | 0,8× le temps réel |
| Voix arabe (Piper) | 6,8 s | 8,6 s | 1,3× le temps réel |
| Transcription arabe (small) | 6,8 s | 3,2 s | 0,5× le temps réel |
| Transcription française (small) | 4,5 s | 5,5 s | 1,2× le temps réel |

Une génération française plus longue a mis 14,4 s pour 4,8 s d'audio sur la même machine : la mesure varie beaucoup selon la charge, d'où l'affichage du temps réel dans la fenêtre.

Sur un seul cœur. Ton i7-1265U a 2 cœurs rapides et 8 cœurs efficaces : compte plusieurs fois plus vite, et la fenêtre affiche le temps réel à chaque génération.

## 6. Limites connues

- **Arabe** : deux voix masculines en arabe standard. Celle par défaut, ClArTTS, vient d'un corpus arabe de lecture dédié (ClArTTS, 60 Mo) ; l'autre, Kareem, est un ajustement d'une voix flamande et sonne plus claire, donc plus haut perchée à l'oreille. La première est retenue par défaut pour cette raison. L'arabe dialectal (marocain) n'est pas couvert à l'écrit.
- **Français** : une seule voix, féminine.
- **Anglais** : trois voix (Heart, Michael, Emma), deux accents.
- **Transcription** : avec le modèle *Rapide*, des mots se trompent (« paresseux » entendu « paraisseux »). Pour « sans erreur », il faut *Précis* ou *Très précis*, plus lents.
- **Pas de clonage de voix** : l'application ne copie pas une voix à partir d'un échantillon. C'est volontaire : c'est la fonction qui pose le plus de problèmes d'usage, et les modèles qui la font (XTTS) interdisent l'usage commercial et sont lourds pour 8 Go.

## 7. Désinstallation

Supprime le raccourci du Bureau, puis le dossier `%LOCALAPPDATA%\VoixLocale`. Il n'y a rien d'autre sur le système : ni service, ni registre, ni dossier caché ailleurs.
