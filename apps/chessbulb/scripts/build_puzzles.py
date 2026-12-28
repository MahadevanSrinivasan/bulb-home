"""Builds enriched puzzles.json for ChessBulb from the Woodpecker puzzle bank.

Parses each puzzle's FEN and SAN movetext solution, validates every move using
legal chess move generation, and computes exact `from` and `to` squares for the
entire main line.
"""

from collections.abc import Sequence
import dataclasses
import json
from pathlib import Path
import re
from typing import Any

from absl import app
from absl import flags
from absl import logging

_INPUT_PATH = flags.DEFINE_string(
    "input_path",
    str(Path(__file__).resolve().parent / "woodpecker_bank.json"),
    "Path to the source woodpecker_bank.json file.",
)
_OUTPUT_PATH = flags.DEFINE_string(
    "output_path",
    str(Path(__file__).resolve().parent.parent / "puzzles.json"),
    "Path where the enriched puzzles.json file will be written.",
)

_FILES = "abcdefgh"
_RANKS = "12345678"
_PIECE_NAMES = {
    "K": "King",
    "Q": "Queen",
    "R": "Rook",
    "B": "Bishop",
    "N": "Knight",
    "P": "Pawn",
}
_SAN_RE = re.compile(
    r"^(?P<piece>[KQRBN])?"
    r"(?P<orig_file>[a-h])?"
    r"(?P<orig_rank>[1-8])?"
    r"(?P<capture>x)?"
    r"(?P<dest>[a-h][1-8])"
    r"(?:=(?P<promo>[QRBN]))?$"
)
_MOVE_NUM_RE = re.compile(r"^\d+\.+$")
_RESULT_TOKENS = frozenset({"*", "1-0", "0-1", "1/2-1/2"})
_KNIGHT_DELTAS = (
    (-2, -1), (-2, 1), (-1, -2), (-1, 2),
    (1, -2), (1, 2), (2, -1), (2, 1),
)
_KING_DELTAS = (
    (-1, -1), (-1, 0), (-1, 1), (0, -1),
    (0, 1), (1, -1), (1, 0), (1, 1),
)
_ORTHO_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))
_DIAG_DIRS = ((1, 1), (1, -1), (-1, 1), (-1, -1))


def coords_to_square(file_idx: int, rank_idx: int) -> str:
  """Converts 0-based (file, rank) indices to algebraic square like 'e4'."""
  return f"{_FILES[file_idx]}{_RANKS[rank_idx]}"


def square_to_coords(square: str) -> tuple[int, int]:
  """Converts algebraic square like 'e4' to 0-based (file, rank) indices."""
  return _FILES.index(square[0]), _RANKS.index(square[1])


@dataclasses.dataclass(frozen=True)
class Move:
  """Represents a single chess move on the board."""

  from_file: int
  from_rank: int
  to_file: int
  to_rank: int
  piece_type: str
  promotion: str | None = None
  is_en_passant: bool = False
  castling_side: str | None = None

  @property
  def from_square(self) -> str:
    return coords_to_square(self.from_file, self.from_rank)

  @property
  def to_square(self) -> str:
    return coords_to_square(self.to_file, self.to_rank)


class ChessBoard:
  """Lightweight legal chess position representation for SAN and UCI resolution."""

  def __init__(
      self,
      grid: list[list[str | None]],
      side: str,
      castling: str,
      ep_square: tuple[int, int] | None,
      halfmove: int = 0,
      fullmove: int = 1,
  ) -> None:
    self.grid = grid
    self.side = side
    self.castling = castling
    self.ep_square = ep_square
    self.halfmove = halfmove
    self.fullmove = fullmove

  @classmethod
  def from_fen(cls, fen: str) -> "ChessBoard":
    """Parses a FEN string into a ChessBoard instance.

    Args:
      fen: Standard Forsyth-Edwards Notation string.

    Returns:
      Parsed ChessBoard.

    Raises:
      ValueError: If the FEN string is malformed.
    """
    parts = fen.strip().split()
    if len(parts) < 4:
      raise ValueError(f"Malformed FEN: {fen!r}")
    rows = parts[0].split("/")
    if len(rows) != 8:
      raise ValueError(f"Invalid FEN rank count in {fen!r}")
    grid: list[list[str | None]] = [[None] * 8 for _ in range(8)]
    for fen_row_idx, row_str in enumerate(rows):
      rank_idx = 7 - fen_row_idx
      file_idx = 0
      for ch in row_str:
        if ch.isdigit():
          file_idx += int(ch)
        else:
          if file_idx >= 8:
            raise ValueError(f"FEN row overflow in {fen!r}")
          grid[rank_idx][file_idx] = ch
          file_idx += 1
      if file_idx != 8:
        raise ValueError(f"FEN row length mismatch in {fen!r}")
    side = parts[1]
    if side not in ("w", "b"):
      raise ValueError(f"Invalid active side {side!r} in {fen!r}")
    castling = parts[2]
    ep_square = None if parts[3] == "-" else square_to_coords(parts[3])
    halfmove = int(parts[4]) if len(parts) > 4 and parts[4].isdigit() else 0
    fullmove = int(parts[5]) if len(parts) > 5 and parts[5].isdigit() else 1
    return cls(
        grid=grid,
        side=side,
        castling=castling,
        ep_square=ep_square,
        halfmove=halfmove,
        fullmove=fullmove,
    )

  def to_fen(self) -> str:
    """Serializes the board state back into a standard FEN string."""
    fen_rows: list[str] = []
    for rank_idx in range(7, -1, -1):
      empty = 0
      row_chars: list[str] = []
      for file_idx in range(8):
        piece = self.grid[rank_idx][file_idx]
        if piece is None:
          empty += 1
        else:
          if empty > 0:
            row_chars.append(str(empty))
            empty = 0
          row_chars.append(piece)
      if empty > 0:
        row_chars.append(str(empty))
      fen_rows.append("".join(row_chars))
    board_part = "/".join(fen_rows)
    castling_part = self.castling if self.castling else "-"
    ep_part = (
        coords_to_square(self.ep_square[0], self.ep_square[1])
        if self.ep_square is not None
        else "-"
    )
    return (
        f"{board_part} {self.side} {castling_part} "
        f"{ep_part} {self.halfmove} {self.fullmove}"
    )

  def clone(self) -> "ChessBoard":
    """Returns a deep copy of the board state."""
    return ChessBoard(
        grid=[row[:] for row in self.grid],
        side=self.side,
        castling=self.castling,
        ep_square=self.ep_square,
        halfmove=self.halfmove,
        fullmove=self.fullmove,
    )

  @staticmethod
  def _piece_side(piece: str) -> str:
    return "w" if piece.isupper() else "b"

  def _find_king(self, side: str) -> tuple[int, int]:
    target = "K" if side == "w" else "k"
    for r in range(8):
      for f in range(8):
        if self.grid[r][f] == target:
          return f, r
    raise ValueError(f"King not found for side {side!r}")

  def is_square_attacked(
      self, target_f: int, target_r: int, by_side: str
  ) -> bool:
    """Checks whether (target_f, target_r) is attacked by `by_side`."""
    pawn_char = "P" if by_side == "w" else "p"
    pawn_src_r = target_r - 1 if by_side == "w" else target_r + 1
    if 0 <= pawn_src_r < 8:
      for df in (-1, 1):
        sf = target_f + df
        if 0 <= sf < 8 and self.grid[pawn_src_r][sf] == pawn_char:
          return True

    knight_char = "N" if by_side == "w" else "n"
    for df, dr in _KNIGHT_DELTAS:
      sf, sr = target_f + df, target_r + dr
      if 0 <= sf < 8 and 0 <= sr < 8 and self.grid[sr][sf] == knight_char:
        return True

    king_char = "K" if by_side == "w" else "k"
    for df, dr in _KING_DELTAS:
      sf, sr = target_f + df, target_r + dr
      if 0 <= sf < 8 and 0 <= sr < 8 and self.grid[sr][sf] == king_char:
        return True

    ortho_chars = ("R", "Q") if by_side == "w" else ("r", "q")
    for df, dr in _ORTHO_DIRS:
      sf, sr = target_f + df, target_r + dr
      while 0 <= sf < 8 and 0 <= sr < 8:
        occ = self.grid[sr][sf]
        if occ is not None:
          if occ in ortho_chars:
            return True
          break
        sf += df
        sr += dr

    diag_chars = ("B", "Q") if by_side == "w" else ("b", "q")
    for df, dr in _DIAG_DIRS:
      sf, sr = target_f + df, target_r + dr
      while 0 <= sf < 8 and 0 <= sr < 8:
        occ = self.grid[sr][sf]
        if occ is not None:
          if occ in diag_chars:
            return True
          break
        sf += df
        sr += dr

    return False

  def apply_move(self, move: Move) -> "ChessBoard":
    """Applies a move on a cloned board and returns the resulting state."""
    nxt = self.clone()
    piece = nxt.grid[move.from_rank][move.from_file]
    assert piece is not None
    captured = nxt.grid[move.to_rank][move.to_file] is not None or move.is_en_passant
    nxt.grid[move.from_rank][move.from_file] = None

    if move.is_en_passant:
      cap_rank = move.to_rank - 1 if self.side == "w" else move.to_rank + 1
      nxt.grid[cap_rank][move.to_file] = None

    if move.castling_side == "K":
      rook = nxt.grid[move.from_rank][7]
      nxt.grid[move.from_rank][7] = None
      nxt.grid[move.from_rank][5] = rook
    elif move.castling_side == "Q":
      rook = nxt.grid[move.from_rank][0]
      nxt.grid[move.from_rank][0] = None
      nxt.grid[move.from_rank][3] = rook

    if move.promotion:
      placed = move.promotion.upper() if self.side == "w" else move.promotion.lower()
    else:
      placed = piece
    nxt.grid[move.to_rank][move.to_file] = placed

    if move.piece_type == "P" and abs(move.to_rank - move.from_rank) == 2:
      nxt.ep_square = (move.from_file, (move.from_rank + move.to_rank) // 2)
    else:
      nxt.ep_square = None

    if nxt.castling and nxt.castling != "-":
      castling = nxt.castling
      if move.piece_type == "K":
        if self.side == "w":
          castling = castling.replace("K", "").replace("Q", "")
        else:
          castling = castling.replace("k", "").replace("q", "")
      from_sq = (move.from_file, move.from_rank)
      to_sq = (move.to_file, move.to_rank)
      if from_sq == (0, 0) or to_sq == (0, 0):
        castling = castling.replace("Q", "")
      if from_sq == (7, 0) or to_sq == (7, 0):
        castling = castling.replace("K", "")
      if from_sq == (0, 7) or to_sq == (0, 7):
        castling = castling.replace("q", "")
      if from_sq == (7, 7) or to_sq == (7, 7):
        castling = castling.replace("k", "")
      nxt.castling = castling or "-"

    nxt.halfmove = 0 if (move.piece_type == "P" or captured) else self.halfmove + 1
    nxt.fullmove = self.fullmove + (1 if self.side == "b" else 0)
    nxt.side = "b" if self.side == "w" else "w"
    return nxt

  def _generate_pseudo_legal_moves(self) -> list[Move]:
    moves: list[Move] = []
    pawn_dir = 1 if self.side == "w" else -1
    start_rank = 1 if self.side == "w" else 6
    promo_rank = 7 if self.side == "w" else 0
    opp_side = "b" if self.side == "w" else "w"

    for r in range(8):
      for f in range(8):
        piece = self.grid[r][f]
        if piece is None or self._piece_side(piece) != self.side:
          continue
        ptype = piece.upper()

        if ptype == "P":
          one_r = r + pawn_dir
          if 0 <= one_r < 8 and self.grid[one_r][f] is None:
            if one_r == promo_rank:
              for p in ("Q", "R", "B", "N"):
                moves.append(Move(f, r, f, one_r, "P", promotion=p))
            else:
              moves.append(Move(f, r, f, one_r, "P"))
              two_r = r + 2 * pawn_dir
              if r == start_rank and self.grid[two_r][f] is None:
                moves.append(Move(f, r, f, two_r, "P"))
          for df in (-1, 1):
            cf = f + df
            if not (0 <= cf < 8 and 0 <= one_r < 8):
              continue
            target = self.grid[one_r][cf]
            if target is not None and self._piece_side(target) == opp_side:
              if one_r == promo_rank:
                for p in ("Q", "R", "B", "N"):
                  moves.append(Move(f, r, cf, one_r, "P", promotion=p))
              else:
                moves.append(Move(f, r, cf, one_r, "P"))
            elif self.ep_square == (cf, one_r):
              moves.append(Move(f, r, cf, one_r, "P", is_en_passant=True))

        elif ptype == "N":
          for df, dr in _KNIGHT_DELTAS:
            nf, nr = f + df, r + dr
            if 0 <= nf < 8 and 0 <= nr < 8:
              occ = self.grid[nr][nf]
              if occ is None or self._piece_side(occ) == opp_side:
                moves.append(Move(f, r, nf, nr, "N"))

        elif ptype in ("B", "R", "Q"):
          dirs = (
              _DIAG_DIRS if ptype == "B"
              else _ORTHO_DIRS if ptype == "R"
              else _DIAG_DIRS + _ORTHO_DIRS
          )
          for df, dr in dirs:
            nf, nr = f + df, r + dr
            while 0 <= nf < 8 and 0 <= nr < 8:
              occ = self.grid[nr][nf]
              if occ is None:
                moves.append(Move(f, r, nf, nr, ptype))
              else:
                if self._piece_side(occ) == opp_side:
                  moves.append(Move(f, r, nf, nr, ptype))
                break
              nf += df
              nr += dr

        elif ptype == "K":
          for df, dr in _KING_DELTAS:
            nf, nr = f + df, r + dr
            if 0 <= nf < 8 and 0 <= nr < 8:
              occ = self.grid[nr][nf]
              if occ is None or self._piece_side(occ) == opp_side:
                moves.append(Move(f, r, nf, nr, "K"))
          home_rank = 0 if self.side == "w" else 7
          if (f, r) == (4, home_rank):
            k_flag = "K" if self.side == "w" else "k"
            q_flag = "Q" if self.side == "w" else "q"
            if (
                k_flag in self.castling
                and self.grid[home_rank][5] is None
                and self.grid[home_rank][6] is None
                and not self.is_square_attacked(4, home_rank, opp_side)
                and not self.is_square_attacked(5, home_rank, opp_side)
                and not self.is_square_attacked(6, home_rank, opp_side)
            ):
              moves.append(
                  Move(4, home_rank, 6, home_rank, "K", castling_side="K")
              )
            if (
                q_flag in self.castling
                and self.grid[home_rank][1] is None
                and self.grid[home_rank][2] is None
                and self.grid[home_rank][3] is None
                and not self.is_square_attacked(4, home_rank, opp_side)
                and not self.is_square_attacked(3, home_rank, opp_side)
                and not self.is_square_attacked(2, home_rank, opp_side)
            ):
              moves.append(
                  Move(4, home_rank, 2, home_rank, "K", castling_side="Q")
              )
    return moves

  def legal_moves(self) -> list[Move]:
    """Returns all legal moves for the side to move."""
    opp_side = "b" if self.side == "w" else "w"
    legal: list[Move] = []
    for move in self._generate_pseudo_legal_moves():
      nxt = self.apply_move(move)
      kf, kr = nxt._find_king(self.side)
      if not nxt.is_square_attacked(kf, kr, opp_side):
        legal.append(move)
    return legal

  def resolve_san(self, san: str) -> tuple[Move, "ChessBoard"]:
    """Resolves a SAN move string against legal moves in the current position.

    Args:
      san: Move in Standard Algebraic Notation (e.g. 'Rxa6#', 'c8=N#', 'O-O').

    Returns:
      Tuple of (resolved Move, resulting ChessBoard).

    Raises:
      ValueError: If the SAN string cannot be parsed or matched uniquely.
    """
    clean = san.strip().rstrip("+#!?")
    if clean in ("O-O", "0-0"):
      candidates = [m for m in self.legal_moves() if m.castling_side == "K"]
    elif clean in ("O-O-O", "0-0-0"):
      candidates = [m for m in self.legal_moves() if m.castling_side == "Q"]
    else:
      match = _SAN_RE.match(clean)
      if not match:
        raise ValueError(f"Unrecognized SAN move: {san!r}")
      piece_type = match.group("piece") or "P"
      orig_file = match.group("orig_file")
      orig_rank = match.group("orig_rank")
      dest_f, dest_r = square_to_coords(match.group("dest"))
      promo = match.group("promo")

      candidates = []
      for move in self.legal_moves():
        if move.piece_type != piece_type:
          continue
        if (move.to_file, move.to_rank) != (dest_f, dest_r):
          continue
        if move.promotion != promo:
          continue
        if orig_file is not None and _FILES[move.from_file] != orig_file:
          continue
        if orig_rank is not None and _RANKS[move.from_rank] != orig_rank:
          continue
        candidates.append(move)

    if len(candidates) != 1:
      raise ValueError(
          f"Expected 1 legal move for {san!r}, found {len(candidates)}"
      )
    chosen = candidates[0]
    return chosen, self.apply_move(chosen)

  def resolve_uci(self, uci: str) -> tuple[Move, "ChessBoard"]:
    """Resolves a UCI move string (e.g. 'e2e4', 'e7e8q') against legal moves.

    Args:
      uci: Move in Universal Chess Interface coordinate notation.

    Returns:
      Tuple of (resolved Move, resulting ChessBoard).

    Raises:
      ValueError: If the UCI string is malformed or illegal in this position.
    """
    clean = uci.strip().lower()
    if len(clean) not in (4, 5):
      raise ValueError(f"Malformed UCI move: {uci!r}")
    from_sq = clean[:2]
    to_sq = clean[2:4]
    promo = clean[4].upper() if len(clean) == 5 else None
    if promo is not None and promo not in ("Q", "R", "B", "N"):
      raise ValueError(f"Invalid UCI promotion in {uci!r}")

    from_f, from_r = square_to_coords(from_sq)
    to_f, to_r = square_to_coords(to_sq)

    candidates = [
        m for m in self.legal_moves()
        if (m.from_file, m.from_rank) == (from_f, from_r)
        and (m.to_file, m.to_rank) == (to_f, to_r)
        and m.promotion == promo
    ]
    if len(candidates) != 1:
      raise ValueError(
          f"Expected 1 legal move for UCI {uci!r}, found {len(candidates)}"
      )
    chosen = candidates[0]
    return chosen, self.apply_move(chosen)

  def move_to_san(
      self, move: Move, next_board: "ChessBoard | None" = None
  ) -> str:
    """Converts a legal Move in the current position to Standard Algebraic Notation.

    Args:
      move: A legal Move in this position.
      next_board: Optional pre-computed resulting ChessBoard after `move`.

    Returns:
      SAN string including disambiguation, captures, promotions, and `+`/`#`.
    """
    if next_board is None:
      next_board = self.apply_move(move)

    if move.castling_side == "K":
      base = "O-O"
    elif move.castling_side == "Q":
      base = "O-O-O"
    else:
      is_capture = (
          self.grid[move.to_rank][move.to_file] is not None
          or move.is_en_passant
      )
      if move.piece_type == "P":
        if is_capture:
          base = f"{_FILES[move.from_file]}x{move.to_square}"
        else:
          base = move.to_square
        if move.promotion:
          base += f"={move.promotion}"
      else:
        others = [
            m for m in self.legal_moves()
            if m.piece_type == move.piece_type
            and (m.to_file, m.to_rank) == (move.to_file, move.to_rank)
            and (m.from_file, m.from_rank) != (move.from_file, move.from_rank)
        ]
        disambig = ""
        if others:
          same_file = any(m.from_file == move.from_file for m in others)
          same_rank = any(m.from_rank == move.from_rank for m in others)
          if not same_file:
            disambig = _FILES[move.from_file]
          elif not same_rank:
            disambig = _RANKS[move.from_rank]
          else:
            disambig = move.from_square
        cap = "x" if is_capture else ""
        base = f"{move.piece_type}{disambig}{cap}{move.to_square}"

    opp = next_board.side
    kf, kr = next_board._find_king(opp)
    if next_board.is_square_attacked(kf, kr, self.side):
      suffix = "#" if not next_board.legal_moves() else "+"
    else:
      suffix = ""
    return base + suffix


def extract_solution_san(solution_text: str) -> list[str]:
  """Extracts main-line SAN tokens from PGN movetext."""
  no_comments = re.sub(r"\{[^}]*\}", " ", solution_text)
  # Strip any parenthesized variations safely.
  cleaned_chars: list[str] = []
  depth = 0
  for ch in no_comments:
    if ch == "(":
      depth += 1
    elif ch == ")":
      depth = max(0, depth - 1)
    elif depth == 0:
      cleaned_chars.append(ch)
  cleaned = "".join(cleaned_chars)

  san_moves: list[str] = []
  for token in cleaned.split():
    if _MOVE_NUM_RE.match(token) or token in _RESULT_TOKENS:
      continue
    if token.startswith("$"):
      continue
    san_moves.append(token)
  return san_moves


def build_hint(name: str, first_san: str) -> str:
  """Builds a concise tactical hint from puzzle name and first moving piece."""
  theme = name.split(" - ", 1)[1].strip() if " - " in name else name.strip()
  clean = first_san.strip()
  if clean.startswith(("O-O", "0-0")):
    piece_label = "King (castle)"
  elif clean and clean[0] in _PIECE_NAMES:
    piece_label = _PIECE_NAMES[clean[0]]
  else:
    piece_label = "Pawn"
  return f"{theme} (first piece: {piece_label})"


def enrich_puzzles(raw_puzzles: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Enriches all puzzles with resolved from/to steps and tactical hints.

  Args:
    raw_puzzles: List of raw puzzle dicts from woodpecker_bank.json.

  Returns:
    List of enriched puzzle dicts ready for the web trainer.

  Raises:
    ValueError: If any puzzle fails to resolve all main-line moves.
  """
  enriched: list[dict[str, Any]] = []
  failures: list[str] = []

  for item in raw_puzzles:
    puzzle_id = item["id"]
    name = item["name"]
    fen = item["fen"]
    orientation = item.get("orientation", "white")
    solution_san = extract_solution_san(item["solution"])

    try:
      board = ChessBoard.from_fen(fen)
      side_to_move = board.side
      steps: list[dict[str, str]] = []
      for san in solution_san:
        moving_side = board.side
        move, board = board.resolve_san(san)
        steps.append({
            "san": san,
            "from": move.from_square,
            "to": move.to_square,
            "side": moving_side,
        })
      if not steps:
        raise ValueError("Empty solution_steps")
      enriched.append({
          "id": puzzle_id,
          "name": name,
          "fen": fen,
          "orientation": orientation,
          "side_to_move": side_to_move,
          "solution_san": solution_san,
          "solution_steps": steps,
          "hint": build_hint(name, solution_san[0]),
      })
    except Exception as exc:  # pylint: disable=broad-except
      failures.append(f"Puzzle {puzzle_id} ({name}): {exc}")

  if failures:
    for msg in failures:
      logging.error("Resolution failure: %s", msg)
    raise ValueError(
        f"{len(failures)}/{len(raw_puzzles)} puzzles failed to resolve"
    )

  return enriched


def main(argv: Sequence[str]) -> None:
  del argv
  input_path = Path(_INPUT_PATH.value)
  output_path = Path(_OUTPUT_PATH.value)
  with input_path.open("r", encoding="utf-8") as infile:
    raw_puzzles = json.load(infile)

  enriched = enrich_puzzles(raw_puzzles)
  output_path.parent.mkdir(parents=True, exist_ok=True)
  with output_path.open("w", encoding="utf-8") as outfile:
    json.dump(enriched, outfile, indent=2)
    outfile.write("\n")

  logging.info(
      "Verified and wrote %d/%d puzzles to %s",
      len(enriched),
      len(raw_puzzles),
      output_path,
  )


if __name__ == "__main__":
  app.run(main)
