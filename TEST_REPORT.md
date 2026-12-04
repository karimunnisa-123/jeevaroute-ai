# JeevaRoute AI — Test Report (6.0.2)

## Automated unit tests

Run command:

```bash
python -m unittest discover -s tests -v
```

Latest result after the protected administrator reset update: **24 tests passed**.

Coverage includes:
- English, Telugu and Hindi explicit animal inventory parsing.
- Animal-unit calculation.
- Shelter species compatibility and score normalization.
- Consent gating.
- Veterinary-support requirement matching.
- Shared shelter-capacity and unique-vehicle allocation constraints.
- Global optimizer care-attention tie-break.
- Manual review when no suitable vehicle exists.
- SACHET-style RSS/CAP field extraction, severity parsing, publication timestamp parsing and area filtering.
- Rejection of non-HTTP(S) source links.
- Flood hazard checklist selection.
- English, Telugu and Hindi preparedness checklist generation.
- Invalid-language fallback to English.

## Static checks

- Python compilation: `app.py`, `agents.py`, `intelligence.py`, `security.py`.
- JavaScript syntax: `node --check static/app.js`.
- Demo-reset security checks: disabled-by-default behavior, minimum token length, missing/wrong token rejection, and valid-token matching.
- ZIP integrity check performed when building the release archive.

## Integration-test limitation

The build environment used for packaging did not have Flask installed and could not resolve external hostnames. Therefore the complete Flask server, live NDMA HTTP request and external Leaflet/OpenStreetMap rendering were not launch-tested in this build environment. The SACHET parser and preparedness logic were unit-tested against a local fixture. The protected demo-reset token helper was unit-tested; the Flask HTTP endpoints still need to be smoke-tested after dependencies are installed. Install dependencies on the user's laptop, run the application, and verify the on-demand external integrations before the final public demo.
