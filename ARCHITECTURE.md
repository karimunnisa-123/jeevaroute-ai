# JeevaRoute AI — Technical Architecture (6.0.0)

## Architecture overview

JeevaRoute is a Flask application with a browser-based operator console, a SQLite persistence layer, deterministic specialist agents, an optional Gemini extraction adapter, an NDMA SACHET RSS adapter and an interactive Leaflet map.

```mermaid
flowchart TB
    UI[Browser dashboard] --> API[Flask API]
    API --> DB[(SQLite)]
    API --> ORCH[Agent orchestrator]
    API --> RSS[NDMA SACHET RSS adapter]
    API --> PREP[Preparedness Agent]
    RSS --> PREP
    DB --> PREP
    ORCH --> INV[Animal Inventory Agent]
    INV --> GEM[Optional Gemini structured extraction]
    ORCH --> MATCH[Shelter Matching Agent]
    MATCH --> LOG[Logistics Agent]
    LOG --> OPT[Resource Allocation Agent]
    OPT --> HUMAN[Human dispatcher review]
    HUMAN --> REC[Recovery Agent]
    UI --> MAP[Leaflet + OpenStreetMap basemap]
```

## Runtime components

| Component | Responsibility | Decision boundary |
|---|---|---|
| Flask API | Validates requests, persists records, exposes dashboard and analysis endpoints | Does not issue public emergency orders |
| SQLite | Stores fictional demo households, shelters, vehicles, assignments, settings and audit logs | Local prototype persistence only |
| Alert Agent | Summarizes manually entered scenario context | Manual input is explicitly not verified |
| Official Alert Intake Agent | Fetches and parses NDMA SACHET all-India CAP RSS items on demand | Preserves provenance; does not dispatch |
| Animal Inventory Agent | Extracts explicit species/count pairs | Requires human confirmation; does not infer unknown counts |
| Shelter Matching Agent | Applies species, demo capacity and listed facility gates | Cannot certify shelter readiness |
| Logistics Agent | Finds a vehicle with enough listed demo capacity | Does not produce route guidance |
| Resource Allocation Agent | Jointly optimizes a batch under shared shelter capacity and one-vehicle constraints | Preview and apply are separate; human approval required |
| Preparedness Agent | Summarizes record completeness, resource gaps and generic multilingual checklist | Does not predict impact, issue orders or assess animal medical risk |
| Recovery Agent | Generates care, arrival and reunification checklist | Owner / responder confirmations remain necessary |
| Gemini adapter | Converts multilingual text into constrained animal-count JSON | Optional; no final allocation authority |
| Leaflet map | Displays fictional points and assignment connectors on OSM tiles | No road routing or hazard-safe route layer |

## Main data entities

- `households`: owner label, village, optional contact, latitude/longitude, animal counts, special-care notes, consent flag and workflow status.
- `shelters`: simulated point, demo capacity, occupied units, supported species, water/feed/vet availability and contact label.
- `vehicles`: demo vehicle label, listed capacity and availability.
- `assignments`: household/shelter/vehicle relationship, workflow status and JSON explanation plan.
- `agent_logs`: agent name, household link, message, level and timestamp.
- `settings`: manual demo alert text and severity.

The new live alert feed is fetched on demand and is not stored as a long-term alert archive. Preparedness briefs are generated on request and can be exported as CSV or printed to PDF from the browser.

## API surface

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/dashboard` | Dashboard records and metrics |
| POST | `/api/households` | Register demo household |
| POST | `/api/optimization-preview` | Non-mutating global optimizer preview |
| POST | `/api/optimization-apply` | Apply optimized pending proposals |
| POST | `/api/assignments/{id}/status` | Human-reviewed workflow transition |
| POST | `/api/alert` | Update manual demo scenario |
| GET | `/api/official-alerts?q=...` | Fetch/filter NDMA SACHET feed |
| POST | `/api/preparedness` | Generate preparedness brief from manual scenario or a fetched SACHET item ID |
| GET | `/api/field-map` | Map-safe subset of household/shelter/assignment data |
| POST | `/api/reset-demo` | Restore fictional demo data |
| GET | `/api/health` | Health and version metadata |

## Trust boundaries and safety controls

1. The SACHET adapter uses a fixed NDMA feed URL rather than accepting an arbitrary user URL, reducing server-side request forgery exposure.
2. Feed items are parsed as XML; the UI escapes all feed text before inserting it into HTML. Original bulletin links are only rendered for HTTP(S) links.
3. Official-alert-based preparedness requests submit an alert identifier; the server checks it against the cached/fetched SACHET feed before producing the brief.
4. The optimizer excludes households without owner consent and never reuses a vehicle or exceeds shared prototype shelter capacity.
5. Preview does not persist reservations. Apply only cancels and replaces pending proposals; approved / in-transit / arrived cases remain locked.
6. State changes follow a fixed transition graph. Approval checks consent.
7. AI extraction only structures explicit counts; owner confirmation is required.
8. No external alert is interpreted as an animal-specific evacuation command.
9. The map has clear simulation labeling; connectors are not road routes.
10. The prototype is not production-safe for personal data without authentication, role authorization, encryption, backups and privacy governance.

## External services

- NDMA SACHET RSS: `https://sachet.ndma.gov.in/cap_public_website/rss/rss_india.xml`
- NDMA SACHET portal: `https://sachet.ndma.gov.in/`
- OpenStreetMap standard tile service via Leaflet: `https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png`
- Leaflet browser library: `https://unpkg.com/leaflet@1.9.4/dist/leaflet.js`
- Optional Gemini Interactions API: `https://generativelanguage.googleapis.com/v1beta/interactions`

External calls fail independently: the local simulation remains available if a feed or map service cannot be reached. External service availability, rate limits and terms should be checked before any production use.
