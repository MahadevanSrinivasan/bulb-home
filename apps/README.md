# Adding a New Bulb App (e.g., ChessBulb)

Bulb Home automatically discovers any folder inside `apps/` that contains an `index.html`.

## Drop-In Steps (30 seconds)

1. Copy or clone your app folder into `apps/` (for example, `apps/chessbulb/`).
2. Add an optional `apps/chessbulb/app.json` manifest to customize its tile on the Family Hub:

```json
{
  "id": "chessbulb",
  "name": "ChessBulb",
  "icon": "♟️",
  "tagline": "Calm chess puzzles & tactics practice.",
  "accent": "#10b981",
  "order": 3
}
```

3. Refresh the Family Hub (`/`). Your new app tile appears automatically—no edits to `start.js` required!

## Optional Family Config & Local Sync

Any app inside `apps/` can read the family's shared customization file and save cross-device progress on the home Wi-Fi:

- `GET /api/config` — returns `data/family-config.json` (family name, kids' profiles, custom lists)
- `GET /api/kids/progress` & `POST /api/kids/progress` — local JSON progress store shared across iPads and phones on your home Wi-Fi
