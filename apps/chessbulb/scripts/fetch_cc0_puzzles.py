"""Streams CC0 Lichess puzzles into 3 curated 128-puzzle packs for ChessBulb.

Streams `lichess_db_puzzle.csv.zst` directly via `curl` and `zstd -dc` without
saving the full archive to disk, filters high-popularity puzzles into 3 skill
packs (384 total), applies the opponent's setup move `Moves[0]` to produce the
puzzle starting FEN and `last_move` highlight, converts UCI solutions to SAN,
and verifies all 384/384 puzzles round-trip cleanly.
"""

from collections.abc import Iterator, Sequence
import csv
import dataclasses
import json
from pathlib import Path
import subprocess
from typing import Any

from absl import app
from absl import flags
from absl import logging

import build_puzzles

_LICHESS_URL = flags.DEFINE_string(
    "lichess_url",
    "https://database.lichess.org/lichess_db_puzzle.csv.zst",
    "URL of the CC0 Lichess puzzle database (.csv.zst).",
)
_OUTPUT_PATH = flags.DEFINE_string(
    "puzzles_out",
    str(Path(__file__).resolve().parent.parent / "puzzles.json"),
    "Output path for generated puzzles.json.",
)
_PACK_SIZE = flags.DEFINE_integer(
    "pack_size",
    128,
    "Number of puzzles to collect per pack.",
)
_MAX_ROWS = flags.DEFINE_integer(
    "max_rows",
    500000,
    "Maximum CSV rows to inspect before stopping.",
)

_MIN_POPULARITY = 90
_MIN_PLAYS = 200

_THEME_LABELS: dict[str, str] = {
    "mateIn1": "Mate in 1",
    "mateIn2": "Mate in 2",
    "hangingPiece": "Hanging Piece",
    "fork": "Fork",
    "pin": "Pin",
    "backRankMate": "Back-Rank Mate",
    "discoveredAttack": "Discovered Attack",
    "skewer": "Skewer",
    "deflection": "Deflection",
    "attraction": "Attraction",
    "intermezzo": "Intermezzo",
    "trappedPiece": "Trapped Piece",
}

_PIECE_NAMES: dict[str, str] = {
    "K": "King",
    "Q": "Queen",
    "R": "Rook",
    "B": "Bishop",
    "N": "Knight",
    "P": "Pawn",
}


@dataclasses.dataclass(frozen=True)
class PackSpec:
  """Definition for a curated ChessBulb tactical pack."""

  pack_id: str
  label: str
  short_label: str
  rating_min: int
  rating_max: int
  themes: frozenset[str]


PACK_SPECS: tuple[PackSpec, ...] = (
    PackSpec(
        pack_id="foundations",
        label="Foundations · 600–900",
        short_label="Foundations 600–900",
        rating_min=600,
        rating_max=900,
        themes=frozenset(
            {"mateIn1", "hangingPiece", "fork", "pin", "backRankMate"}
        ),
    ),
    PackSpec(
        pack_id="tactics",
        label="Tactics · 900–1200",
        short_label="Tactics 900–1200",
        rating_min=900,
        rating_max=1200,
        themes=frozenset({
            "mateIn2",
            "fork",
            "pin",
            "discoveredAttack",
            "skewer",
            "backRankMate",
        }),
    ),
    PackSpec(
        pack_id="combos",
        label="Combos · 1200–1500",
        short_label="Combos 1200–1500",
        rating_min=1200,
        rating_max=1500,
        themes=frozenset({
            "deflection",
            "attraction",
            "intermezzo",
            "discoveredAttack",
            "skewer",
            "trappedPiece",
            "mateIn2",
        }),
    ),
)


def _format_theme(theme: str) -> str:
  if theme in _THEME_LABELS:
    return _THEME_LABELS[theme]
  spaced = "".join(
      f" {ch}" if ch.isupper() else ch for ch in theme
  ).strip()
  return spaced.title()


def _build_hint(matched_themes: list[str], first_san: str) -> str:
  clean = first_san.strip()
  if clean.startswith(("O-O", "0-0")):
    piece_label = "King (castle)"
  elif clean and clean[0] in _PIECE_NAMES:
    piece_label = _PIECE_NAMES[clean[0]]
  else:
    piece_label = "Pawn"
  theme_str = ", ".join(_format_theme(t) for t in matched_themes[:2]) or "Tactic"
  return f"{theme_str} (first piece: {piece_label})"


def parse_lichess_puzzle_row(
    row: dict[str, str], spec: PackSpec
) -> dict[str, Any]:
  """Converts a Lichess CSV row into an enriched ChessBulb puzzle dict.

  Applies `Moves[0]` (opponent's setup move) to the raw FEN to produce the
  puzzle starting position and `last_move`, then converts `Moves[1:]` to SAN.
  """
  lichess_id = row["PuzzleId"].strip()
  raw_fen = row["FEN"].strip()
  moves_uci = row["Moves"].strip().split()
  if len(moves_uci) < 2:
    raise ValueError(f"Puzzle {lichess_id} has fewer than 2 moves")

  rating = int(row["Rating"])
  themes = [t for t in row["Themes"].strip().split() if t]
  matched_themes = [t for t in themes if t in spec.themes]

  board = build_puzzles.ChessBoard.from_fen(raw_fen)
  setup_move, board = board.resolve_uci(moves_uci[0])
  start_fen = board.to_fen()
  side_to_move = board.side
  orientation = "white" if side_to_move == "w" else "black"
  last_move = {"from": setup_move.from_square, "to": setup_move.to_square}

  solution_san: list[str] = []
  solution_steps: list[dict[str, str]] = []
  for uci in moves_uci[1:]:
    moving_side = board.side
    mv, next_board = board.resolve_uci(uci)
    san = board.move_to_san(mv, next_board)
    solution_san.append(san)
    solution_steps.append({
        "san": san,
        "from": mv.from_square,
        "to": mv.to_square,
        "side": moving_side,
        "uci": uci,
    })
    board = next_board

  return {
      "pack": spec.pack_id,
      "lichess_id": lichess_id,
      "rating": rating,
      "themes": themes,
      "primary_theme": _format_theme(
          matched_themes[0] if matched_themes else (themes[0] if themes else "tactic")
      ),
      "fen": start_fen,
      "last_move": last_move,
      "orientation": orientation,
      "side_to_move": side_to_move,
      "solution_san": solution_san,
      "solution_steps": solution_steps,
      "hint": _build_hint(matched_themes or themes, solution_san[0]),
  }


def stream_lichess_csv_rows(url: str) -> Iterator[dict[str, str]]:
  """Streams Lichess puzzle CSV rows via curl | zstd -dc."""
  curl_proc = subprocess.Popen(
      ["curl", "-fsSL", url],
      stdout=subprocess.PIPE,
      stderr=subprocess.PIPE,
  )
  zstd_proc = subprocess.Popen(
      ["zstd", "-dc"],
      stdin=curl_proc.stdout,
      stdout=subprocess.PIPE,
      stderr=subprocess.PIPE,
      text=True,
      encoding="utf-8",
  )
  if curl_proc.stdout is not None:
    curl_proc.stdout.close()

  try:
    assert zstd_proc.stdout is not None
    reader = csv.DictReader(zstd_proc.stdout)
    for row in reader:
      yield row
  finally:
    for proc in (zstd_proc, curl_proc):
      if proc.poll() is None:
        proc.terminate()
    for proc in (zstd_proc, curl_proc):
      try:
        proc.wait(timeout=5)
      except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def verify_puzzle_bundle(puzzles: Sequence[dict[str, Any]]) -> None:
  """Verifies every puzzle FEN, last_move, and SAN step round-trips cleanly."""
  for puzzle in puzzles:
    last_move = puzzle["last_move"]
    if (
        not isinstance(last_move, dict)
        or len(last_move.get("from", "")) != 2
        or len(last_move.get("to", "")) != 2
    ):
      raise ValueError(f"Invalid last_move in puzzle {puzzle['id']}")
    board = build_puzzles.ChessBoard.from_fen(puzzle["fen"])
    if board.side != puzzle["side_to_move"]:
      raise ValueError(f"Side mismatch in puzzle {puzzle['id']}")
    for san, step in zip(puzzle["solution_san"], puzzle["solution_steps"]):
      if step["san"] != san:
        raise ValueError(f"SAN mismatch in puzzle {puzzle['id']}")
      mv, board = board.resolve_san(san)
      if mv.from_square != step["from"] or mv.to_square != step["to"]:
        raise ValueError(f"Step square mismatch in puzzle {puzzle['id']}")


def collect_packs(
    url: str, pack_size: int, max_rows: int
) -> dict[str, Any]:
  """Streams Lichess rows until all 3 packs reach `pack_size` puzzles."""
  buckets: dict[str, list[dict[str, Any]]] = {
      spec.pack_id: [] for spec in PACK_SPECS
  }
  seen_ids: set[str] = set()
  inspected = 0

  for row in stream_lichess_csv_rows(url):
    inspected += 1
    if inspected > max_rows:
      break

    lichess_id = row.get("PuzzleId", "").strip()
    if not lichess_id or lichess_id in seen_ids:
      continue

    try:
      popularity = int(row["Popularity"])
      nb_plays = int(row["NbPlays"])
      rating = int(row["Rating"])
    except (KeyError, TypeError, ValueError):
      continue

    if popularity < _MIN_POPULARITY or nb_plays < _MIN_PLAYS:
      continue

    themes = set(row.get("Themes", "").split())
    matching_specs = [
        spec
        for spec in PACK_SPECS
        if len(buckets[spec.pack_id]) < pack_size
        and spec.rating_min <= rating <= spec.rating_max
        and (themes & spec.themes)
    ]
    if not matching_specs:
      continue

    # Prefer the matching pack with fewer collected puzzles so all 3 fill evenly.
    target_spec = min(
        matching_specs, key=lambda sp: len(buckets[sp.pack_id])
    )
    try:
      parsed = parse_lichess_puzzle_row(row, target_spec)
    except (KeyError, ValueError) as exc:
      logging.debug("Skipping puzzle %s: %s", lichess_id, exc)
      continue

    seen_ids.add(lichess_id)
    buckets[target_spec.pack_id].append(parsed)

    if all(len(buckets[spec.pack_id]) >= pack_size for spec in PACK_SPECS):
      break

  for spec in PACK_SPECS:
    if len(buckets[spec.pack_id]) < pack_size:
      raise RuntimeError(
          f"Only collected {len(buckets[spec.pack_id])}/{pack_size} puzzles "
          f"for pack {spec.pack_id} after inspecting {inspected} rows"
      )

  all_puzzles: list[dict[str, Any]] = []
  packs_meta: list[dict[str, Any]] = []
  global_id = 1
  for spec in PACK_SPECS:
    pack_items = sorted(
        buckets[spec.pack_id], key=lambda item: (item["rating"], item["lichess_id"])
    )
    for pack_pos, item in enumerate(pack_items, start=1):
      primary_theme = item.pop("primary_theme")
      all_puzzles.append({
          "id": global_id,
          "pack": spec.pack_id,
          "pack_index": pack_pos,
          "lichess_id": item["lichess_id"],
          "rating": item["rating"],
          "themes": item["themes"],
          "name": f"#{pack_pos} · {primary_theme} ({item['rating']})",
          "fen": item["fen"],
          "last_move": item["last_move"],
          "orientation": item["orientation"],
          "side_to_move": item["side_to_move"],
          "solution_san": item["solution_san"],
          "solution_steps": item["solution_steps"],
          "hint": item["hint"],
      })
      global_id += 1

    packs_meta.append({
        "id": spec.pack_id,
        "label": spec.label,
        "short_label": spec.short_label,
        "rating_min": spec.rating_min,
        "rating_max": spec.rating_max,
        "count": len(pack_items),
    })

  verify_puzzle_bundle(all_puzzles)
  logging.info(
      "Collected and verified %d puzzles across %d packs from %d CSV rows",
      len(all_puzzles),
      len(packs_meta),
      inspected,
  )
  return {"packs": packs_meta, "puzzles": all_puzzles}


def main(argv: Sequence[str]) -> None:
  del argv
  bundle = collect_packs(
      url=_LICHESS_URL.value,
      pack_size=_PACK_SIZE.value,
      max_rows=_MAX_ROWS.value,
  )
  output_path = Path(_OUTPUT_PATH.value)
  output_path.parent.mkdir(parents=True, exist_ok=True)
  with output_path.open("w", encoding="utf-8") as outfile:
    json.dump(bundle, outfile, indent=2)
    outfile.write("\n")
  logging.info("Wrote %d puzzles to %s", len(bundle["puzzles"]), output_path)


if __name__ == "__main__":
  app.run(main)
