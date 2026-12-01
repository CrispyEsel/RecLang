"""Turns the saved sessions into a spreadsheet file. Run: python export_results.py

This is a script on purpose, not a web address, so nobody else on the Wi-Fi can download results.
"""
import csv
import pathlib

from main import load_sessions

OUTPUT = pathlib.Path(__file__).parent / "data" / "results.csv"
SESSION_COLUMNS = ["session_id", "participant_id", "version", "started_at", "saved_at"]
TRIAL_COLUMNS = ["trial_id", "word", "category", "target_side", "response",
                 "reaction_ms", "reaction_since_last_prompt_ms", "replays", "audio_failed", "show_word", "answered_at"]

sessions = load_sessions()
if not sessions:
    print("No saved sessions yet.")
else:
    with OUTPUT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=SESSION_COLUMNS + ["trial_number"] + TRIAL_COLUMNS,
                                extrasaction="ignore")
        writer.writeheader()
        for session in sessions:
            for number, trial in enumerate(session["results"], start=1):
                writer.writerow({**trial, **{key: session.get(key) for key in SESSION_COLUMNS},
                                 "trial_number": number})
    print(f"Wrote {len(sessions)} session(s) to {OUTPUT}")