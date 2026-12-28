# 💡 Bulb Home — Self-Hosted Family Learning Hub

[![Verify Setup (macOS, Windows, Linux)](https://github.com/MahadevanSrinivasan/bulb-home/actions/workflows/ci.yml/badge.svg)](https://github.com/MahadevanSrinivasan/bulb-home/actions/workflows/ci.yml)

Run your own private, ad-free, zero-tracking **Family Learning Hub** (**SpellBulb** + **MathBulb** + **ChessBulb**) right on your **home Wi-Fi**—with **zero `npm install`**, a scannable **QR code** for kids' iPads & phones, an in-browser **Family Setup** page, and **Agent RSI Performance Export**.

---

## 🚀 60-Second Home Wi-Fi Quickstart

Requirements: [Node.js](https://nodejs.org/) 18+ on any Mac, Windows, Linux laptop, or Raspberry Pi on your home Wi-Fi.

```bash
git clone https://github.com/MahadevanSrinivasan/bulb-home.git
cd bulb-home
node start.js
```

That's it! No `npm install`, no accounts, no cloud bill.

`node start.js` automatically:
1. Detects your computer's local Wi-Fi IP (`http://192.168.x.x:8080`).
2. Prints a **scannable QR code** in your terminal (and in the browser at **📱 Open on iPad / Phone**).
3. Creates your private `data/family-config.json` (gitignored so your family's names and progress stay strictly on your home network).

Point your kid's iPad or phone camera at the QR code and tap to open!

---

## ⚙️ Easy Customization (Two Ways)

### 1. In the Browser (No code needed)
Open **`http://<your-ip>:8080/setup.html`** (or click **⚙️ Family Setup** on the Hub):
- Set your **Family Hub Name**, tagline, and theme.
- Add or rename your **kids' profiles**, avatars, and age modes (`Age 4–5` / `Age 8–9`).
- Paste each child's weekly **School Spelling List**—it syncs directly into SpellBulb.
- Choose **MathBulb** defaults (Step-by-Step, Slow Think, or Fast; questions per round).

### 2. Direct JSON / AI Agent (RSI Loop)
**SpellBulb**, **MathBulb**, and **ChessBulb** all include one-click **🤖 Copy for Agent (RSI)** and **⬇ Download JSON** buttons:
1. After a few practice rounds, click **Copy for Agent (RSI)**.
2. Paste the report into your favorite AI coding agent (Antigravity, Claude, Gemini, etc.).
3. Ask the agent to update `data/family-config.json` with a targeted weekly word list, add new phonics hints, or tune MathBulb decks based on your child's exact misspellings, response times, and System 2 trap patterns!

---

## 🧩 Included Apps & Dropping In More

- **💡 SpellBulb** (`apps/spellbulb/`): Calm spelling practice with browser speech synthesis, LCS character diff, Leitner spaced repetition, Pre-Reader mode, school lists, and RSI export.
- **🧮 MathBulb** (`apps/mathbulb/`): Think-slow System 2 mental math with step-by-step scaffolding, sanity-check estimates, trap catching, scratchpad, local Wi-Fi progress sync, and RSI export.
- **♟️ ChessBulb** (`apps/chessbulb/`): RSI-friendly Woodpecker chess tactics trainer (406 CC0 Lichess puzzles across Foundations, Tactics, Combos, and Openings & Traps), voice & zero-click dwell modes, every-move checklist, and RSI export.
- **➕ Drop-In Slot (`apps/`)**: Drop any static web app into `apps/<app-name>/` with an `index.html` and optional `app.json`—Bulb Home discovers it automatically! See [`apps/README.md`](apps/README.md).

---

## 🔒 Privacy First
- **100% local on your home Wi-Fi**—no external analytics, no cloud login, no tracking.
- Family config (`data/family-config.json`) and cross-device progress (`data/progress.json`) stay on your own machine and are excluded from Git via `.gitignore`.
- Optional custom port: `PORT=3000 node start.js`.
