# RecLang
Mobile Project for Professor Xu and the UMD Department of Hearing and Speech Sciencess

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

## Getting results
Sessions are saved in `rec-lang-backend/data/`. Run `python export_results.py` there to make `results.csv`.
