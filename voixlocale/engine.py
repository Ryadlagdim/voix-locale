"""Moteurs locaux : Kokoro (voix EN/FR), Piper (voix AR), faster-whisper (voix -> texte)."""
from __future__ import annotations
import os, time, threading
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "VoixLocale"

def models_dir() -> Path:
    base = os.environ.get("VOIXLOCALE_MODELS")
    if not base:
        root = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/.local/share")
        base = os.path.join(root, APP_NAME, "models")
    p = Path(base); p.mkdir(parents=True, exist_ok=True); return p

@dataclass(frozen=True)
class FileSpec:
    rel: str
    url: str
    size_mb: float

KOKORO = [FileSpec("kokoro-v1.0.onnx",
                   "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx", 310.5),
          FileSpec("voices-v1.0.bin",
                   "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin", 26.9)]

PIPER_AR = [FileSpec("piper/ar_JO-clartts-medium.onnx",
                     "https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/clartts/medium/ar_JO-clartts-medium.onnx", 60.3),
            FileSpec("piper/ar_JO-clartts-medium.onnx.json",
                     "https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/clartts/medium/ar_JO-clartts-medium.onnx.json", 0.01),
            FileSpec("piper/ar_JO-kareem-medium.onnx",
                     "https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/kareem/medium/ar_JO-kareem-medium.onnx", 60.3),
            FileSpec("piper/ar_JO-kareem-medium.onnx.json",
                     "https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/kareem/medium/ar_JO-kareem-medium.onnx.json", 0.01)]

WHISPER = {
    "small": ("Systran/faster-whisper-small", 464),
    "medium": ("Systran/faster-whisper-medium", 1530),
    "turbo": ("deepdml/faster-whisper-large-v3-turbo-ct2", 1600),
}

def missing(specs):
    return [s for s in specs if not (models_dir() / s.rel).exists()]

def download(specs, progress=None, stop=None):
    """Telecharge les fichiers manquants. progress(fait_mo, total_mo, nom)."""
    import urllib.request
    todo = missing(specs)
    total = sum(s.size_mb for s in todo) or 1.0
    done = 0.0
    for spec in todo:
        dest = models_dir() / spec.rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        with urllib.request.urlopen(spec.url, timeout=60) as r, open(tmp, "wb") as f:
            while True:
                if stop is not None and stop.is_set():
                    tmp.unlink(missing_ok=True); return
                buf = r.read(1 << 20)
                if not buf: break
                f.write(buf); done += len(buf) / 1e6
                if progress: progress(done, total, spec.rel)
        tmp.replace(dest)

VOICES = {
    "fr": [("ff_siwis", "Français — Siwis (femme)")],
    "en": [("af_heart", "Anglais — Heart (femme)"),
           ("am_michael", "Anglais — Michael (homme)"),
           ("bf_emma", "Anglais UK — Emma (femme)")],
    "ar": [("ar_JO-clartts", "Arabe — ClArTTS (homme, voix posée)"),
           ("ar_JO-kareem", "Arabe — Kareem (homme, plus clair)")],
}

_kokoro = None
_piper = {}
_lock = threading.Lock()

def _get_kokoro():
    global _kokoro
    with _lock:
        if _kokoro is None:
            from kokoro_onnx import Kokoro
            _kokoro = Kokoro(str(models_dir() / "kokoro-v1.0.onnx"), str(models_dir() / "voices-v1.0.bin"))
        return _kokoro

def _get_piper(voice="ar_JO-clartts"):
    if voice not in _piper:
        from piper import PiperVoice
        pv = PiperVoice.load(models_dir() / f"piper/{voice}-medium.onnx")
        pv.use_tashkeel = True
        pv.taskeen_threshold = 0.5
        _piper[voice] = pv
    return _piper[voice]

def synth(text, lang, voice, speed=1.0):
    """Retourne (samples float32 mono, sample_rate, secondes_de_calcul)."""
    import numpy as np
    t0 = time.perf_counter()
    if lang == "ar":
        pv = _get_piper(voice)
        from piper.config import SynthesisConfig
        cfg = SynthesisConfig(length_scale=1.0 / max(speed, 0.25))
        chunks, sr = [], 22050
        for c in pv.synthesize(text, syn_config=cfg):
            chunks.append(np.frombuffer(c.audio_int16_bytes, dtype=np.int16).astype(np.float32) / 32768.0)
            sr = c.sample_rate
        audio = np.concatenate(chunks) if chunks else np.zeros(1, dtype=np.float32)
    else:
        audio, sr = _get_kokoro().create(text, voice=voice, lang="fr-fr" if lang == "fr" else "en-us", speed=speed)
    return audio, int(sr), time.perf_counter() - t0

def save_wav(path, audio, sr):
    import soundfile as sf
    sf.write(str(path), audio, sr)

_asr = {}
def transcribe(path, size="small", language=None):
    """Retourne (texte, langue_detectee, secondes_audio, secondes_de_calcul)."""
    from faster_whisper import WhisperModel
    if size not in _asr:
        repo, _ = WHISPER[size]
        from huggingface_hub import snapshot_download
        local = models_dir() / f"whisper-{size}"
        snapshot_download(repo, local_dir=str(local), allow_patterns=["*.bin", "*.json", "*.txt"])
        _asr[size] = WhisperModel(str(local), device="cpu", compute_type="int8", cpu_threads=0)
    t0 = time.perf_counter()
    segs, info = _asr[size].transcribe(str(path), beam_size=5, vad_filter=True, language=language)
    text = "".join(s.text for s in segs).strip()
    return text, info.language, info.duration, time.perf_counter() - t0
