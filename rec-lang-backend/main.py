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
ANIMATIONS_DIR = pathlib.Path(__file__).parent / "animation"
ANIMATIONS_DIR.mkdir(exist_ok=True)
app.mount("/animation", StaticFiles(directory=ANIMATIONS_DIR), name="animations")
ANIMATED_TEXT_DIR = pathlib.Path(__file__).parent / "animatedtext"
ANIMATED_TEXT_DIR.mkdir(exist_ok=True)
app.mount("/animatedtext", StaticFiles(directory=ANIMATED_TEXT_DIR), name="animatedtext")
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

# A test is 4 questions: one noun, one verb, one adjective and one preposition, in a random order.
CATEGORIES = ["noun", "verb", "adjective", "preposition"]

# Where each version's pictures live (inside rec-lang-backend)
# (the first folder that holds the file is used; animatedtext may or may not have a "regular" subfolder)
IMAGE_FOLDERS = {
    "real": ["image/regular"],
    "animated": ["animation/regular"],
    "animated_text": ["animatedtext/regular", "animatedtext"],
}
# Tried in this order, so a folder can hold animated .gif files and still pictures
IMAGE_EXTENSIONS = ["gif", "jpg", "png"]
# Image files are named <prefix>_<word>_<type>, e.g. img_banana_noun.jpg or animated_carrot_noun.jpg
IMAGE_PREFIX = {"real": "img", "animated": "animated", "animated_text": "animatedtext"}
# Shown for any image that isn't in the folder yet (and for the animated lists until their images exist)
PLACEHOLDER_TARGET = "/image/regular/cat.jpg"
PLACEHOLDER_DISTRACTOR = "/image/regular/dog.jpg"

# Each matchup is two words. Which one is asked for, and which side it is on, is chosen at random every time.
LISTS = {
    "real": [
        ("banana", "bread", "noun"),
        ("shoe", "sock", "noun"),
        ("comb", "brush", "noun"),
        ("hammer", "shovel", "noun"),
        ("swim", "splash", "verb"),
        ("hug", "tickle", "verb"),
        ("pour", "stir", "verb"),
        ("clean", "dirty", "adjective"),
        ("blue", "red", "adjective"),
        ("sad", "happy", "adjective"),
        ("in", "out", "preposition"),
        ("aheadof", "behind", "preposition"),
    ],
    "animated": [
        ("carrot", "cracker", "noun"),
        ("shirt", "pants", "noun"),
        ("dish", "glass", "noun"),
        ("binoculars", "microscope", "noun"),
        ("jump", "kick", "verb"),
        ("eat", "drink", "verb"),
        ("squeeze", "stretch", "verb"),
        ("full", "empty", "adjective"),
        ("big", "little", "adjective"),
        ("long", "short", "adjective"),
        ("below", "above", "preposition"),
        ("toward", "awayfrom", "preposition"),
    ],
    "animated_text": [
        ("peas", "pizza", "noun"),
        ("coat", "hat", "noun"),
        ("clock", "picture", "noun"),
        ("circle", "triangle", "noun"),
        ("write", "erase", "verb"),
        ("bite", "blow", "verb"),
        ("cut", "decorate", "verb"),
        ("wet", "dry", "adjective"),
        ("many", "few", "adjective"),
        ("same", "different", "adjective"),
        ("over", "under", "preposition"),
        ("beside", "between", "preposition"),
    ],
}

# What the verbs are called in "Which one is ...?"
ING_FORMS = {
    "swim": "swimming", "splash": "splashing", "hug": "hugging", "tickle": "tickling",
    "pour": "pouring", "stir": "stirring", "jump": "jumping", "kick": "kicking",
    "eat": "eating", "drink": "drinking", "squeeze": "squeezing", "stretch": "stretching",
    "write": "writing", "erase": "erasing", "bite": "biting", "blow": "blowing",
    "cut": "cutting", "decorate": "decorating",
}
PLURAL_NOUNS = {"peas"}


def prompt_for(word, category):
    """The question the child hears."""
    if category == "noun":
        return f"Where are the {word}?" if word in PLURAL_NOUNS else f"Where is the {word}?"
    if category == "verb":
        return f"Which one is {ING_FORMS[word]}?"
    return f"Which one is {word}?"  # adjectives, and prepositions (awkward for now)


def image_path(version, word, category):
    """Link to e.g. /image/regular/img_clean_adjective.jpg, /animation/regular/animated_big_adjective.gif or
    /animatedtext/regular/animatedtext_peas_noun.gif ("ahead of" -> ahead_of). Uses whichever folder and file type
    exists; if none does, the first folder with .jpg (which then counts as missing)."""
    name = f"{IMAGE_PREFIX[version]}_{word.replace(' ', '_')}_{category}"
    for folder in IMAGE_FOLDERS[version]:
        for extension in IMAGE_EXTENSIONS:
            if image_exists(f"/{folder}/{name}.{extension}"):
                return f"/{folder}/{name}.{extension}"
    return f"/{IMAGE_FOLDERS[version][0]}/{name}.jpg"


def image_exists(url):
    return (pathlib.Path(__file__).parent / url.lstrip("/")).exists()


# One entry per matchup. Numbers: real 1-12, animated 13-24, animated_text 25-36.
TRIALS = []
for _version, _matchups in LISTS.items():
    for _word_a, _word_b, _category in _matchups:
        TRIALS.append({
            "id": len(TRIALS) + 1,
            "version": _version,
            "category": _category,
            "words": [_word_a, _word_b],
        })


def all_prompts():
    """Every sentence that can be spoken (either word of a matchup can be asked for). Used by generate_audio.py."""
    return sorted({prompt_for(word, trial["category"]) for trial in TRIALS for word in trial["words"]})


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


def build_round(trial):
    # Pick which word of the matchup is asked for, and which side it appears on
    target_word, other_word = random.sample(trial["words"], 2)
    category = trial["category"]
    target_image = image_path(trial["version"], target_word, category)
    distractor_image = image_path(trial["version"], other_word, category)
    if not (image_exists(target_image) and image_exists(distractor_image)):
        target_image, distractor_image = PLACEHOLDER_TARGET, PLACEHOLDER_DISTRACTOR

    if random.random() < 0.5:
        left, right, correct = target_image, distractor_image, "left"
    else:
        left, right, correct = distractor_image, target_image, "right"

    prompt = prompt_for(target_word, category)
    recording = audio_file(prompt)
    return {
        "id": trial["id"],
        "version": trial["version"],
        "word": target_word,
        "category": category,
        "prompt": prompt,
        # None until generate_audio.py has made the recording
        "audio": f"/audio/{recording.name}" if recording.exists() else None,
        "left": left,
        "right": right,
        "correct": correct,
    }


# Records selected type and result (stored in sessions)
@app.get("/tests/{version}/rounds")
def get_rounds(version: str, ids: str = ""):
    if version not in VERSIONS:
        return {"error": "Unknown version"}

    pool = [trial for trial in TRIALS if trial["version"] == version]

    if ids:
        # Resuming: only the questions this child hasn't answered
        wanted = {int(number) for number in ids.split(",") if number.isdigit()}
        chosen = [trial for trial in pool if trial["id"] in wanted]
        random.shuffle(chosen)
    else:
        # One random matchup of each word type, in a random order
        chosen = [random.choice([trial for trial in pool if trial["category"] == category])
                  for category in CATEGORIES]
        random.shuffle(chosen)

    return [build_round(trial) for trial in chosen]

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