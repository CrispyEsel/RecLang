# RecLang
Mobile Project for Professor Xu and the UMD Department of Hearing and Speech Sciences

## How to use
Clone this repository, but note that node-modules aren't pushed. To use the app, run
`npm install` inside the `rec-lang/` directory to install all NodeJS modules.

Next, go over to the `rec-lang-backend` directory using `cd rec-lang-backend`. Run `python3 -m venv .venv`, followed by `source .venv/Scripts/activate`, followed by `pip install -r requirements.txt` to download necessary Python dependencies. From there, run `uvicorn main:app` in a separate terminal.

## Running on an iPad
1. Put the iPad and your computer on the same Wi-Fi.
2. In `rec-lang-backend/`, run `uvicorn main:app --host 0.0.0.0`. Do this only on a network you trust,
   because the server has no password.
3. In `rec-lang/`, run `npx expo start` and open the project on the iPad.

The app finds the backend on the computer running Expo. To point it somewhere else, add
`EXPO_PUBLIC_API_URL=http://your-address:8000` to `rec-lang/.env.local`.

## How a test works
There are three versions: Real, Animated, and Animated + Text. Each has its own list of 12 word pairs, set in `LISTS` in `rec-lang-backend/main.py`. A test is 4 questions, one noun, one verb, one adjective and one preposition, picked at random.

For each question the participant sees two pictures for about 5 seconds, then hears the question. The app picks at random which word of the pair is asked for and which side it appears on. A touch only counts after the question has been spoken, and a touch moves to the next question. The child can tap to hear the question again, and if there is no touch the app moves on after about 5 seconds.

In Settings you can set the child ID and turn on "Show the word". A stopped test can be resumed from the home screen.

## Spoken questions
The questions are spoken with ElevenLabs. The recordings are pushed to this repository in `rec-lang-backend/audio/`, so you do not need an ElevenLabs account to run the app.

To change a word, a question or the voice, add `ELEVENLABS_API_KEY=your-key` to `rec-lang-backend/.env` (this file is not pushed), then run `python generate_audio.py` in `rec-lang-backend/` and commit the new files in `audio/`.

## Pictures
Put each picture in the folder for its version, named `<prefix>_<word>_<type>` in lowercase, with spaces as underscores. The type is `noun`, `verb`, `adjective` or `preposition`, and the file can be `.gif`, `.jpg` or `.png`.

- Real: `rec-lang-backend/image/regular/`, prefix `img`, for example `img_banana_noun.jpg`
- Animated: `rec-lang-backend/animation/regular/`, prefix `animated`, for example `animated_carrot_noun.gif`
- Animated + Text: `rec-lang-backend/animatedtext/` (or `animatedtext/regular/`), prefix `animatedtext`, for example `animatedtext_peas_noun.gif`

If either picture of a pair is missing, that question shows cat and dog placeholders instead. To list every picture that is missing, run the following in `rec-lang-backend/` while the backend is running:

`python -c "import main; [print('MISSING', v, main.image_path(v,w,c)) for v,ms in main.LISTS.items() for a,b,c in ms for w in (a,b) if not main.image_exists(main.image_path(v,w,c))]"`

## Getting results
Sessions are saved in `rec-lang-backend/data/`. Run `python export_results.py` there to make `results.csv`.

The app saves after every question and retries if the server can't be reached. Each row of `results.csv` is one question: the word asked for, which side was correct, the response (`target`, `distractor` or `none`), the reaction time in milliseconds, how many times the question was replayed, and whether the audio failed. These are touch speeds, and eye tracking is not part of the app yet.

The `data/` folder is not pushed to GitHub, so results stay on the computer running the backend. To clear them, stop the backend and delete `sessions.jsonl` and `results.csv`.