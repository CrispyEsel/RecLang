"""Settings and file names for the spoken questions (ElevenLabs).

The API key lives in rec-lang-backend/.env, which must never be committed.
"""
import hashlib
import os
import pathlib

BACKEND_DIR = pathlib.Path(__file__).parent
AUDIO_DIR = BACKEND_DIR / "audio"


def load_env():
    env_file = BACKEND_DIR / ".env"
    if not env_file.exists():
        return
    # utf-8-sig ignores the invisible mark Windows editors sometimes add
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        name, separator, value = line.partition("=")
        if separator and not name.strip().startswith("#"):
            os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


load_env()
VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "JBFqnCBsd6RMkjVDRZzb")
MODEL_ID = "eleven_multilingual_v2"


def audio_file(prompt):
    # A different voice, model or sentence gets a different file
    key = f"{VOICE_ID}|{MODEL_ID}|{prompt}".encode("utf-8")
    return AUDIO_DIR / (hashlib.sha256(key).hexdigest()[:16] + ".mp3")
