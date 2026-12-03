# JeevaRoute AI — Hackathon Project Pitch

## Title
**JeevaRoute AI — Animal-inclusive disaster preparedness and livelihood continuity**

## Tagline
**Protect every life. Protect every livelihood.**

## One-line description
A source-aware, multi-agent coordination prototype that helps responders prepare animal-inclusive household inventories, compare shelter and transport capacity, and track proposed handovers and reunification for smallholder livestock households.

## The problem
When floods, cyclones or severe weather threaten a rural community, household evacuation plans often have to account for more than people and buildings. Smallholder families may depend on cattle, buffaloes, goats, sheep and poultry for their livelihood. Their animals need suitable handling, shelter space, water, feed, veterinary attention and a way to reunite with their owners after the immediate emergency.

A fragmented picture of household inventories, shelter capacity, vehicle availability, care notes and owner consent makes coordination harder. An ordinary pet-rescue listing or one-at-a-time matching workflow does not necessarily solve the shared-resource allocation and recovery-tracking problem for livestock-owning households.

## The solution
JeevaRoute AI provides one operator workspace for household animal inventories, simulated shelter and transport resources, source-linked official alert intake, global resource allocation, preparedness checklists, field-map visualization and a human-reviewed recovery workflow.

### End-to-end workflow
1. A household inventory is entered manually or captured as a voice transcript in English, Telugu or Hindi. Optional Gemini structured extraction can parse explicit animal counts; owners must confirm them.
2. The operator can fetch NDMA SACHET's public all-India CAP RSS items and search by area or hazard keyword. Each alert retains source and publication metadata where available.
3. The Preparedness Agent creates an animal-inclusive generic checklist and highlights record/resource gaps. It does not infer an evacuation zone or issue an order.
4. The Resource Allocation Agent compares multiple households, shelters and vehicles together under shared constraints and explains feasible and infeasible cases.
5. A human dispatcher reviews and applies the plan, approves dispatch, tracks transit and shelter arrival, and later records reunification.
6. The field map visualizes simulated household/shelter points and proposed assignment connectors.

## What is technically interesting

- **Global constrained optimization:** the planner seeks the largest feasible household coverage, then considers explicit care-attention workflow flags and match quality while respecting shared shelter capacity and one-vehicle-per-household constraints.
- **Source-aware alert intake:** the NDMA SACHET feed is fetched on demand, parsed, filtered and linked to the original bulletin rather than relying on a made-up alert.
- **Preparedness analytics:** readiness is expressed as record completeness and explicit resource gaps, not a misleading disaster prediction score.
- **Multilingual human interface:** English, Telugu and Hindi inventory capture / checklist support with browser voice capabilities and optional Gemini extraction.
- **Auditable decisions:** each specialist agent has a narrow role, and the activity log records outputs and workflow changes.
- **Human-in-the-loop:** AI does not make final dispatch, shelter acceptance, medical or evacuation decisions.

## Differentiated focus
JeevaRoute is not presented as the world's first animal rescue or disaster application. Its specific hackathon implementation focuses on the combined workflow for smallholder livestock households: source-linked hazard context, consent-gated inventory, animal-care-aware shelter matching, joint household/resource optimization, preparedness gaps and owner reunification tracking.

## Technology stack
- Python 3.10+
- Flask REST endpoints
- SQLite
- JavaScript, HTML and CSS
- Leaflet + OpenStreetMap for interactive visualization
- NDMA SACHET CAP RSS for official alert intake
- Optional Google Gemini Interactions API for constrained multilingual inventory extraction
- Gunicorn / Render configuration for deployment starter

## Current prototype boundaries
All household, shelter, vehicle, coordinates and capacities are simulated. The SACHET feed source is official, but alert interpretation and preparedness outputs are not an official order. The map has no road routing, hazard depth, bridge closures or safe-navigation layer. Prototype animal units are not standards. No authentication is included, so do not collect real personal data in the public demo.

## Hackathon rubric alignment

| Rubric | Weight | Demonstrable evidence |
|---|---:|---|
| Technical Architecture & Engineering Depth | 35% | Modular agents, feed adapter, DB-backed workflow, global constrained optimizer, validation and tests |
| Innovation & Originality | 25% | Livestock-first workflow joining source-linked alerts, readiness gaps, joint allocation and reunification |
| Real-World Utility & Scalability | 25% | Practical data/resource coordination problem; extensible district, shelter and vehicle registries |
| Execution & Demo Clarity | 15% | Working local application, live alert-fetch attempt, multi-step simulated case and judge-facing demo script |

## Suggested live demonstration
Use fictional demo records. Start with the household dashboard, fetch the SACHET feed, search a relevant district keyword, select an alert, generate the Telugu preparedness brief, inspect consent/capacity gaps, run the global allocation preview, apply only after reviewing, view the interactive map, and progress one assignment through the human-approved recovery sequence.
