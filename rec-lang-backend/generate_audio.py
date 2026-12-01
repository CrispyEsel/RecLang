"""Makes one recording for every question that doesn't have one yet. Run: python generate_audio.py"""
import json
import os
import sys
import urllib.error
import urllib.request

from main import TRIALS
from tts import AUDIO_DIR, MODEL_ID, VOICE_ID, audio_file


def make_speech(text, api_key):
    request = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": MODEL_ID}).encode("utf-8"),
        headers={"xi-api-key": api_key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def main():
    api_key = os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        sys.exit("No key found. Put ELEVENLABS_API_KEY=your-key in rec-lang-backend/.env")

    AUDIO_DIR.mkdir(exist_ok=True)
    for prompt in sorted({trial["prompt"] for trial in TRIALS}):
        path = audio_file(prompt)
        if path.exists():
            print(f"Already have: {prompt}")
            continue
        try:
            path.write_bytes(make_speech(prompt, api_key))
        except urllib.error.HTTPError as error:
            sys.exit(f"ElevenLabs refused ({error.code}): {error.read().decode(errors='replace')}")
        except urllib.error.URLError as error:
            sys.exit(f"Could not reach ElevenLabs: {error.reason}")
        print(f"Made: {prompt}")


if __name__ == "__main__":
    main()
