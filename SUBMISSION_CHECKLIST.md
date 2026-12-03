# Hackathon Submission Checklist — JeevaRoute AI

## Project readiness
- [ ] Run `python -m unittest discover -s tests -v` and save the test output.
- [ ] Run the app locally and verify every main navigation item.
- [ ] Fetch NDMA SACHET live feed from a laptop with internet. If unavailable, record the error accurately and demonstrate the official portal link plus fixture-backed parser test.
- [ ] Verify that an alert's original source link opens the NDMA SACHET source item when supplied.
- [ ] Generate preparedness briefs in English, Telugu and Hindi.
- [ ] Test CSV export and browser Print / Save as PDF.
- [ ] Test the interactive field map. Confirm all points say simulation / demo and all connectors say they are not road routes.
- [ ] Run Allocation Lab preview and check capacity, consent, vet-support and unique-vehicle constraints.
- [ ] Apply plan only after human review.
- [ ] Move a case through proposed → approved → in transit → arrived → reunified.
- [ ] Confirm agent activity is recorded.
- [ ] Reset to clean demo records before recording.

## Public demo safety
- [ ] Use fictional households, contacts, villages, coordinates and shelters only.
- [ ] Do not include API keys in GitHub, screenshots, logs or video.
- [ ] Set a strong `FLASK_SECRET_KEY` in deployment.
- [ ] Do not claim the prototype is an operational emergency dispatch service.
- [ ] Do not claim that map connectors are safe routes.
- [ ] Do not describe demo capacity units as official animal or vehicle standards.
- [ ] Explain that the alert feed is a source of warning messages, not an animal-specific evacuation instruction.

## Devpost materials
- [ ] Project title: JeevaRoute AI
- [ ] Tagline: Protect every life. Protect every livelihood.
- [ ] Add the concise project pitch from `PROJECT_PITCH.md`.
- [ ] Add the public deployment URL after verifying it works.
- [ ] Add the GitHub repository URL after removing `.env`, database files and personal data.
- [ ] Add the architecture diagram from `ARCHITECTURE.md`.
- [ ] Add at least 4 screenshots: Command Center, Live Alerts & Readiness, Allocation Lab, Field Map / Dispatch & Recovery.
- [ ] Record a focused 2–3 minute technical walkthrough using `DEMO_SCRIPT.md`.
- [ ] State limitations and simulated data honestly.
- [ ] Submit before the official Devpost deadline.
