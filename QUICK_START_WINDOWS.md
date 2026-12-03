# JeevaRoute AI 6.0.0 — Windows Quick Start

## Fresh installation

1. Extract `jeeva_route_ai_full_release_v6.zip` into a new folder.
2. Open the extracted `jeeva_route_ai` folder in VS Code.
3. Open the VS Code terminal and run:

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python app.py
```

4. Open `http://127.0.0.1:5000` in Chrome or Edge.

## Keep records from your earlier V1/V2/V2.1 folder

The full-release ZIP intentionally does not contain a database. To keep your existing fictional demo household records:

1. Stop the older app with `Ctrl+C` in its terminal.
2. Keep the older project folder as a backup.
3. In the new release folder, create an `instance` folder if it does not exist.
4. Copy the old `instance\jeeva_route.db` into the new release's `instance` folder.
5. Start the new release as described above.

The app uses the same SQLite tables for the included upgrades. Do not copy your `.env` file into a public GitHub repository. If the copied database has been manually modified or is corrupted, start with a fresh database instead.

## Optional Gemini extraction

1. Copy `.env.example` to `.env`.
2. Add your Google AI Studio key to `GEMINI_API_KEY`.
3. Leave `GEMINI_MODEL=gemini-3.8-flash` unless you have checked Google's current model availability.
4. Restart Flask.

Gemini only extracts explicit animal counts from text. The counts still require owner confirmation. The app's shelter matching and resource allocation are deterministic and human-reviewed.

## External connections

- The NDMA SACHET alert reader needs internet access to fetch the official RSS feed.
- The interactive Leaflet / OpenStreetMap map needs internet access to download its library and map tiles.
- If either service is unavailable, the local dashboard and simulation should remain usable. The app shows an unavailable/fallback message instead of inventing data.

## Demo safety

Use the included fictional records for judging. Do not add real people's names, phone numbers or precise addresses to a public demo. This prototype does not provide safe road routing, emergency dispatch, medical advice or shelter certification.
