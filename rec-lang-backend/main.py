import json
import pathlib
import random
import threading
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
    participant_id: str = ""
    round_trial_ids: list[int] = []  # every question in this round, answered or not
    results: list[dict]


def load_sessions():
    if not DATA_FILE.exists():
        return []
    with DATA_FILE.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def write_sessions(sessions):
    DATA_FILE.parent.mkdir(exist_ok=True)
    # Write a copy first, then swap it in, so a crash can't leave a half-written file
    temporary = DATA_FILE.with_suffix(".tmp")
    temporary.write_text("".join(json.dumps(session) + "\n" for session in sessions), encoding="utf-8")
    temporary.replace(DATA_FILE)


save_lock = threading.Lock()  # one save at a time


class Session(BaseModel):
    session_id: str
    started_at: str
    version: str
    participant_id: str = ""
    round_trial_ids: list[int] = []  # every question in this round, answered or not
    results: list[dict]


def load_sessions():
    if not DATA_FILE.exists():
        return []
    with DATA_FILE.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


# Records selected type and result (stored in sessions)
@app.get("/tests/{version}/rounds")
def get_rounds(version: str, ids: str = ""):
    if version not in VERSIONS:
        return {"error": "Unknown version"}

    pool = [trial for trial in TRIALS if trial["version"] == version]

    if ids:
        # Resuming: only the questions this child hasn't answered
        wanted = {int(number) for number in ids.split(",") if number.isdigit()}
        pool = [trial for trial in pool if trial["id"] in wanted]
        count = len(pool)
    else:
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

# What a child has finished in each version. It sends back question numbers and a count, not the answers.
@app.get("/progress/{participant_id}")
def get_progress(participant_id: str):
    existing_ids = {trial["id"] for trial in TRIALS}
    progress = {}
    for session in load_sessions():  # oldest first, so the newest round of a version wins
        if session.get("participant_id", "").casefold() != participant_id.casefold():
            continue
        done = [result["trial_id"] for result in session["results"]]
        round_ids = session.get("round_trial_ids") or done
        remaining = [number for number in round_ids if number not in done and number in existing_ids]
        progress[session["version"]] = {
            "session_id": session["session_id"],
            "started_at": session["started_at"],
            "round_trial_ids": round_ids,
            "remaining_ids": remaining,
            "done": len(done),
            "total": len(done) + len(remaining),
            "score": sum(result.get("response") == "target" for result in session["results"]),
        }
    return progress


# Called after every question. New answers are added to the session; stored ones are never overwritten,
# so the app can safely send the same thing twice.
@app.post("/sessions")
def save_session(session: Session):
    with save_lock:
        sessions = load_sessions()
        record = next((saved for saved in sessions if saved["session_id"] == session.session_id), None)
        if record is None:
            record = session.model_dump()
            record["results"] = []
            sessions.append(record)

        stored_ids = {result["trial_id"] for result in record["results"]}
        record["results"] += [result for result in session.results if result["trial_id"] not in stored_ids]
        record["saved_at"] = datetime.now(timezone.utc).isoformat()
        write_sessions(sessions)
    return {"saved": True}