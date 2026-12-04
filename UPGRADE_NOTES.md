# Full Release 6.0.0 — Integrated V1–V6 feature set

This full release combines the earlier V1 and V2 application with the planned preparedness, map, multilingual and submission-pack enhancements.

## V3 — Official alert intake and preparedness
- NDMA SACHET all-India CAP RSS reader with source provenance and keyword filter.
- Official alert ID is verified against the fetched feed before a SACHET-based preparedness brief is created.
- Preparedness Agent computes record completeness and resource/data gaps from current registry records.
- English, Telugu and Hindi checklist text.
- CSV export and browser print / Save as PDF.

## V4 — Interactive field map
- Leaflet and OpenStreetMap basemap.
- Fictional household/shelter points and assignment connectors.
- Map fallback if the external library is unavailable.
- No road routing / emergency navigation.

## V5 — Multilingual / AI
- Preserves optional Gemini structured inventory extraction via the Interactions API.
- Preserves deterministic local parser fallback.
- Browser speech capture and speech synthesis.
- Final matching and resource decisions remain deterministic and human-reviewed.

## V6 — Submission readiness
- Full project pitch and technical architecture.
- Updated demo script, official source list, test report and Devpost checklist.
- Updated run and deployment documentation.

## Testing in packaging environment
- 19 unit tests passed.
- Python modules compiled successfully.
- JavaScript syntax check passed.
- Live Flask launch and remote feed / map network access were not tested in the packaging environment because Flask was unavailable and external DNS was unavailable there.


## 6.0.1 — Brand and visual refinement
- Updated the sidebar identity to Shaik Karimunnisa, Co-Founder · JeevaRoute AI.
- Removed the “Local demo session” wording from the profile area.
- Added a page footer credit and a professional brand signature.
- Refined the color palette while preserving the existing forest/ivory visual identity.
- Preserved simulation and human-led coordination disclosures.


## Public-facing admin safety update
- Removed the demo reset action from the public Safe shelters page; it now offers a harmless data refresh.
- Added a protected Administrator tools panel that is hidden unless `DEMO_RESET_ENABLED=true` and a 32+ character `DEMO_RESET_TOKEN` are configured server-side.
- Protected `POST /api/reset-demo` with a constant-time token comparison. The destructive endpoint is unavailable by default.
