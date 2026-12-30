"""VoixLocale — application de bureau : texte -> voix et voix -> texte, 100 % hors ligne."""
from __future__ import annotations
import os, sys, threading, time
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QUrl, QSize
from PySide6.QtGui import QFont, QIcon, QDesktopServices, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                               QPushButton, QComboBox, QSlider, QPlainTextEdit, QProgressBar,
                               QFileDialog, QFrame, QStackedWidget, QSizePolicy, QMessageBox)
import engine

# ------------------------------------------------------------------ jetons de style
BG, SURFACE, BORDER = "#FFFFFF", "#F6F7F9", "#E3E6EA"
TEXT, MUTED, ACCENT, ACCENT_DK = "#14171A", "#5C6470", "#1F6FEB", "#1A5FD0"
RADIUS, GAP = 10, 8

QSS = f"""
* {{ font-family: 'Segoe UI', 'Inter', sans-serif; }}
QWidget {{ background: {BG}; color: {TEXT}; font-size: 14px; }}
QLabel#title {{ font-size: 22px; font-weight: 600; }}
QLabel#sub {{ color: {MUTED}; font-size: 13px; }}
QLabel#hint {{ color: {MUTED}; font-size: 12px; }}
QLabel#chip {{ color: {MUTED}; background: {SURFACE}; border: 1px solid {BORDER};
               border-radius: 12px; padding: 4px 10px; font-size: 12px; }}
QFrame#card {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: {RADIUS}px; }}
QPlainTextEdit {{ background: {BG}; border: 1px solid {BORDER}; border-radius: {RADIUS}px;
                  padding: 10px; selection-background-color: #CFE0FF; }}
QPlainTextEdit:focus {{ border: 1px solid {ACCENT}; }}
QComboBox {{ background: {BG}; border: 1px solid {BORDER}; border-radius: {RADIUS}px;
             padding: 7px 10px; min-height: 20px; min-width: 120px; }}
QComboBox:focus {{ border: 1px solid {ACCENT}; }}
QComboBox QAbstractItemView {{ border: 1px solid {BORDER}; selection-background-color: #E8F0FF;
             selection-color: {TEXT}; outline: none; }}
QPushButton {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: {RADIUS}px;
               padding: 8px 14px; font-weight: 600; min-height: 20px; }}
QPushButton:hover {{ background: #EEF1F5; }}
QPushButton:focus {{ border: 1px solid {ACCENT}; }}
QPushButton:disabled {{ color: #9AA2AD; }}
QPushButton#primary {{ background: {ACCENT}; border: 1px solid {ACCENT}; color: #FFFFFF; }}
QPushButton#primary:hover {{ background: {ACCENT_DK}; }}
QPushButton#primary:disabled {{ background: #A9C4F5; border-color: #A9C4F5; color: #FFFFFF; }}
QPushButton#tab {{ background: transparent; border: none; border-bottom: 2px solid transparent;
                   border-radius: 0; padding: 8px 2px; color: {MUTED}; font-weight: 600; }}
QPushButton#tab:checked {{ color: {TEXT}; border-bottom: 2px solid {ACCENT}; }}
QSlider::groove:horizontal {{ height: 4px; background: {BORDER}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {ACCENT}; width: 14px; height: 14px;
                              margin: -6px 0; border-radius: 7px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QProgressBar {{ border: none; background: {BORDER}; border-radius: 3px; height: 6px; text-align: center; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 3px; }}
"""

EXEMPLES = {
    "fr": "Bonjour. Ceci est une voix générée sur ton ordinateur, sans aucune connexion internet.",
    "en": "Hello. This is a voice generated on your own computer, with no internet connection at all.",
    "ar": "مرحبا. هذا صوت مولّد على حاسوبك، دون أي اتصال بالإنترنت.",
}

def label(text, name=""):
    l = QLabel(text)
    if name: l.setObjectName(name)
    return l

def vspace(h): 
    w = QWidget(); w.setFixedHeight(h); return w

# ------------------------------------------------------------------ workers
class TTSWorker(QThread):
    done = Signal(object, int, float, float, str)
    failed = Signal(str)
    def __init__(self, text, lang, voice, speed):
        super().__init__(); self.args = (text, lang, voice, speed)
    def run(self):
        try:
            audio, sr, dt = engine.synth(*self.args)
            self.done.emit(audio, sr, len(audio) / sr, dt, self.args[0])
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")

class ASRWorker(QThread):
    done = Signal(str, str, float, float)
    failed = Signal(str)
    def __init__(self, path, size, lang):
        super().__init__(); self.args = (path, size, lang)
    def run(self):
        try:
            text, lang, dur, dt = engine.transcribe(*self.args)
            self.done.emit(text, lang, dur, dt)
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")

class DLWorker(QThread):
    progress = Signal(float, float, str)
    done = Signal()
    failed = Signal(str)
    def __init__(self, specs):
        super().__init__(); self.specs = specs
    def run(self):
        try:
            engine.download(self.specs, progress=lambda d, t, n: self.progress.emit(d, t, n))
            self.done.emit()
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")

# ------------------------------------------------------------------ fenetre
class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VoixLocale")
        self.resize(940, 660); self.setMinimumSize(820, 600)
        self.audio = None; self.sr = 24000; self.last_wav = None; self.tts_worker = None
        self.asr_worker = None; self.dl_worker = None; self.player = None

        root = QVBoxLayout(self); root.setContentsMargins(24, 20, 24, 20); root.setSpacing(GAP)

        head = QHBoxLayout(); head.setSpacing(GAP)
        titles = QVBoxLayout(); titles.setSpacing(2)
        titles.addWidget(label("VoixLocale", "title"))
        titles.addWidget(label("Synthèse vocale et transcription, 100 % hors ligne", "sub"))
        head.addLayout(titles); head.addStretch(1)
        self.chip = label("", "chip"); head.addWidget(self.chip, 0, Qt.AlignTop)
        root.addLayout(head); root.addSpacing(4)

        tabs = QHBoxLayout(); tabs.setSpacing(24)
        self.tab_tts = QPushButton("Texte → Voix"); self.tab_asr = QPushButton("Voix → Texte")
        for b in (self.tab_tts, self.tab_asr):
            b.setObjectName("tab"); b.setCheckable(True); b.setCursor(Qt.PointingHandCursor)
        self.tab_tts.setChecked(True)
        self.tab_tts.clicked.connect(lambda: self.switch(0))
        self.tab_asr.clicked.connect(lambda: self.switch(1))
        tabs.addWidget(self.tab_tts); tabs.addWidget(self.tab_asr); tabs.addStretch(1)
        root.addLayout(tabs)
        line = QFrame(); line.setFixedHeight(1); line.setStyleSheet(f"background:{BORDER};")
        root.addWidget(line); root.addSpacing(4)

        self.stack = QStackedWidget(); root.addWidget(self.stack, 1)
        gen = QShortcut(QKeySequence("Ctrl+Return"), self); gen.activated.connect(self._shortcut_generate)
        self.stack.addWidget(self.build_tts())
        self.stack.addWidget(self.build_asr())
        self.refresh_chip()

    def _shortcut_generate(self):
        if self.stack.currentIndex() == 0 and self.btn_gen.isEnabled():
            self.generate()

    # ---------------- onglet 1
    def build_tts(self):
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(0, 8, 0, 0); v.setSpacing(GAP)

        row = QHBoxLayout(); row.setSpacing(GAP)
        self.lang = QComboBox(); self.lang.setFixedWidth(170); self.lang.addItem("Français", "fr"); self.lang.addItem("Anglais", "en"); self.lang.addItem("Arabe", "ar")
        self.voice = QComboBox()
        self.lang.currentIndexChanged.connect(self.fill_voices); self.fill_voices()
        self.speed = QSlider(Qt.Horizontal); self.speed.setRange(60, 140); self.speed.setValue(100)
        self.speed.setFixedWidth(150); self.speed_val = label("1,00×", "hint")
        self.speed.valueChanged.connect(lambda x: self.speed_val.setText(f"{x/100:.2f}×".replace(".", ",")))
        for widget, cap in ((self.lang, "Langue"), (self.voice, "Voix")):
            col = QVBoxLayout(); col.setSpacing(4); col.addWidget(label(cap, "hint")); col.addWidget(widget)
            row.addLayout(col, 1 if widget is self.voice else 0)
        col = QVBoxLayout(); col.setSpacing(4); col.addWidget(label("Vitesse", "hint"))
        sp = QHBoxLayout(); sp.setSpacing(8); sp.addWidget(self.speed); sp.addWidget(self.speed_val); col.addLayout(sp)
        row.addLayout(col)
        v.addLayout(row)

        self.text = QPlainTextEdit(); self.text.setPlaceholderText("Écris ou colle le texte à lire…")
        self.text.setPlainText("Bonjour. Ceci est une voix générée sur ton ordinateur, sans aucune connexion internet.")
        self.text.setMinimumHeight(150); v.addWidget(self.text, 1)

        actions = QHBoxLayout(); actions.setSpacing(GAP)
        self.btn_gen = QPushButton("Générer la voix"); self.btn_gen.setObjectName("primary")
        self.btn_gen.clicked.connect(self.generate)
        self.btn_play = QPushButton("Écouter"); self.btn_play.setEnabled(False); self.btn_play.clicked.connect(self.play)
        self.btn_save = QPushButton("Enregistrer en WAV"); self.btn_save.setEnabled(False); self.btn_save.clicked.connect(self.save_wav)
        actions.addWidget(self.btn_gen); actions.addWidget(self.btn_play); actions.addWidget(self.btn_save); actions.addStretch(1)
        v.addLayout(actions)

        self.bar = QProgressBar(); self.bar.setTextVisible(False); self.bar.setRange(0, 0); self.bar.hide()
        v.addWidget(self.bar)
        self.status = label("Prêt.", "hint"); v.addWidget(self.status)
        return w

    def fill_voices(self):
        lang = self.lang.currentData()
        self.voice.clear()
        for vid, name in engine.VOICES[lang]:
            self.voice.addItem(name, vid)
        # l'exemple suit la langue, sauf si l'utilisateur a deja ecrit son propre texte
        if not hasattr(self, "text"):
            return
        actuel = self.text.toPlainText().strip()
        if actuel in EXEMPLES.values() or not actuel:
            self.text.setPlainText(EXEMPLES[lang])

    # ---------------- onglet 2
    def build_asr(self):
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(0, 8, 0, 0); v.setSpacing(GAP)

        card = QFrame(); card.setObjectName("card"); cv = QVBoxLayout(card); cv.setContentsMargins(16, 16, 16, 16); cv.setSpacing(6)
        cv.addWidget(label("Fichier audio ou vidéo", "sub"))
        self.file_lbl = label("Aucun fichier choisi — WAV, MP3, M4A, OGG, MP4, MKV…", "hint")
        self.file_lbl.setWordWrap(True)
        pick = QPushButton("Choisir un fichier…"); pick.clicked.connect(self.pick_file)
        cv.addWidget(self.file_lbl); cv.addSpacing(4); cv.addWidget(pick, 0, Qt.AlignLeft)
        v.addWidget(card)
        self.setAcceptDrops(True)

        row = QHBoxLayout(); row.setSpacing(GAP)
        self.model_size = QComboBox()
        for k, txt in (("small", "Rapide — 464 Mo"), ("medium", "Précis — 1,5 Go"), ("turbo", "Très précis — 1,6 Go")):
            self.model_size.addItem(txt, k)
        self.asr_lang = QComboBox()
        for k, txt in ((None, "Détection automatique"), ("fr", "Français"), ("en", "Anglais"), ("ar", "Arabe")):
            self.asr_lang.addItem(txt, k)
        for widget, cap in ((self.model_size, "Modèle"), (self.asr_lang, "Langue")):
            col = QVBoxLayout(); col.setSpacing(4); col.addWidget(label(cap, "hint")); col.addWidget(widget); row.addLayout(col, 1)
        v.addLayout(row)

        self.btn_tr = QPushButton("Transcrire"); self.btn_tr.setObjectName("primary"); self.btn_tr.clicked.connect(self.transcribe)
        v.addWidget(self.btn_tr, 0, Qt.AlignLeft)

        self.out = QPlainTextEdit(); self.out.setPlaceholderText("La transcription apparaîtra ici…"); self.out.setMinimumHeight(160)
        v.addWidget(self.out, 1)

        actions = QHBoxLayout(); actions.setSpacing(GAP)
        self.btn_copy = QPushButton("Copier"); self.btn_copy.clicked.connect(lambda: QApplication.clipboard().setText(self.out.toPlainText()))
        self.btn_savetxt = QPushButton("Enregistrer en .txt"); self.btn_savetxt.clicked.connect(self.save_txt)
        actions.addWidget(self.btn_copy); actions.addWidget(self.btn_savetxt); actions.addStretch(1)
        v.addLayout(actions)
        self.bar2 = QProgressBar(); self.bar2.setTextVisible(False); self.bar2.setRange(0, 0); self.bar2.hide(); v.addWidget(self.bar2)
        self.status2 = label("Prêt.", "hint"); v.addWidget(self.status2)
        return w

    # ---------------- comportement
    def switch(self, i):
        self.tab_tts.setChecked(i == 0); self.tab_asr.setChecked(i == 1); self.stack.setCurrentIndex(i)

    def refresh_chip(self):
        miss = engine.missing(engine.KOKORO + engine.PIPER_AR)
        if miss:
            mb = sum(m.size_mb for m in miss)
            self.chip.setText(f"Modèles manquants — {mb:.0f} Mo à télécharger")
            self.chip.setCursor(Qt.PointingHandCursor)
            self.chip.mousePressEvent = lambda e: self.download_models()
        else:
            self.chip.setText("Modèles prêts · hors ligne")

    def download_models(self):
        if self.dl_worker is not None and self.dl_worker.isRunning():
            # a second click while the files are already coming down would start a
            # second worker writing the same paths: two writers, one file
            return
        self.chip.setText("Téléchargement…")
        self.dl = DLWorker(engine.KOKORO + engine.PIPER_AR); self.dl_worker = self.dl
        self.dl.progress.connect(lambda d, t, n: self.chip.setText(f"Téléchargement {d:.0f}/{t:.0f} Mo"))
        self.dl.done.connect(self.refresh_chip)
        self.dl.failed.connect(lambda m: self.chip.setText("Échec du téléchargement"))
        self.dl.finished.connect(lambda: setattr(self, "dl_worker", None))
        self.dl.start()

    def generate(self):
        text = self.text.toPlainText().strip()
        if not text:
            return
        lang, voice, speed = self.lang.currentData(), self.voice.currentData(), self.speed.value() / 100
        self.btn_gen.setEnabled(False); self.bar.show(); self.status.setText("Génération…")
        self.w = TTSWorker(text, lang, voice, speed); self.tts_worker = self.w
        self.w.done.connect(self.on_tts); self.w.failed.connect(self.on_err); self.w.start()

    def on_tts(self, audio, sr, dur, dt, text):
        self.audio, self.sr = audio, sr
        # a new take is a new file: the preview WAV kept from the previous one
        # meant "Ecouter" replayed the first voice he generated, however many
        # times he regenerated. Nothing may reuse the old file after this line.
        self.last_wav = None
        self.btn_gen.setEnabled(True); self.btn_play.setEnabled(True); self.btn_save.setEnabled(True); self.bar.hide()
        rtf = dt / max(dur, 0.01)
        self.status.setText(f"{dur:.1f} s d'audio calculées en {dt:.1f} s (×{rtf:.2f} du temps réel) · {sr//1000} kHz")

    def on_err(self, msg):
        self.btn_gen.setEnabled(True); self.bar.hide(); self.status.setText("Erreur : " + msg)

    def play(self):
        if self.audio is None: return
        if self.last_wav is None:
            self.last_wav = str(Path(os.environ.get("TEMP", "/tmp")) / "voixlocale_apercu.wav")
            engine.save_wav(self.last_wav, self.audio, self.sr)
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.last_wav))

    def save_wav(self):
        if self.audio is None: return
        path, _ = QFileDialog.getSaveFileName(self, "Enregistrer l'audio", "voix.wav", "Audio WAV (*.wav)")
        if path:
            engine.save_wav(path, self.audio, self.sr); self.status.setText(f"Enregistré : {path}")

    def pick_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choisir un fichier audio ou vidéo", "",
            "Audio et vidéo (*.wav *.mp3 *.m4a *.ogg *.flac *.mp4 *.mkv *.mov *.webm);;Tous les fichiers (*)")
        if path:
            self.file = path; self.file_lbl.setText(Path(path).name)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(self, e):
        urls = e.mimeData().urls()
        if urls:
            self.file = urls[0].toLocalFile(); self.file_lbl.setText(Path(self.file).name); self.switch(1)

    def transcribe(self):
        if not getattr(self, "file", None):
            self.status2.setText("Choisis d'abord un fichier audio."); return
        size, lang = self.model_size.currentData(), self.asr_lang.currentData()
        self.btn_tr.setEnabled(False); self.bar2.show(); self.status2.setText("Transcription… (le modèle se télécharge au premier usage)")
        self.a = ASRWorker(self.file, size, lang); self.asr_worker = self.a
        self.a.done.connect(self.on_asr); self.a.failed.connect(self.on_asr_err); self.a.start()

    def on_asr(self, text, lang, dur, dt):
        self.out.setPlainText(text); self.btn_tr.setEnabled(True); self.bar2.hide()
        self.status2.setText(f"Langue détectée : {lang} · {dur:.1f} s d'audio en {dt:.1f} s")

    def on_asr_err(self, msg):
        self.btn_tr.setEnabled(True); self.bar2.hide(); self.status2.setText("Erreur : " + msg)

    def save_txt(self):
        path, _ = QFileDialog.getSaveFileName(self, "Enregistrer la transcription", "transcription.txt", "Texte (*.txt)")
        if path:
            Path(path).write_text(self.out.toPlainText(), encoding="utf-8"); self.status2.setText(f"Enregistré : {path}")

def _check_play_uses_the_new_take(win) -> None:
    """Deux generations successives doivent donner deux fichiers differents.

    Le defaut corrige: play() gardait le premier WAV en cache, donc "Ecouter"
    rejouait la premiere voix apres chaque nouvelle generation. Le test ne touche
    pas aux modeles: il pose l'audio a la main, comme le ferait on_tts.
    """
    import numpy as np
    played = []
    real = QDesktopServices

    class _Capture:
        @staticmethod
        def openUrl(url):
            played.append(url.toLocalFile())

    globals()["QDesktopServices"] = _Capture
    try:
        win.on_tts(np.zeros(4000, dtype=np.float32), 22050, 0.18, 0.05, "premiere")
        win.play()
        first = Path(played[-1]).read_bytes()
        win.on_tts(np.full(4000, 0.25, dtype=np.float32), 22050, 0.18, 0.05, "seconde")
        win.play()
        second = Path(played[-1]).read_bytes()
    finally:
        globals()["QDesktopServices"] = real
    assert played[0] == played[1], "l'apercu doit toujours etre le meme fichier temporaire"
    assert first != second, "Ecouter rejoue la premiere voix apres une nouvelle generation"
    print("deux generations, deux fichiers: ok")


def selftest() -> int:
    """Verifie que la fenetre se construit et que les deux onglets existent. Sert au test de demarrage."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication([]); app.setStyleSheet(QSS)
    win = Window(); win.show(); app.processEvents()
    assert win.stack.count() == 2, "les deux onglets doivent exister"
    assert win.voice.count() >= 1, "au moins une voix doit etre proposee"
    win.switch(1); app.processEvents()
    assert win.stack.currentIndex() == 1, "le changement d'onglet doit fonctionner"
    _check_play_uses_the_new_take(win)
    print("selftest ok")
    return 0

def main(argv=None) -> int:
    argv = list(sys.argv if argv is None else argv)
    if "--selftest" in argv:
        return selftest()
    app = QApplication(argv); app.setApplicationName("VoixLocale"); app.setStyleSheet(QSS)
    win = Window(); win.show()
    return app.exec()

if __name__ == "__main__":
    main()
