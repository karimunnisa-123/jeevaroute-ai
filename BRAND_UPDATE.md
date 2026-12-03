# JeevaRoute AI 6.0.1 — Brand Update

## Visual changes
- Removed the “Local demo session” profile label.
- Updated the sidebar identity to “Shaik Karimunnisa” with the role “Co-Founder · JeevaRoute AI”.
- Added a footer credit: “Built with purpose by Shaik Karimunnisa”.
- Refined the interface to a coastal botanical palette: deep teal, eucalyptus green, warm ivory, and restrained amber.
- Preserved simulation-mode, fictional-data, and human-led coordination disclosures.
- Added a stylesheet version query so browsers request the updated CSS after deployment.

## Files changed
- `templates/index.html`
- `static/styles.css`
- `app.py` (health-check version is now 6.0.1)
- `README.md`
- `UPGRADE_NOTES.md`

## Publish the update
After copying the updated files into your local repository:

```powershell
git add app.py templates/index.html static/styles.css README.md UPGRADE_NOTES.md BRAND_UPDATE.md
git commit -m "Brand JeevaRoute AI 6.0.1"
git push origin main
```

Render should automatically start a new deployment if auto-deploy is enabled. Check the deployment logs and `/api/health` before sharing the refreshed public URL.
