# System-Based Chess Thinking — Every-Move Checklist

Run these steps **in order** on every move during rapid games.

---

## Step 1 — Opponent's Threats *(Stop first, every single move)*

1. **What changed?** Check what their **just-moved** piece attacks *and* any lines that opened behind it (discovered attacks, pins).
2. **Free-move test:** *"If I gave them another turn right now, what is their worst check, capture, or 1-jump fork (especially `c7`/`f7`)?"*
3. **Real threat vs. false alarm:**
   - **False alarm** (equal or worse trade for them) → ignore it and move to **Step 2**.
   - **Real threat** (losing material or getting mated) → answer it first.
   - **How to answer:** Prefer **active defense** (block + attack back, e.g. `c3` kicking a bishop). Only ignore a threat to counterattack if **your** counterattack is stronger and **their** threat does **not** land with check.

---

## Step 2 — Attackable Weaknesses *(If Step 1 is clear)*

Scan your opponent's camp for:
- **Loose (undefended) pieces** you can fork, pin, or attack twice.
- **Overloaded defenders** — one piece guarding two jobs (e.g. back-rank mate + a piece).
- **Isolated pawns & outposts** — pawns with no friendly pawns on neighboring files. Blockade the square directly in front of them with a knight (no enemy pawn can ever kick it away).

---

## Step 3 — Improve Your Worst-Placed Piece *(If Steps 1 & 2 are clear)*

- Avoid random pawn moves or moving pieces that are already active.
- Check the **corners and edges** first:
  - **Rooks** → open files (columns with no pawns).
  - **Knights** → off the rim (`a`/`h` files) toward the center or an outpost.
  - **Bishops** → out past your center pawns (`c4`/`c5`), never blocking your own unmoved `d`-pawn (`d3`/`d6`).

---

## Final 3-Second Blunder Check *(Before clicking)*

- Especially when you're excited to grab a piece:
  > *"Does the move I'm about to play leave my queen, rook, or king hanging?"*

---

## Between Games — Woodpecker Pattern Training

- Pick **one fixed set** of 200–300 tactical puzzles you can solve at **75–85% accuracy** on Cycle 1.
- Repeat the **exact same set** in half the time each cycle (e.g., 4 weeks → 2 weeks → 1 week → 3 days) until accuracy passes **90%+**.
- **Goal:** Move forks, pins, batteries, and overloaded defenders from slow calculation (**System 2**) into instant sight (**System 1**) so Steps 1 and 2 happen in seconds under clock pressure.

---

## Added Lessons *(Mastery & Game Reviews)*

1. **Break Recapture Autopilot (*Zwischenzug*):** Before automatically recapturing a piece, check if you have a forcing in-between check first (e.g., `Bxf7+`).
2. **Not All "Equal Trades" Are Equal:** Don't trade your active monster piece (like a central outpost knight) for your opponent's trapped "tall pawn" bishop.
3. **Skip Poisoned Pawns When Undeveloped:** King safety and developing your pieces beat grabbing a side pawn (`Qxb2`) while your king is still uncastled in the center.
4. **Count Attackers on a Pinned Piece:** When your opponent pins your `f6`/`f3` knight and piles onto it (3 attackers vs. 2 defenders), trade off an attacker right away (e.g., `Bxd5`) before your king shelter gets ripped open.
5. **Back-Rank Skewer Radar:** When an enemy rook owns an open file aiming at your back rank and your king and rook share that rank, step your king off the back rank (`Kd7`/`Kf7`) before `Rh8+` skewers them.
6. **Never Move a Piece Pinned to Your Queen:** Before moving a knight or bishop (especially to capture), check if an enemy bishop or rook is X-raying your queen behind it (`Bg4 → Nf3 → Qd1`). Don't move the pinned piece — unpin your queen or answer the other threat first (e.g., `Bc4` / `Ba4`, and if `Nxf3+` recapture with `gxf3`).
7. **Stop Passed Pawns Near Promotion First:** An enemy pawn 1–2 squares from promotion (`c2`/`d3`) is effectively a **queen threat** — treat it as a top-priority Step 1 threat before grabbing side pawns (like `bxa6`).
8. **Equal Attackers vs. Defenders Favors the Defender:** Before capturing on a defended square (`Qxe4`), count your attackers vs. their defenders — including X-ray pieces behind the defender (`Re1` behind `Qe2`). On a **2-on-2** capture, the defender recaptures last and wins a full piece; you need strictly more attackers (3-on-2) to win a pawn.
9. **A Pinned Piece Doesn't Actually Guard Squares:** When your rook or bishop pins an enemy pawn or piece to their king, that pinned defender is frozen — you can safely land on squares it *looks* like it defends (`Nb5#` past a pinned `c6` pawn, `Ra8#` past a pinned `b7` bishop).

---

## 3 Starter Openings & Top 2 Trap Defenses

- **As White (Italian Game):** `e4` → `Nf3` → `Bc4` → **Castle kingside (`O-O`)** & `c3` → then push `d4` (with `c3` backing it up).
- **As Black vs `1. e4` (Classical `e5`):** `e5` → `Nc6` (defends `e5`!) → `Bc5` (stops `Ng5` because your queen on `d8` guards `g5`) → `Nf6` → **Castle kingside**.
- **As Black vs `1. d4` (Queen's Gambit Declined):** `d5` → `e6` (don't give up the center on `c4`) → `Nf6` → `Be7` → **Castle kingside**.
- **Trap 1 — Scholar's Mate (`2. Qh5`):** Never `2... g6??` first (`Qxe5+` forks king + rook). Play **`Nc6`** (defend `e5`) → **`g6`** (kick queen) → **`Nf6`** (block `Qf3`).
- **Trap 2 — Fried Liver (`4. Ng5`):** Play **`d5`** (slam the door on `Bc4`). After `exd5`, **never** play `Nxd5??` — play **`Na5`** (kick `Bc4` while `d5` keeps `f7` blocked).
