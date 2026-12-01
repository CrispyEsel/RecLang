import json
import pathlib
import random
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from tts import AUDIO_DIR, audio_file

"""
main.py file for RecLang backend. This backend is responsible for these following functions: storing the user's setting for the
mode of the language game, randomly choosing two images/cartoons/GIFs, calling ElevenLabs TTS for announcing the chosen word, 
getting the button that the person presses, comparing it with the word announced, and storing the score. 
"""

app = FastAPI()
IMAGES_DIR = pathlib.Path(__file__).parent / "image"
app.mount("/image", StaticFiles(directory=IMAGES_DIR), name="images")
AUDIO_DIR.mkdir(exist_ok=True)
app.mount("/audio", StaticFiles(directory=AUDIO_DIR), name="audio")

# Allows for multiple ports to access the backend, including the frontend port (8000) and the backend port (8001)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def say_hello():
    print("Hello, World! I'm from FastAPI")
    return {"message" : "Hello, World!"}

VERSIONS = {"real", "animated", "animated_text"}
ROUNDS_PER_TEST = 5

# cat and dog used until we have actual replacements
TRIALS = [
    # Real
    {"id": 1, "version": "real", "word": "cat", "category": "noun", "prompt": "Where is the cat?",
     "target": "/image/regular/cat.jpg", "distractor": "/image/regular/dog.jpg"},
    {"id": 2, "version": "real", "word": "dog", "category": "noun", "prompt": "Where is the dog?",
     "target": "/image/regular/dog.jpg", "distractor": "/image/regular/cat.jpg"},
    {"id": 3, "version": "real", "word": "cat", "category": "noun", "prompt": "Where is the cat?",
     "target": "/image/regular/cat.jpg", "distractor": "/image/regular/dog.jpg"},
    {"id": 4, "version": "real", "word": "dog", "category": "noun", "prompt": "Where is the dog?",
     "target": "/image/regular/dog.jpg", "distractor": "/image/regular/cat.jpg"},
    {"id": 5, "version": "real", "word": "cat", "category": "noun", "prompt": "Where is the cat?",
     "target": "/image/regular/cat.jpg", "distractor": "/image/regular/dog.jpg"},

    # Animated
    {"id": 6, "version": "animated", "word": "cat", "category": "noun", "prompt": "Where is the cat?",
     "target": "/image/regular/cat.jpg", "distractor": "/image/regular/dog.jpg"},
    {"id": 7, "version": "animated", "word": "dog", "category": "noun", "prompt": "Where is the dog?",
     "target": "/image/regular/dog.jpg", "distractor": "/image/regular/cat.jpg"},
    {"id": 8, "version": "animated", "word": "cat", "category": "noun", "prompt": "Where is the cat?",
     "target": "/image/regular/cat.jpg", "distractor": "/image/regular/dog.jpg"},
    {"id": 9, "version": "animated", "word": "dog", "category": "noun", "prompt": "Where is the dog?",
     "target": "/image/regular/dog.jpg", "distractor": "/image/regular/cat.jpg"},
    {"id": 10, "version": "animated", "word": "cat", "category": "noun", "prompt": "Where is the cat?",
     "target": "/image/regular/cat.jpg", "distractor": "/image/regular/dog.jpg"},

    # Animted + Text
    {"id": 11, "version": "animated_text", "word": "cat", "category": "noun", "prompt": "Where is the cat?",
     "target": "/image/regular/cat.jpg", "distractor": "/image/regular/dog.jpg"},
    {"id": 12, "version": "animated_text", "word": "dog", "category": "noun", "prompt": "Where is the dog?",
     "target": "/image/regular/dog.jpg", "distractor": "/image/regular/cat.jpg"},
    {"id": 13, "version": "animated_text", "word": "cat", "category": "noun", "prompt": "Where is the cat?",
     "target": "/image/regular/cat.jpg", "distractor": "/image/regular/dog.jpg"},
    {"id": 14, "version": "animated_text", "word": "dog", "category": "noun", "prompt": "Where is the dog?",
     "target": "/image/regular/dog.jpg", "distractor": "/image/regular/cat.jpg"},
    {"id": 15, "version": "animated_text", "word": "cat", "category": "noun", "prompt": "Where is the cat?",
     "target": "/image/regular/cat.jpg", "distractor": "/image/regular/dog.jpg"},
]

# One line of JSON per finished session. This is participant data: it is gitignored
# and deliberately NOT inside the public /image folder.
DATA_FILE = pathlib.Path(__file__).parent / "data" / "sessions.jsonl"


class Session(BaseModel):
    session_id: str
    started_at: str
    version: str
    participant_id: str = ""  # filled in once the app has a place to enter it
    results: list[dict]


def load_sessions():
    if not DATA_FILE.exists():
        return []
    with DATA_FILE.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


# Records selected type and result (stored in sessions)
@app.get("/tests/{version}/rounds")
def get_rounds(version: str):
    if version not in VERSIONS:
        return {"error": "Unknown version"}

    pool = [trial for trial in TRIALS if trial["version"] == version]

    # Pick 5 trials in a random order
    count = min(ROUNDS_PER_TEST, len(pool))
    chosen = random.sample(pool, count)

    rounds = []
    for trial in chosen:
        if random.random() < 0.5:
            left, right, correct = trial["target"], trial["distractor"], "left"
        else:
            left, right, correct = trial["distractor"], trial["target"], "right"

        recording = audio_file(trial["prompt"])
        rounds.append({
            "id": trial["id"],
            "version": trial["version"],
            "word": trial["word"],
            "category": trial["category"],
            "prompt": trial["prompt"],
            # None until generate_audio.py has made the recording
            "audio": f"/audio/{recording.name}" if recording.exists() else None,
            "left": left,
            "right": right,
            "correct": correct,
        })
    return rounds

# Records results for finish.tsx
@app.post("/sessions")
def save_session(session: Session):
    # The app retries failed saves, so ignore a session that is already stored
    if any(saved["session_id"] == session.session_id for saved in load_sessions()):
        return {"saved": True, "duplicate": True}

    record = session.model_dump()
    record["saved_at"] = datetime.now(timezone.utc).isoformat()
    DATA_FILE.parent.mkdir(exist_ok=True)
    with DATA_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")
    return {"saved": True, "duplicate": False}