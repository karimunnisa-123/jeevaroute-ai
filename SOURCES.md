# Sources and Data Provenance

These sources support the problem context and the alert-source integration. They do not certify the software or authorize operational use.

## Official alert source implemented

1. **National Disaster Management Authority (NDMA), SACHET — National Disaster Alert Portal.** The portal describes its CAP-based integrated alert system and supports public warning information, browser notifications and RSS feeds. https://sachet.ndma.gov.in/
2. **NDMA SACHET — CAP Feed page.** Lists all-India and state-wise RSS feed subscriptions and provides RSS / CAP XML interpretation guides. https://sachet.ndma.gov.in/CapFeed
3. **NDMA SACHET — all-India CAP RSS feed endpoint used by this prototype.** https://sachet.ndma.gov.in/cap_public_website/rss/rss_india.xml. The integration fetches this all-India feed on demand and filters returned alert text in the app. Confirm the current endpoint and the alert's original bulletin before a demo or any future integration.
4. **NDMA SACHET — FAQs.** Includes information about warning source responsibility, alert authenticity, location search and browser / RSS notifications. https://sachet.ndma.gov.in/FAQs

## Related official data catalogues (not currently integrated)

5. **India Meteorological Department (IMD) Public API Reference.** Lists forecast, nowcast, district warning, rainfall, marine, cyclone and other APIs. This catalogue is a future integration reference; the current app does not call IMD APIs. https://api.imd.gov.in/public/api_reference.html
6. **Ministry of Home Affairs / Press Information Bureau — Cell Broadcast Alert System for Disaster Warnings.** Describes the CAP-based Integrated Alert System and warning-generating agencies. https://www.pib.gov.in/PressReleasePage.aspx?PRID=2290380&lang=1&reg=22

## Animal-inclusive disaster management context

7. **Animal Welfare Board of India (AWBI), circulars and advisories.** Consult the current National Guidelines on Animal-inclusive Disaster Risk Reduction and related advisories through the official AWBI archive. https://www.awbi.gov.in/circulars
8. **National Disaster Management / Ministry of Home Affairs — Laws, Policies and Plans.** https://ndmindia.mha.gov.in/ndmi/laws-plans-and-policies
9. **Ministry of Home Affairs — Disaster Management Division.** https://www.mha.gov.in/index.php/disaster-management-division

## Model integration

10. **Google Gemini Interactions API overview.** https://ai.google.dev/gemini-api/docs/interactions
11. **Gemini model list / supported models.** Check currently available model IDs and access before configuring `GEMINI_MODEL`. https://ai.google.dev/gemini-api/docs/models

## Map technology

12. **Leaflet documentation.** https://leafletjs.com/reference.html
13. **OpenStreetMap copyright and attribution requirements.** https://www.openstreetmap.org/copyright

## Data provenance inside this project

- Seeded households, contact numbers, coordinates, shelters, capacities, vehicles and scenario alert are fictional.
- The official alert reader uses the NDMA SACHET all-India RSS endpoint listed above. Results are fetched on demand. There is no background polling or push subscription.
- The app does not currently call the IMD APIs listed above.
- Leaflet displays fictional points over OpenStreetMap tiles. The dotted assignment connector is not a road route.
- Preparedness checklist wording is locally authored and translated for the prototype; it is not an official animal evacuation guideline.
