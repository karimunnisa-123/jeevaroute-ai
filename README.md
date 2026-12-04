# JeevaRoute AI — Full Release ---"https://jeevaroute.onrender.com/"

**Protect every life. Protect every livelihood.**

JeevaRoute AI is a simulation-first, multi-agent coordination prototype for animal-inclusive disaster preparedness. It focuses on smallholder livestock households that may need coordinated support for animals during floods, cyclones, severe weather and other emergencies.

> **Critical safety boundary:** This is a hackathon prototype, not an emergency dispatch service. All seeded households, people, villages, coordinates, shelters, capacities, vehicles and scenario alerts are fictional. The app can fetch source alert messages from the NDMA SACHET CAP RSS feed, but it does not determine affected zones, issue evacuation orders, verify shelter acceptance, inspect roads, measure flood depth or certify routes as safe. In a real emergency, follow official district / State Disaster Management Authority instructions and coordinate with authorized responders and veterinarians.

## What's included in this full release

### V1 — Core response workspace
- Command-centre dashboard with household, animal, shelter and vehicle metrics.
- Household registry with consent acknowledgement, animal counts and special-care notes.
- SQLite persistence, activity log, human-reviewed case statuses and an optional administrator-only demo reset (disabled by default).
- Fictional coastal response-area schematic.

### V2 — Global resource allocation
- Six original workflow agents: Alert, Animal Inventory, Shelter Matching, Logistics, Recovery and Resource Allocation.
- Explainable shelter matching using listed species compatibility, prototype capacity units, care facilities and approximate straight-line proximity.
- Global batch optimization across multiple households instead of a first-match-per-household workflow.
- Shared shelter-capacity constraints, one-use-per-vehicle constraints, owner-consent gating and veterinary-support matching when owner-entered notes explicitly request it.
- Non-mutating Allocation Lab preview and separate apply action.
- Human approval and sequential status transitions: proposed → approved → in transit → arrived → reunified.

### V3 — Official alert intake and early preparedness
- On-demand reader for the NDMA SACHET all-India CAP RSS feed.
- Alert cards retain the original source link, parsed area, event, severity and publication time when the feed supplies those fields.
- Search/filter alert text by a state, district, location or hazard keyword.
- Preparedness Agent creates a rule-based animal-inclusive checklist using the selected source alert and the current household / shelter / vehicle registry.
- Readiness reporting includes record-completeness percentage, consent gaps, missing contacts, listed shelter water/feed/veterinary facilities, aggregate animal demand and listed demo transport capacity.
- CSV export and browser print / Save as PDF.
- Preparedness checklist content in English, Telugu and Hindi.

### V4 — Interactive field map
- Leaflet-based map with OpenStreetMap basemap and attribution.
- Household and shelter markers with safe, limited demo popups.
- Dotted household-to-shelter assignment connectors.
- Fit-all-points control and a fallback message if the map library or tiles are unavailable.
- Every map point and connector is labeled as fictional / illustrative. There are no turn-by-turn routes or road-safety overlays.

### V5 — Multilingual and model integration
- Optional Gemini structured extraction for explicit animal counts in English, Telugu and Hindi.
- Local rule-based parser fallback if Gemini is not configured or unavailable.
- Browser speech recognition for inventory capture where supported.
- Browser text-to-speech for English, Telugu and Hindi preparedness checklists where voices are installed.
- Gemini is used for language-to-structure extraction only; matching, allocation and safety gates remain deterministic and human-reviewed.

### V6 — Submission and operations pack
- Project pitch, technical architecture, allocation algorithm notes, official source list, test report, judge-facing demo script and submission checklist.
- Windows and Unix run scripts.
- Render deployment starter configuration.
- No API key or database is packaged in the ZIP.

## Run locally on Windows

1. Install Python 3.10 or newer.
2. Extract the ZIP and open the `jeeva_route_ai` folder in VS Code.
3. Open the VS Code terminal and run:

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

4. Open `http://127.0.0.1:5000` in Chrome or Edge.

You can run the local simulation without a Gemini API key. For the optional live NDMA feed, the app host needs internet access. The interactive basemap also needs internet access to load Leaflet and OpenStreetMap tiles. If either is unavailable, the rest of the local application continues to work and shows a clear unavailable/fallback state.

### One-click Windows start

You can also double-click `run_windows.bat`. It creates the virtual environment if needed, installs the requirements and starts Flask.

## Optional Gemini integration

1. Copy `.env.example` to `.env`.
2. Add your Google AI Studio API key to `GEMINI_API_KEY`.
3. Keep the key server-side. Do not put it in HTML, JavaScript, a public repository or a screen recording.
4. Restart the app.

`GEMINI_MODEL` defaults to `gemini-3.8-flash`. This is configurable. The model is only asked to extract explicit animal counts into a constrained JSON object. Counts must still be checked by the household owner or an authorized person. If the API is not configured or fails, the local parser is used.


### Protected demo reset (optional administrator tool)

The public interface does not show a demo-reset action by default, and the reset API returns `404` unless explicitly enabled. To enable it temporarily for a trusted administrator, set both server-side environment variables:

- `DEMO_RESET_ENABLED=true`
- `DEMO_RESET_TOKEN` to a randomly generated secret of at least 32 characters

When enabled, an **Administrator tools** panel appears in the footer. The administrator must enter the token before restoring the fictional starter dataset. The token is checked server-side using a constant-time comparison and is never returned by the status endpoint. Do not enable this on an untrusted public instance. Disable it again after use by setting `DEMO_RESET_ENABLED=false` and removing the token.

## Main application workflow

1. Open **Command center** and inspect the SIMULATION MODE badge.
2. Register a fictional household, using typed animal counts or browser voice capture. Confirm all extracted counts manually.
3. Open **Live alerts & readiness** and refresh the NDMA SACHET feed. You may filter the all-India feed by a location / hazard keyword.
4. Open an alert's original bulletin before relying on its contents. Select **Build preparedness brief** to generate a checklist and data/resource gap summary. Alternatively, build a brief from the manual demo scenario.
5. Select English, Telugu or Hindi. Use **Read aloud** if the browser has a suitable speech voice installed. Export CSV or Print / Save PDF for the brief.
6. Open **Allocation lab** and run a non-mutating global preview. Review feasible proposals and cases held for human coordination.
7. Apply the optimized plan only after reviewing it. Only pending / unapproved proposals are replaced; approved, in-transit and arrived cases remain locked.
8. Open **Field map** to inspect fictional household and shelter points and assignment connectors. These connectors are not road routes.
9. Open **Dispatch & recovery** and progress a case only through the human-reviewed sequence: approve → in transit → arrived → reunified.
10. Open **Agent activity** to inspect the audit trail.
11. Keep the demo reset disabled on the public deployment. If you need to restore the fictional dataset, enable it temporarily with a strong server-side administrator token, use the protected Administrator tools panel, then disable it again.

## Agent architecture

```text
NDMA SACHET CAP RSS (on-demand)       Manual demo hazard scenario
                 |                               |
     Official Alert Intake Agent              Alert Agent
                 |                               |
                 +---------------+---------------+
                                 |
                Preparedness Agent (rules-based)
                   |         |          |
             Data gaps   Animal needs  Multilingual
               report    & resources    checklist

Household form / voice transcript
                 |
       Animal Inventory Agent
                 |
       Shelter Matching Agent <---- Shelter registry
                 |
          Logistics Agent <--------- Vehicle registry
                 |
    Resource Allocation Agent
     (global constrained optimizer)
                 |
       Human dispatcher review
                 |
          Transport status
                 |
           Recovery Agent
                 |
      Owner contact / reunion
```

The agents have narrow responsibilities and produce auditable outputs. The matching and allocation algorithms are deterministic and explainable. Gemini is optional for language-to-structure extraction; it is not the final authority for emergency or allocation decisions.

## Important algorithm definitions and limitations

- **Animal units** are illustrative prototype weights used only to test resource matching. They are not official animal, shelter, transport or veterinary standards.
- **Care-attention points** are simple workflow flags derived from owner-entered notes. They are not a medical severity score, diagnosis or veterinary triage.
- **Record completeness** measures whether four data fields (owner consent, contact, inventory and coordinates) are present. It is not a measure of household safety or disaster risk.
- **Shelter flags** are only as accurate as the supplied registry. They do not confirm actual acceptance, sanitation, quarantine, disease control, handling staff, feed/water stock or veterinary readiness.
- **Map connectors** show a proposed household-to-shelter relationship. They are not road routes, navigation instructions or proof of safe access.
- **Official alerts** are shown with source provenance where parsed. The app does not calculate official impact zones or reinterpret CAP alerts as animal-specific evacuation instructions.

See `ALLOCATION_ALGORITHM.md` for optimizer details, `ARCHITECTURE.md` for system design, `SOURCES.md` for official references and `DEMO_SCRIPT.md` for a judge-facing walkthrough.

## Tests

Run:

```bash
python -m unittest discover -s tests -v
```

The package includes unit tests for animal parsing, shelter matching, consent gates, global optimization, RSS/CAP parsing, alert filtering and English/Telugu/Hindi preparedness output.

## Deployment notes

`Procfile` and `render.yaml` are provided as a starting point for a Python web host. Configure a strong `FLASK_SECRET_KEY` and a supported Python runtime. The default SQLite path is local to the app instance. On ephemeral hosting, records can reset after a restart or redeploy. Use only fictional demo records for a public hackathon deployment unless you first add authentication, role-based access, encryption, data retention controls, secure database storage and informed-consent processes.

## Before any real-world pilot

- Obtain authorization and guidance from the District Disaster Management Authority, State Disaster Management Authority, Animal Husbandry Department, veterinary services, shelter operators and animal-welfare partners.
- Use only approved alert feeds and preserve source, timestamp, area, severity and expiry information.
- Validate real shelter capacity, species capability, quarantine, disease control, biosecurity, water, fodder, handling, animal welfare and veterinary requirements.
- Validate road closures, bridge status, flood depth and responder-approved routes before any navigation or dispatch feature is considered.
- Protect precise household locations and contact details. Add authentication, role-based access, encryption, audit retention, backups and secure hosting.
- Conduct field testing with authorized responders and veterinarians. Do not use AI-generated recommendations as a substitute for their decisions.


## 6.0.1 visual update
- Replaced the local demo account label with the co-founder identity.
- Added a branded footer credit: Built with purpose by Shaik Karimunnisa, Co-Founder.
- Refined the palette to a coastal botanical theme: deep teal, eucalyptus, warm ivory and restrained amber.
