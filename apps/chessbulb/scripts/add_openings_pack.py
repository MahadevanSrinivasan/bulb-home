"""Generates and appends the 44-drill 'openings' pack to ChessBulb's puzzles.json.

Replays exact standard opening move sequences from the starting chess position
(or loads curated direct FEN positions) using `ChessBoard` from `build_puzzles.py`,
verifies every setup move, solution move, and alternative solution move cleanly,
and writes the 'openings' pack metadata and drills to `puzzles.json` idempotently
while keeping all existing CC0 puzzles intact.
"""

from collections.abc import Sequence
import dataclasses
import json
from pathlib import Path
from typing import Any

from absl import app
from absl import flags
from absl import logging

import build_puzzles
import fetch_cc0_puzzles

_PUZZLES_PATH = flags.DEFINE_string(
    "puzzles_path",
    str(Path(__file__).resolve().parent.parent / "puzzles.json"),
    "Path to puzzles.json to update with the 'openings' pack.",
)

_START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

OPENINGS_PACK_META: dict[str, Any] = {
    "id": "openings",
    "name": "Openings & Traps · Starter Kit",
    "label": "Openings & Traps · Starter Kit",
    "short_label": "Openings & Traps (44)",
    "rating_range": "All levels",
    "count": 44,
}


@dataclasses.dataclass(frozen=True)
class OpeningDrill:
  """Specification for a curated opening or trap drill."""

  lichess_id: str
  name: str
  rating: int
  themes: tuple[str, ...]
  setup_san: tuple[str, ...]
  solution_san: tuple[str, ...]
  hint: str
  explanation: str = ""
  alt_solutions_uci: tuple[str, ...] = ()
  fen: str = ""
  last_move: tuple[str, str] | None = None


OPENING_DRILLS: tuple[OpeningDrill, ...] = (
    # 1. Scholar's Mate Defense (Black) & Punishment (White)
    OpeningDrill(
        lichess_id="open-01",
        name="Scholar's Mate Defense · Move 2",
        rating=600,
        themes=("opening", "scholarsMateDefense", "oneMove"),
        setup_san=("e4", "e5", "Qh5"),
        solution_san=("Nc6",),
        hint="Defend e5 while developing — never g6 first!",
    ),
    OpeningDrill(
        lichess_id="open-02",
        name="Scholar's Mate Defense · Move 3",
        rating=620,
        themes=("opening", "scholarsMateDefense", "oneMove"),
        setup_san=("e4", "e5", "Qh5", "Nc6", "Bc4"),
        solution_san=("g6",),
        hint="Now e5 is guarded — block f7 and kick the queen!",
    ),
    OpeningDrill(
        lichess_id="open-03",
        name="Scholar's Mate Defense · Move 4",
        rating=640,
        themes=("opening", "scholarsMateDefense", "oneMove"),
        setup_san=("e4", "e5", "Qh5", "Nc6", "Bc4", "g6", "Qf3"),
        solution_san=("Nf6",),
        hint="Block the f-file and develop your kingside knight!",
    ),
    OpeningDrill(
        lichess_id="open-04",
        name="Scholar's Mate Trap · Punish g6",
        rating=650,
        themes=("opening", "fork", "scholarsMateDefense", "oneMove"),
        setup_san=("e4", "e5", "Qh5", "g6"),
        solution_san=("Qxe5+",),
        hint="Punish premature g6 — fork Black's king and h8 rook!",
    ),
    # 2. Fried Liver Defense & Punishment
    OpeningDrill(
        lichess_id="open-05",
        name="Fried Liver Defense · Classical Bc5",
        rating=680,
        themes=("opening", "friedLiver", "italianGame", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6", "Bc4"),
        solution_san=("Bc5",),
        hint="Classical e5 shortcut — Qd8 guards g5 so 4. Ng5 fails!",
    ),
    OpeningDrill(
        lichess_id="open-06",
        name="Fried Liver Trap · Punish 4. Ng5",
        rating=680,
        themes=("opening", "friedLiver", "hangingPiece", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "Ng5"),
        solution_san=("Qxg5",),
        hint="Punish 4. Ng5 — your queen guards g5!",
    ),
    OpeningDrill(
        lichess_id="open-07",
        name="Fried Liver Defense · Counter 4. Ng5",
        rating=720,
        themes=("opening", "friedLiver", "twoKnightsDefense", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6", "Bc4", "Nf6", "Ng5"),
        solution_san=("d5",),
        hint="Slam the door on White's c4 bishop diagonal!",
    ),
    OpeningDrill(
        lichess_id="open-08",
        name="Fried Liver Defense · Polerio Na5",
        rating=760,
        themes=("opening", "friedLiver", "twoKnightsDefense", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6", "Bc4", "Nf6", "Ng5", "d5", "exd5"),
        solution_san=("Na5",),
        hint="Never Nxd5?? — kick Bc4 while d5 keeps f7 blocked!",
    ),
    OpeningDrill(
        lichess_id="open-09",
        name="Fried Liver Attack · Launch Nxf7",
        rating=780,
        themes=("opening", "friedLiver", "sacrifice", "fork", "oneMove"),
        setup_san=(
            "e4",
            "e5",
            "Nf3",
            "Nc6",
            "Bc4",
            "Nf6",
            "Ng5",
            "d5",
            "exd5",
            "Nxd5",
        ),
        solution_san=("Nxf7",),
        hint="Launch the Fried Liver sacrifice on f7!",
    ),
    OpeningDrill(
        lichess_id="open-10",
        name="Fried Liver Defense · Recapture Bxd5",
        rating=740,
        themes=("opening", "friedLiver", "twoKnightsDefense", "oneMove"),
        setup_san=(
            "e4",
            "e5",
            "Nf3",
            "Nc6",
            "Bc4",
            "Nf6",
            "Ng5",
            "d5",
            "Bxd5",
        ),
        solution_san=("Nxd5",),
        hint="Recapture on d5 and eliminate White's c4 bishop!",
    ),
    # 3. Italian Game (White)
    OpeningDrill(
        lichess_id="open-11",
        name="Italian Game · Move 3 (Bc4)",
        rating=620,
        themes=("opening", "italianGame", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6"),
        solution_san=("Bc4",),
        hint="Develop your light-squared bishop aiming at f7!",
    ),
    OpeningDrill(
        lichess_id="open-12",
        name="Italian Game · Move 4 (c3)",
        rating=680,
        themes=("opening", "italianGame", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5"),
        solution_san=("c3",),
        hint="Support d4 with a 3rd defender before pushing it!",
    ),
    OpeningDrill(
        lichess_id="open-13",
        name="Italian Game · Move 5 (d4)",
        rating=700,
        themes=("opening", "italianGame", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "c3", "Nf6"),
        solution_san=("d4",),
        hint="Strike the center now that c3 backs up d4!",
    ),
    OpeningDrill(
        lichess_id="open-14",
        name="Italian Game · Move 4 (O-O)",
        rating=660,
        themes=("opening", "italianGame", "castling", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6", "Bc4", "Nf6"),
        solution_san=("O-O",),
        hint="Tuck your king away safely!",
    ),
    # 4. Classical 1... e5 (Black vs 1. e4)
    OpeningDrill(
        lichess_id="open-15",
        name="Classical 1...e5 · Move 2 (Nc6)",
        rating=600,
        themes=("opening", "classicalE5", "oneMove"),
        setup_san=("e4", "e5", "Nf3"),
        solution_san=("Nc6",),
        hint="Defend e5 while developing a knight!",
    ),
    OpeningDrill(
        lichess_id="open-16",
        name="Classical 1...e5 · Move 3 (Nc6)",
        rating=640,
        themes=("opening", "classicalE5", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nf6", "Nc3"),
        solution_san=("Nc6",),
        hint="Defend e5 so Nxe5 isn't free!",
    ),
    # 5. Queen's Gambit Declined (Black vs 1. d4)
    OpeningDrill(
        lichess_id="open-17",
        name="Queen's Gambit Declined · Move 2 (e6)",
        rating=650,
        themes=("opening", "queensGambitDeclined", "oneMove"),
        setup_san=("d4", "d5", "c4"),
        solution_san=("e6",),
        hint="Keep your central d5 pawn and open your f8 bishop!",
    ),
    OpeningDrill(
        lichess_id="open-18",
        name="Queen's Gambit Declined · Move 3 (Nf6)",
        rating=670,
        themes=("opening", "queensGambitDeclined", "oneMove"),
        setup_san=("d4", "d5", "c4", "e6", "Nc3"),
        solution_san=("Nf6",),
        hint="Defend d5 and develop toward castling!",
    ),
    OpeningDrill(
        lichess_id="open-19",
        name="Queen's Gambit Declined · Move 4 (Be7)",
        rating=700,
        themes=("opening", "queensGambitDeclined", "oneMove"),
        setup_san=("d4", "d5", "c4", "e6", "Nc3", "Nf6", "Bg5"),
        solution_san=("Be7",),
        hint="Break the pin on f6 and clear the path to castle!",
    ),
    # 6. Classic 600–1000 Opening Traps
    OpeningDrill(
        lichess_id="open-20",
        name="Fool's Mate Punish · Move 2",
        rating=600,
        themes=("opening", "openingTrap", "mate", "mateIn1", "oneMove"),
        setup_san=("f3", "e5", "g4"),
        solution_san=("Qh4#",),
        hint="Punish White's weakened kingside diagonal immediately!",
    ),
    OpeningDrill(
        lichess_id="open-21",
        name="Englund Gambit Defense · Move 5",
        rating=780,
        themes=("opening", "openingTrap", "englundGambit", "oneMove"),
        setup_san=("d4", "e5", "dxe5", "Nc6", "Nf3", "Qe7", "Bf4", "Qb4+"),
        solution_san=("Bd2",),
        hint="Block the check and save your f4 bishop!",
    ),
    OpeningDrill(
        lichess_id="open-22",
        name="Legal's Mate · Moves 6–7",
        rating=880,
        themes=(
            "opening",
            "openingTrap",
            "legalsMate",
            "sacrifice",
            "mate",
            "mateIn2",
            "short",
        ),
        setup_san=(
            "e4",
            "e5",
            "Nf3",
            "d6",
            "Bc4",
            "Bg4",
            "Nc3",
            "g6",
            "Nxe5",
            "Bxd1",
        ),
        solution_san=("Bxf7+", "Ke7", "Nd5#"),
        hint="Classic queen-sacrifice checkmate — start with Bxf7+!",
    ),
    # 7. Safe-to-Castle Everyday Openings · White (11 drills)
    OpeningDrill(
        lichess_id="open-23",
        name="Philidor Defense · Move 3",
        rating=620,
        themes=("opening", "philidorDefense", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "d6"),
        solution_san=("d4",),
        hint="Black played passively — seize space or aim at f7!",
        explanation=(
            "With 2...d6 Black blocks the f8-bishop and concedes space. "
            "Playing 3. d4 immediately claims a strong two-pawn center and "
            "opens your c1-bishop toward smooth development and O-O "
            "(3. Bc4 is also solid)."
        ),
        alt_solutions_uci=("f1c4",),
    ),
    OpeningDrill(
        lichess_id="open-24",
        name="Philidor Defense · Move 4",
        rating=640,
        themes=("opening", "philidorDefense", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "d6", "d4", "exd4"),
        solution_san=("Nxd4",),
        hint="Recapture in the center while developing a piece!",
        explanation=(
            "4. Nxd4 centralizes your knight without exposing your queen, "
            "clearing the way for Nc3, Bc4/Be2, and safe kingside castling "
            "(4. Qxd4 is also playable, though Nc6 hits the queen)."
        ),
        alt_solutions_uci=("d1d4",),
    ),
    OpeningDrill(
        lichess_id="open-25",
        name="Petrov Defense · Move 3",
        rating=630,
        themes=("opening", "petrovDefense", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nf6"),
        solution_san=("Nc3",),
        hint="Answer the attack on e4 by developing (or capturing on e5)!",
        explanation=(
            "Black counter-attacks e4 with 2...Nf6. Developing 3. Nc3 "
            "cleanly guards e4 and keeps you on track for Bc4/Bb5 and O-O "
            "(3. Nxe5 and 3. d3 are also principled responses)."
        ),
        alt_solutions_uci=("f3e5", "d2d3"),
    ),
    OpeningDrill(
        lichess_id="open-26",
        name="Petrov Defense · Move 4",
        rating=650,
        themes=("opening", "petrovDefense", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nf6", "Nc3", "Nc6"),
        solution_san=("Bc4",),
        hint="Clear your kingside back rank so you can castle next move!",
        explanation=(
            "Developing 4. Bc4 (or 4. Bb5 / 4. d4) clears the kingside "
            "squares between king and rook so you are ready to castle "
            "safely on move 5."
        ),
        alt_solutions_uci=("f1b5", "d2d4"),
    ),
    OpeningDrill(
        lichess_id="open-27",
        name="Sicilian Defense · Move 2",
        rating=620,
        themes=("opening", "sicilianDefense", "oneMove"),
        setup_san=("e4", "c5"),
        solution_san=("Nf3",),
        hint="Develop a knight to prepare d4 and kingside castling!",
        explanation=(
            "2. Nf3 fights for d4 and e5 while getting your kingside knight "
            "out early, paving the way for d4, Be2/Bc4, and O-O "
            "(2. Nc3 is also a sound Closed Sicilian setup)."
        ),
        alt_solutions_uci=("b1c3",),
    ),
    OpeningDrill(
        lichess_id="open-28",
        name="Sicilian Defense · Move 3",
        rating=650,
        themes=("opening", "sicilianDefense", "oneMove"),
        setup_san=("e4", "c5", "Nf3", "d6"),
        solution_san=("d4",),
        hint="Challenge Black's c5 pawn in the center or develop actively!",
        explanation=(
            "3. d4 opens the center while you lead in kingside development, "
            "freeing both bishops toward rapid Nc3, Bc4/Be2, and O-O "
            "(3. Bc4 and 3. Nc3 are also solid)."
        ),
        alt_solutions_uci=("f1c4", "b1c3"),
    ),
    OpeningDrill(
        lichess_id="open-29",
        name="Sicilian Defense · Move 4",
        rating=660,
        themes=("opening", "sicilianDefense", "oneMove"),
        setup_san=("e4", "c5", "Nf3", "d6", "d4", "cxd4"),
        solution_san=("Nxd4",),
        hint="Recapture on d4 without exposing your queen to Nc6!",
        explanation=(
            "4. Nxd4 puts a knight on a strong central outpost while keeping "
            "your queen safely at home, letting you follow with Nc3, Be2/Bc4, "
            "and O-O without losing tempos."
        ),
    ),
    OpeningDrill(
        lichess_id="open-30",
        name="French Defense · Move 2",
        rating=610,
        themes=("opening", "frenchDefense", "oneMove"),
        setup_san=("e4", "e6"),
        solution_san=("d4",),
        hint="Build a full two-pawn center while Black hasn't stopped it!",
        explanation=(
            "Because 1...e6 does not contest d4, 2. d4 grabs the ideal "
            "e4+d4 pawn center and opens lines for both bishops so you can "
            "develop smoothly and castle."
        ),
    ),
    OpeningDrill(
        lichess_id="open-31",
        name="French Defense · Move 3",
        rating=640,
        themes=("opening", "frenchDefense", "oneMove"),
        setup_san=("e4", "e6", "d4", "d5"),
        solution_san=("exd5",),
        hint="Resolve the e4-d5 tension cleanly, defend, or gain space!",
        explanation=(
            "3. exd5 creates a clean, open structure with zero tactical traps "
            "and easy squares for Nf3, Bd3, and O-O (3. Nc3 and 3. e5 are "
            "also main-line choices)."
        ),
        alt_solutions_uci=("b1c3", "e4e5"),
    ),
    OpeningDrill(
        lichess_id="open-32",
        name="Caro-Kann Defense · Move 3",
        rating=640,
        themes=("opening", "caroKannDefense", "oneMove"),
        setup_san=("e4", "c6", "d4", "d5"),
        solution_san=("exd5",),
        hint="Handle the attack on e4 — simplify, defend, or push past!",
        explanation=(
            "3. exd5 simplifies the center cleanly so you can develop Nf3, "
            "Bd3, c3, and castle kingside without early complications "
            "(3. Nc3 and 3. e5 are also top main lines)."
        ),
        alt_solutions_uci=("b1c3", "e4e5"),
    ),
    OpeningDrill(
        lichess_id="open-33",
        name="Scandinavian Defense · Move 3",
        rating=630,
        themes=("opening", "scandinavianDefense", "oneMove"),
        setup_san=("e4", "d5", "exd5", "Qxd5"),
        solution_san=("Nc3",),
        hint="Develop a minor piece while chasing Black's queen!",
        explanation=(
            "3. Nc3 develops toward the center with a free tempo against "
            "Black's exposed queen, putting you ahead in development on the "
            "way to d4, Nf3, Bc4/Be2, and O-O."
        ),
    ),
    # 8. Safe-to-Castle Everyday Openings · Black (7 drills)
    OpeningDrill(
        lichess_id="open-34",
        name="Ruy Lopez · Move 3",
        rating=650,
        themes=("opening", "ruyLopez", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6", "Bb5"),
        solution_san=("a6",),
        hint="Question the b5 bishop right away (or develop your kingside)!",
        explanation=(
            "3...a6 immediately challenges the b5 bishop so it cannot stay "
            "pinned to Nc6, preparing Nf6, Be7, and safe O-O "
            "(3...Nf6 and 3...Bc5 are also classical replies)."
        ),
        alt_solutions_uci=("g8f6", "f8c5"),
    ),
    OpeningDrill(
        lichess_id="open-35",
        name="Ruy Lopez · Move 4",
        rating=670,
        themes=("opening", "ruyLopez", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6", "Bb5", "a6", "Ba4"),
        solution_san=("Nf6",),
        hint="Develop toward kingside castling and pressure White's e4 pawn!",
        explanation=(
            "4...Nf6 develops a piece toward the center, attacks e4, and "
            "clears the kingside so Be7 and O-O follow smoothly "
            "(4...Bc5 and 4...Be7 are also solid)."
        ),
        alt_solutions_uci=("f8c5", "f8e7"),
    ),
    OpeningDrill(
        lichess_id="open-36",
        name="Ruy Lopez · Move 5",
        rating=690,
        themes=("opening", "ruyLopez", "castling", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6", "Bb5", "a6", "Ba4", "Nf6", "O-O"),
        solution_san=("Be7",),
        hint="Finish clearing your kingside back rank so you can castle next!",
        explanation=(
            "After 5. O-O White prepares Re1 against e5, so 5...Be7 unpins "
            "the e-file and clears your back rank for immediate O-O next move "
            "(5...Bc5 and 5...Nxe4 are also main lines)."
        ),
        alt_solutions_uci=("f8c5", "f6e4"),
    ),
    OpeningDrill(
        lichess_id="open-37",
        name="Scotch Game · Move 3",
        rating=640,
        themes=("opening", "scotchGame", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6", "d4"),
        solution_san=("exd4",),
        hint="Accept the central pawn trade before White cramps your position!",
        explanation=(
            "In the Scotch Game (3. d4), 3...exd4 is the essential reply — "
            "leaving tension on d4 lets White push d5 or dxe5 and gain too "
            "much space before you castle."
        ),
    ),
    OpeningDrill(
        lichess_id="open-38",
        name="Scotch Game · Move 4",
        rating=680,
        themes=("opening", "scotchGame", "oneMove"),
        setup_san=("e4", "e5", "Nf3", "Nc6", "d4", "exd4", "Nxd4"),
        solution_san=("Bc5",),
        hint="Develop a kingside piece actively — target d4 or e4!",
        explanation=(
            "4...Bc5 develops your bishop with tempo against the d4 knight "
            "and clears your kingside for Nf6 and O-O (4...Nf6 attacking e4 "
            "is equally sound)."
        ),
        alt_solutions_uci=("g8f6",),
    ),
    OpeningDrill(
        lichess_id="open-39",
        name="London System Defense · Move 2",
        rating=630,
        themes=("opening", "londonSystem", "oneMove"),
        setup_san=("d4", "d5", "Bf4"),
        solution_san=("Nf6",),
        hint="Develop smoothly toward kingside castling against Bf4!",
        explanation=(
            "Against the London System (2. Bf4), 2...Nf6 controls e4, "
            "reinforces d5, and begins clearing your kingside toward e6, "
            "Be7/Bd6, and O-O (2...e6 and 2...c5 are also great)."
        ),
        alt_solutions_uci=("e7e6", "c7c5"),
    ),
    OpeningDrill(
        lichess_id="open-40",
        name="London System Defense · Move 4",
        rating=680,
        themes=("opening", "londonSystem", "oneMove"),
        setup_san=("d4", "d5", "Bf4", "Nf6", "e3", "e6", "Nf3"),
        solution_san=("c5",),
        hint="Challenge White's d4 pawn — or develop your dark-squared bishop!",
        explanation=(
            "4...c5 strikes White's d4 center before committing your f8-bishop, "
            "opening the c-file and letting Nc6, Bd6/Be7, and O-O flow cleanly "
            "(4...Bd6 and 4...Be7 are also solid)."
        ),
        alt_solutions_uci=("f8d6", "f8e7"),
    ),
    # 9. Pin Breakers & h7/h2 Battery Defense (4 drills)
    OpeningDrill(
        lichess_id="open-41",
        name="Pin Breaker · Uncastled (h6)",
        rating=680,
        themes=("opening", "pinBreaker", "pin", "oneMove"),
        setup_san=(
            "e4",
            "e5",
            "Nf3",
            "Nc6",
            "Nc3",
            "Nf6",
            "Bc4",
            "Bc5",
            "d3",
            "d6",
            "Bg5",
        ),
        solution_san=("h6",),
        hint=(
            "White's bishop on g5 pins your f6 knight to your Queen. Since "
            "your King hasn't castled yet, ask the bishop a question!"
        ),
        explanation=(
            "6... h6! forces White's bishop to decide (trade on f6 or retreat "
            "to h4, where you can safely play g5 since your King is still on "
            "e8)."
        ),
        alt_solutions_uci=("c8e6",),
    ),
    OpeningDrill(
        lichess_id="open-42",
        name="Pin Breaker · Castled King (Be6)",
        rating=700,
        themes=("opening", "pinBreaker", "pin", "oneMove"),
        setup_san=(
            "e4",
            "e5",
            "Nf3",
            "Nc6",
            "Bc4",
            "Bc5",
            "d3",
            "Nf6",
            "Nc3",
            "d6",
            "O-O",
            "O-O",
            "Bg5",
        ),
        solution_san=("Be6",),
        hint=(
            "Your King is already castled on g8 (so don't push g5!). Develop "
            "a piece that guards the d5 square before White's c3 knight jumps "
            "in."
        ),
        explanation=(
            "7... Be6! guards d5 so Nd5 is met by Bxd5 — and if White trades "
            "8. Bxe6 fxe6!, your f8 rook wakes up on the open f-file to defend "
            "f6 while your e6 pawn guards d5 forever."
        ),
        alt_solutions_uci=("h7h6",),
    ),
    OpeningDrill(
        lichess_id="open-43",
        name="h7 Battery Defense · Black (g6)",
        rating=660,
        themes=("opening", "batteryDefense", "mateDefense", "oneMove"),
        setup_san=(),
        solution_san=("g6",),
        hint=(
            "White's Queen (h5) and Bishop (d3) are aiming straight at your "
            "castled h7 corner for mate in 1! Block the diagonal or push the "
            "h-pawn right now."
        ),
        explanation=(
            "9... g6! blocks the d3–h7 diagonal AND kicks White's Queen "
            "(9... h6 and 9... f5 also stop Qxh7# cleanly). Next time, keep a "
            "knight on f6 as your h7 bodyguard!"
        ),
        alt_solutions_uci=("h7h6", "f7f5"),
        fen="r1bq1rk1/ppp2ppp/2np4/2b1p2Q/8/2NB1N2/PPP2PPP/R1B2RK1 b - - 1 9",
        last_move=("d1", "h5"),
    ),
    OpeningDrill(
        lichess_id="open-44",
        name="h2 Battery Defense · White (g3)",
        rating=660,
        themes=("opening", "batteryDefense", "mateDefense", "oneMove"),
        setup_san=(),
        solution_san=("g3",),
        hint=(
            "Black's Queen (h4) and Bishop (d6) are threatening Qxh2# "
            "checkmate in 1! Block the diagonal or push the h-pawn "
            "immediately."
        ),
        explanation=(
            "9. g3! blocks Black's d6 bishop AND kicks the h4 Queen (9. h3 and "
            "9. f4 also stop Qxh2# safely). Remember: a knight on f3 is your "
            "best h2 bodyguard!"
        ),
        alt_solutions_uci=("h2h3", "f2f4"),
        fen="r1b2rk1/ppp2ppp/2nb4/3p4/7q/2NP4/PPP2PPP/R1BQ1RK1 w - - 1 9",
        last_move=("d8", "h4"),
    ),
)


def build_opening_drill(
    drill: OpeningDrill, global_id: int, pack_index: int
) -> dict[str, Any]:
  """Replays an opening line from the start position and builds a puzzle dict.

  Args:
    drill: Curated opening drill specification.
    global_id: Unique global integer puzzle ID in `puzzles.json`.
    pack_index: 1-based position within the `'openings'` pack.

  Returns:
    Enriched ChessBulb puzzle dictionary ready for `puzzles.json`.

  Raises:
    ValueError: If any setup or solution move is illegal, ambiguous, or does not
      round-trip cleanly to its canonical SAN.
  """
  if drill.fen:
    if drill.last_move is None:
      raise ValueError(f"Drill {drill.lichess_id} with direct fen needs last_move")
    board = build_puzzles.ChessBoard.from_fen(drill.fen)
    last_move = {"from": drill.last_move[0], "to": drill.last_move[1]}
  else:
    board = build_puzzles.ChessBoard.from_fen(_START_FEN)
    setup_move: build_puzzles.Move | None = None
    for san in drill.setup_san:
      setup_move, board = board.resolve_san(san)

    if setup_move is None:
      raise ValueError(f"Drill {drill.lichess_id} has empty setup_san")
    last_move = {"from": setup_move.from_square, "to": setup_move.to_square}

  start_board = board
  start_fen = start_board.to_fen()
  side_to_move = start_board.side
  orientation = "white" if side_to_move == "w" else "black"

  solution_san: list[str] = []
  solution_steps: list[dict[str, str]] = []
  for san in drill.solution_san:
    moving_side = board.side
    mv, next_board = board.resolve_san(san)
    canonical_san = board.move_to_san(mv, next_board)
    if canonical_san != san:
      raise ValueError(
          f"Canonical SAN mismatch in {drill.lichess_id}: expected {san!r}, "
          f"got {canonical_san!r}"
      )
    promo_suffix = mv.promotion.lower() if mv.promotion else ""
    solution_san.append(canonical_san)
    solution_steps.append({
        "san": canonical_san,
        "from": mv.from_square,
        "to": mv.to_square,
        "side": moving_side,
        "uci": f"{mv.from_square}{mv.to_square}{promo_suffix}",
    })
    board = next_board

  alt_solutions: list[dict[str, str]] = []
  seen_alt_uci: set[str] = {solution_steps[0]["uci"]}
  for alt_uci_raw in drill.alt_solutions_uci:
    alt_mv, alt_next_board = start_board.resolve_uci(alt_uci_raw)
    alt_promo = alt_mv.promotion.lower() if alt_mv.promotion else ""
    alt_uci = f"{alt_mv.from_square}{alt_mv.to_square}{alt_promo}"
    if alt_uci in seen_alt_uci:
      raise ValueError(
          f"Duplicate alt_solution {alt_uci!r} in {drill.lichess_id}"
      )
    seen_alt_uci.add(alt_uci)
    alt_san = start_board.move_to_san(alt_mv, alt_next_board)
    alt_solutions.append({
        "san": alt_san,
        "from": alt_mv.from_square,
        "to": alt_mv.to_square,
        "side": side_to_move,
        "uci": alt_uci,
    })

  puzzle: dict[str, Any] = {
      "id": global_id,
      "pack": "openings",
      "pack_index": pack_index,
      "lichess_id": drill.lichess_id,
      "rating": drill.rating,
      "themes": list(drill.themes),
      "name": drill.name,
      "fen": start_fen,
      "last_move": last_move,
      "orientation": orientation,
      "side_to_move": side_to_move,
      "solution_san": solution_san,
      "solution_steps": solution_steps,
      "hint": drill.hint,
  }
  if drill.explanation:
    puzzle["explanation"] = drill.explanation
  if alt_solutions:
    puzzle["alt_solutions"] = alt_solutions
  return puzzle


def build_openings_puzzles(start_global_id: int) -> list[dict[str, Any]]:
  """Builds and verifies all drills in the 'openings' pack."""
  built: list[dict[str, Any]] = []
  for idx, drill in enumerate(OPENING_DRILLS, start=1):
    built.append(
        build_opening_drill(
            drill=drill,
            global_id=start_global_id + idx - 1,
            pack_index=idx,
        )
    )
  return built


def verify_all_bundle_moves(puzzles: Sequence[dict[str, Any]]) -> None:
  """Verifies primary UCI/SAN steps and alt_solutions across all puzzles."""
  fetch_cc0_puzzles.verify_puzzle_bundle(puzzles)
  for puzzle in puzzles:
    board = build_puzzles.ChessBoard.from_fen(puzzle["fen"])
    expected_orientation = "white" if puzzle["side_to_move"] == "w" else "black"
    if puzzle["orientation"] != expected_orientation:
      raise ValueError(
          f"Orientation mismatch in puzzle {puzzle['id']}: "
          f"{puzzle['orientation']!r} != {expected_orientation!r}"
      )
    start_board = board
    for step in puzzle["solution_steps"]:
      if step["side"] != board.side:
        raise ValueError(f"Step side mismatch in puzzle {puzzle['id']}")
      mv, next_board = board.resolve_uci(step["uci"])
      if mv.from_square != step["from"] or mv.to_square != step["to"]:
        raise ValueError(f"UCI square mismatch in puzzle {puzzle['id']}")
      if board.move_to_san(mv, next_board) != step["san"]:
        raise ValueError(f"UCI->SAN mismatch in puzzle {puzzle['id']}")
      board = next_board

    for alt in puzzle.get("alt_solutions", []):
      if alt["side"] != start_board.side:
        raise ValueError(f"Alt side mismatch in puzzle {puzzle['id']}")
      alt_mv, alt_next = start_board.resolve_uci(alt["uci"])
      if alt_mv.from_square != alt["from"] or alt_mv.to_square != alt["to"]:
        raise ValueError(f"Alt square mismatch in puzzle {puzzle['id']}")
      if start_board.move_to_san(alt_mv, alt_next) != alt["san"]:
        raise ValueError(f"Alt SAN mismatch in puzzle {puzzle['id']}")


def merge_openings_pack(bundle: dict[str, Any]) -> dict[str, Any]:
  """Merges the 44-drill 'openings' pack into an existing puzzles.json bundle.

  Preserves all non-'openings' packs and puzzles untouched and replaces any
  prior 'openings' entries idempotently.

  Args:
    bundle: Parsed `puzzles.json` dictionary containing `'packs'` and `'puzzles'`.

  Returns:
    Updated bundle dictionary with `'openings'` appended and verified.
  """
  existing_packs = [
      p for p in bundle.get("packs", []) if p.get("id") != "openings"
  ]
  existing_puzzles = [
      p for p in bundle.get("puzzles", []) if p.get("pack") != "openings"
  ]
  start_id = max((int(p["id"]) for p in existing_puzzles), default=0) + 1
  opening_puzzles = build_openings_puzzles(start_id)

  pack_meta = dict(OPENINGS_PACK_META)
  pack_meta["count"] = len(opening_puzzles)
  pack_meta["short_label"] = f"Openings & Traps ({len(opening_puzzles)})"

  updated_bundle = {
      "packs": [*existing_packs, pack_meta],
      "puzzles": [*existing_puzzles, *opening_puzzles],
  }
  verify_all_bundle_moves(updated_bundle["puzzles"])
  return updated_bundle


def main(argv: Sequence[str]) -> None:
  del argv
  puzzles_path = Path(_PUZZLES_PATH.value)
  with puzzles_path.open("r", encoding="utf-8") as infile:
    bundle = json.load(infile)

  updated = merge_openings_pack(bundle)
  with puzzles_path.open("w", encoding="utf-8") as outfile:
    json.dump(updated, outfile, indent=2)
    outfile.write("\n")

  logging.info(
      "Updated %s: %d packs, %d total puzzles (%d openings drills)",
      puzzles_path,
      len(updated["packs"]),
      len(updated["puzzles"]),
      len(OPENING_DRILLS),
  )


if __name__ == "__main__":
  app.run(main)
