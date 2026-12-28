"""Generates and appends the 22-drill 'openings' pack to ChessBulb's puzzles.json.

Replays exact standard opening move sequences from the starting chess position
using `ChessBoard` from `build_puzzles.py`, verifies every setup move and
solution move cleanly, and writes the 'openings' pack metadata and drills to
`puzzles.json` idempotently while keeping all existing CC0 puzzles intact.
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
    "short_label": "Openings & Traps (22)",
    "rating_range": "All levels",
    "count": 22,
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
  board = build_puzzles.ChessBoard.from_fen(_START_FEN)
  setup_move: build_puzzles.Move | None = None
  for san in drill.setup_san:
    setup_move, board = board.resolve_san(san)

  if setup_move is None:
    raise ValueError(f"Drill {drill.lichess_id} has empty setup_san")

  start_fen = board.to_fen()
  side_to_move = board.side
  orientation = "white" if side_to_move == "w" else "black"
  last_move = {"from": setup_move.from_square, "to": setup_move.to_square}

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

  return {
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


def build_openings_puzzles(start_global_id: int) -> list[dict[str, Any]]:
  """Builds and verifies all 22 drills in the 'openings' pack."""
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


def merge_openings_pack(bundle: dict[str, Any]) -> dict[str, Any]:
  """Merges the 22-drill 'openings' pack into an existing puzzles.json bundle.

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

  updated_bundle = {
      "packs": [*existing_packs, dict(OPENINGS_PACK_META)],
      "puzzles": [*existing_puzzles, *opening_puzzles],
  }
  fetch_cc0_puzzles.verify_puzzle_bundle(updated_bundle["puzzles"])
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
