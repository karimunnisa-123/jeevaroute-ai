# JeevaRoute AI — 3-minute judge demo script

## 0:00–0:20 — Problem and positioning

"JeevaRoute AI is an animal-inclusive disaster preparedness coordination prototype for smallholder livestock households. During a cyclone or flood, responders need a shared view of household inventories, care needs, shelter capacity, vehicles, consent and later reunification. We focus on that coordination workflow rather than a generic chatbot."

## 0:20–0:45 — Household registry and multilingual input

Open **Households**. Register a fictional household with a small animal inventory. Show the language selector and Speak Inventory input if browser support is available. Explain that Gemini can structure explicit counts when configured, but the owner confirms every count.

## 0:45–1:10 — Official alerts and preparedness

Open **Live alerts & readiness**. Refresh the NDMA SACHET feed. Search a state/district/hazard keyword. Open the original bulletin link. Select **Build preparedness brief**. Show record completeness, consent/contact gaps, shelter facility gaps and the generic animal-inclusive checklist. Switch to Telugu or Hindi and use Read Aloud if the browser has a matching voice.

Say: "The warning feed is source-linked. Our app does not reinterpret it as an animal evacuation order. Preparedness outputs are generic prompts for human review."

## 1:10–1:45 — Global allocation

Open **Allocation Lab** and click Refresh Preview. Show feasible household/shelter/vehicle combinations and cases held for review. Explain the hard constraints: consent, species support, shared shelter capacity, veterinary-support flag where explicitly requested, and one vehicle per household. Click Apply only after reviewing the preview.

## 1:45–2:10 — Field map

Open **Field Map**. Show household and shelter markers and dotted assignment connectors. Explain that every point is fictional demo data and each connector represents an assignment relationship, not a road route.

## 2:10–2:40 — Human handover and recovery

Open **Dispatch & Recovery**. Show the sequence: Proposed → Approved → In transit → Arrived → Reunified. Progress one case only as a simulated human-reviewed demonstration. Explain that a vehicle is released after confirmed arrival and that owner reunification closes the case.

## 2:40–3:00 — Architecture and close

Open **Agent Activity**. Point to the specialist agents and audit trail. Close with:

"The technical contribution is an auditable multi-agent workflow combining source-linked alerts, a livestock preparedness checklist, joint constrained resource allocation and post-event reunification tracking. It is a simulation-first prototype and not a live emergency dispatch product."

## Demo fallback plan

- If the NDMA feed is unavailable during the demo, say the live source could not be reached at that moment. Open the SACHET portal separately and show the local parser/preparedness test report. Do not fabricate alert cards.
- If Leaflet or OSM tiles fail, use the existing command-centre schematic and explain the interactive map fallback.
- If Gemini is not configured, use the rule-based demo and state that Gemini extraction is optional.
