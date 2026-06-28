"""
Railroad Ink - Seed-Based Dice Roller
======================================
Supports two editions:
  - Base Game  (Deep Blue / Blazing Red)     : 9 route types, 4 dice
  - Challenge  (Lush Green / Shining Yellow) : 15 route types, 4 dice

Seed formats:
  - Manual  : 8-char alphanumeric string, e.g. "XD55DZ57"
  - Date    : date object -> deterministic base-36 seed string
  - Random  : randomly generated 8-char seed

Usage:
  python railroad_ink_seed.py                          # random seed, base game
  python railroad_ink_seed.py --seed XD55DZ57          # manual seed, base game
  python railroad_ink_seed.py --seed XD55DZ57 --challenge  # Challenge edition
  python railroad_ink_seed.py --date 2026-06-28        # date seed, base game
  python railroad_ink_seed.py --today --challenge      # today + Challenge edition
  python railroad_ink_seed.py --seed XD55DZ57 --json   # JSON output for Streamlit
"""

import random
import hashlib
import argparse
from datetime import date, datetime
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BASE_DATE   = date(2026, 1, 1)
ROUNDS      = 7
SEED_CHARS  = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

# ---------------------------------------------------------------------------
# Die face definitions
# ---------------------------------------------------------------------------

@dataclass
class DieFace:
    name: str
    emoji: str
    symbol: str
    image_path: str         # relative path → drop JPGs here for Streamlit
    image_url: str = ""     # optional remote fallback
    challenge_only: bool = False   # True = Challenge edition only


# ── Base game faces (both editions) ─────────────────────────────────────────

FACE_STRAIGHT_HIGHWAY = DieFace(
    name="Straight Highway", emoji="🛣️ →", symbol="SH",
    image_path="assets/dice/straight_highway.jpg",
)
FACE_TJUNC_HIGHWAY = DieFace(
    name="T-junction Highway", emoji="🛣️ ⊤", symbol="TH",
    image_path="assets/dice/tjunction_highway.jpg",
)
FACE_CURVED_HIGHWAY = DieFace(
    name="Curved Highway", emoji="🛣️ ↩", symbol="CH",
    image_path="assets/dice/curved_highway.jpg",
)
FACE_STRAIGHT_RAILWAY = DieFace(
    name="Straight Railway", emoji="🚂 →", symbol="SR",
    image_path="assets/dice/straight_railway.jpg",
)
FACE_TJUNC_RAILWAY = DieFace(
    name="T-junction Railway", emoji="🚂 ⊤", symbol="TR",
    image_path="assets/dice/tjunction_railway.jpg",
)
FACE_CURVED_RAILWAY = DieFace(
    name="Curved Railway", emoji="🚂 ↩", symbol="CR",
    image_path="assets/dice/curved_railway.jpg",
)
FACE_CURVED_STATION = DieFace(
    name="Curved Station", emoji="🏛️ ↩", symbol="CS",
    image_path="assets/dice/curved_station.jpg",
)
FACE_STRAIGHT_STATION = DieFace(
    name="Straight Station", emoji="🏛️ →", symbol="SS",
    image_path="assets/dice/straight_station.jpg",
)
FACE_OVERPASS = DieFace(
    name="Overpass", emoji="🌉   ", symbol="OP",
    image_path="assets/dice/overpass.jpg",
)

# ── Challenge-only faces ─────────────────────────────────────────────────────

FACE_TJUNC_STATION_1 = DieFace(
    name="T-Junction Station (1)", emoji="🏛️ ⊤1", symbol="T1",
    image_path="assets/dice/tjunction_station_1.jpg",
    challenge_only=True,
)
FACE_TJUNC_STATION_2 = DieFace(
    name="T-Junction Station (2)", emoji="🏛️ ⊤2", symbol="T2",
    image_path="assets/dice/tjunction_station_2.jpg",
    challenge_only=True,
)
FACE_DEAD_END_HIGHWAY = DieFace(
    name="Dead-End Highway", emoji="🛣️ ∎", symbol="DH",
    image_path="assets/dice/dead_end_highway.jpg",
    challenge_only=True,
)
FACE_DEAD_END_RAILWAY = DieFace(
    name="Dead-End Railway", emoji="🚂 ∎", symbol="DR",
    image_path="assets/dice/dead_end_railway.jpg",
    challenge_only=True,
)
FACE_DOUBLE_CURVED_HIGHWAY = DieFace(
    name="Double Curved Highway", emoji="🛣️ ↩↩", symbol="DC",
    image_path="assets/dice/double_curved_highway.jpg",
    challenge_only=True,
)
FACE_DOUBLE_CURVED_RAILWAY = DieFace(
    name="Double Curved Railway", emoji="🚂 ↩↩", symbol="DK",
    image_path="assets/dice/double_curved_railway.jpg",
    challenge_only=True,
)

# ---------------------------------------------------------------------------
# Dice pool definitions
#
# Base game  — 4 dice:
#   Die A (×3): 6 faces — Curved Hwy, Curved Rail, Straight Hwy,
#               Straight Rail, T-junc Hwy, T-junc Rail
#   Die B (×1): 3 unique faces ×2 — Straight Station ×2,
#               Curved Station ×2, Overpass ×2
#
# Challenge edition — 4 dice:
#   Die A (×3): same 6 faces as base
#   Die B (×1): 6 faces — Straight Station, Curved Station, Overpass,
#               T-Junction Station 1, T-Junction Station 2, Dead-End Hwy
#               (Dead-End Rail and Double Curved faces appear on Die A
#               as replacements — see note below)
#
# Challenge edition die composition (confirmed):
#   Die 1 (×2): Straight Hwy, Straight Rail, Curved Hwy, Curved Rail,
#               T-junc Hwy, T-junc Rail  (identical to base Die A)
#   Die 3 (×1): T-Junc Station 1, T-Junc Station 2, Straight Station,
#               Curved Station, Dead-End Hwy, Dead-End Rail
#   Die 4 (×1): T-junc Hwy, T-junc Rail, Double Curved Hwy,
#               Double Curved Rail, Overpass ×2
# ---------------------------------------------------------------------------

# ── Base game ────────────────────────────────────────────────────────────────

BASE_DICE_A = [
    FACE_CURVED_HIGHWAY,
    FACE_CURVED_RAILWAY,
    FACE_STRAIGHT_HIGHWAY,
    FACE_STRAIGHT_RAILWAY,
    FACE_TJUNC_HIGHWAY,
    FACE_TJUNC_RAILWAY,
]

BASE_DICE_B = [
    FACE_STRAIGHT_STATION,
    FACE_STRAIGHT_STATION,   # ×2 for equal probability
    FACE_CURVED_STATION,
    FACE_CURVED_STATION,     # ×2
    FACE_OVERPASS,
    FACE_OVERPASS,           # ×2
]

BASE_DICE_POOL  = [BASE_DICE_A, BASE_DICE_A, BASE_DICE_A, BASE_DICE_B]
BASE_DICE_LABELS = [
    "Die 1 (Route A)",
    "Die 2 (Route A)",
    "Die 3 (Route A)",
    "Die 4 (Station/OP)",
]

# ── Challenge edition ────────────────────────────────────────────────────────
# Die A (×2): same 6 base faces
# Die C (×1): Straight Hwy, Straight Rail, Curved Hwy,
#             Dead-End Hwy, Dead-End Rail, Double Curved Rail
# Die B (×1): Straight Station, Curved Station, Overpass,
#             T-Junc Station 1, T-Junc Station 2, Double Curved Hwy

# Die 3: all 4 station types + 2 dead-ends
CHALLENGE_DICE_3 = [
    FACE_TJUNC_STATION_1,
    FACE_TJUNC_STATION_2,
    FACE_STRAIGHT_STATION,
    FACE_CURVED_STATION,
    FACE_DEAD_END_HIGHWAY,
    FACE_DEAD_END_RAILWAY,
]

# Die 4: 2 T-junctions, 2 double-curves, 2 overpasses
CHALLENGE_DICE_4 = [
    FACE_TJUNC_HIGHWAY,
    FACE_TJUNC_RAILWAY,
    FACE_DOUBLE_CURVED_HIGHWAY,
    FACE_DOUBLE_CURVED_RAILWAY,
    FACE_OVERPASS,
    FACE_OVERPASS,           # ×2 for equal probability
]

# Dice 1 & 2 are identical to base game Die A
CHALLENGE_DICE_POOL = [BASE_DICE_A, BASE_DICE_A, CHALLENGE_DICE_3, CHALLENGE_DICE_4]
CHALLENGE_DICE_LABELS = [
    "Die 1 (Route A)",
    "Die 2 (Route A)",
    "Die 3 (Station/Dead-End)",
    "Die 4 (T-junc/Curve/OP)",
]

# ---------------------------------------------------------------------------
# Challenge cards
# ---------------------------------------------------------------------------

@dataclass
class ChallengeCard:
    id: str      # "A" through "F"
    name: str


CHALLENGE_CARDS: list = [
    ChallengeCard("A", "Card A"),
    ChallengeCard("B", "Card B"),
    ChallengeCard("C", "Card C"),
    ChallengeCard("D", "Card D"),
    ChallengeCard("E", "Card E"),
    ChallengeCard("F", "Card F"),
]


def roll_challenge_cards(seed_str: str) -> list:
    """Pick 3 of 6 challenge cards deterministically from the seed."""
    card_seed = int(hashlib.md5((seed_str + ":cards").encode()).hexdigest(), 16)
    rng = random.Random(card_seed)
    return rng.sample(CHALLENGE_CARDS, 3)

# ---------------------------------------------------------------------------
# Seed utilities
# ---------------------------------------------------------------------------

def validate_seed(seed: str) -> str:
    seed = seed.upper().strip()
    if len(seed) != 8:
        raise ValueError(f"Seed must be exactly 8 characters (got {len(seed)})")
    if not all(c in SEED_CHARS for c in seed):
        raise ValueError(f"Seed must only contain A-Z and 0-9 (got '{seed}')")
    return seed


def seed_to_int(seed: str) -> int:
    return int(hashlib.md5(seed.encode()).hexdigest(), 16)


def date_to_seed(d: date) -> str:
    delta = (d - BASE_DATE).days
    if delta < 0:
        raise ValueError(f"Date must be on or after 2026-01-01 (got {d})")
    if delta == 0:
        return "00000000"
    n, chars = delta, []
    while n:
        chars.append(SEED_CHARS[n % 36])
        n //= 36
    return ''.join(reversed(chars)).zfill(8)


def generate_random_seed() -> str:
    return ''.join(random.choices(SEED_CHARS, k=8))

# ---------------------------------------------------------------------------
# Core roller
# ---------------------------------------------------------------------------

def roll_all_rounds(seed_str: str, challenge: bool = False) -> list:
    """
    Deterministically roll 4 dice × 7 rounds from a seed string.

    Args:
        seed_str  : validated 8-char seed
        challenge : True = Challenge edition dice pool

    Returns:
        list of {"round": int, "rolls": [DieFace, ...]}
    """
    seed_int   = seed_to_int(seed_str)
    rng        = random.Random(seed_int)
    dice_pool  = CHALLENGE_DICE_POOL if challenge else BASE_DICE_POOL

    results = []
    for round_num in range(1, ROUNDS + 1):
        rolls = [rng.choice(die_faces) for die_faces in dice_pool]
        results.append({"round": round_num, "rolls": rolls})
    return results

# ---------------------------------------------------------------------------
# Terminal display
# ---------------------------------------------------------------------------

W   = 24
DIV = "─" * (10 + W * 4)


def print_header(seed_str: str, source: str, challenge: bool):
    edition = "CHALLENGE EDITION" if challenge else "BASE GAME"
    print()
    print("╔══════════════════════════════════════════════════════════════════════════╗")
    print("║              RAILROAD INK  ·  SEEDED DICE ROLLER                        ║")
    print("╚══════════════════════════════════════════════════════════════════════════╝")
    print(f"  Seed    : {seed_str}   ({source})")
    print(f"  Edition : {edition}")
    print(f"  Rounds  : {ROUNDS}")
    print()
    labels = CHALLENGE_DICE_LABELS if challenge else BASE_DICE_LABELS
    hdr = f"  {'Round':^7}  "
    for label in labels:
        hdr += f"  {label:<{W}}"
    print(hdr)
    print(DIV)


def print_results(results: list):
    for r in results:
        rnum = r["round"]
        line = f"  {f'Round {rnum}':^7}  "
        for face in r["rolls"]:
            cell = f"{face.emoji} {face.name}"
            line += f"  {cell:<{W}}"
        print(line)
        print()


def print_summary(results: list, challenge: bool):
    print(DIV)
    print("  Compact summary (symbol codes):")
    print()
    labels = CHALLENGE_DICE_LABELS if challenge else BASE_DICE_LABELS
    hdr = f"  {'Round':^7}  " + "  ".join(f"{l.split()[1]:^6}" for l in labels)
    print(hdr)
    print("  " + "─" * (len(hdr) - 2))
    for r in results:
        rnum = r["round"]
        row = f"  {f'R{rnum}':^7}  " + "  ".join(f"{face.symbol:^6}" for face in r["rolls"])
        print(row)
    print()

    # Symbol key — only show faces that actually appeared
    used_symbols = {face.symbol: face for r in results for face in r["rolls"]}
    print("  Symbol key (faces rolled this game):")
    for sym, face in sorted(used_symbols.items()):
        tag = " ★ Challenge" if face.challenge_only else ""
        print(f"    {sym}  =  {face.emoji}  {face.name}{tag}")
    print()
    print("  Image assets → assets/dice/<name>.jpg  (ready for st.image() in Streamlit)")
    print(DIV)
    print()


def print_all(seed_str: str, source: str, results: list, challenge: bool):
    print_header(seed_str, source, challenge)
    print_results(results)
    print_summary(results, challenge)

# ---------------------------------------------------------------------------
# Streamlit-ready data export
# ---------------------------------------------------------------------------

def to_streamlit_data(seed_str: str, results: list, challenge: bool) -> dict:
    """
    Structured dict for Streamlit consumption.

    Streamlit usage:
        data = to_streamlit_data(seed_str, results, challenge)
        for round_data in data["results"]:
            cols = st.columns(4)
            for col, roll in zip(cols, round_data["rolls"]):
                with col:
                    st.image(roll["image_path"])
                    st.caption(roll["name"])
    """
    labels = CHALLENGE_DICE_LABELS if challenge else BASE_DICE_LABELS
    return {
        "seed":      seed_str,
        "edition":   "challenge" if challenge else "base",
        "base_date": BASE_DATE.isoformat(),
        "rounds":    ROUNDS,
        "dice":      [{"label": l} for l in labels],
        "results": [
            {
                "round": r["round"],
                "rolls": [
                    {
                        "die_index":      i,
                        "die_label":      labels[i],
                        "name":           face.name,
                        "emoji":          face.emoji.strip(),
                        "symbol":         face.symbol,
                        "image_path":     face.image_path,
                        "image_url":      face.image_url,
                        "challenge_only": face.challenge_only,
                    }
                    for i, face in enumerate(r["rolls"])
                ],
            }
            for r in results
        ],
    }

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description="Railroad Ink seeded dice roller (Balatro-style 8-char seeds)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python railroad_ink_seed.py                           # random seed, base game
  python railroad_ink_seed.py --seed XD55DZ57           # manual seed, base game
  python railroad_ink_seed.py --seed XD55DZ57 --challenge  # Challenge edition
  python railroad_ink_seed.py --date 2026-01-01         # date seed (= 00000000)
  python railroad_ink_seed.py --today --challenge       # today + Challenge edition
  python railroad_ink_seed.py --seed XD55DZ57 --json    # JSON for Streamlit
        """
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--seed", "-s", type=str,
                       help="8-char alphanumeric seed (A-Z, 0-9), e.g. XD55DZ57")
    group.add_argument("--date", "-d", type=str,
                       help="Date seed YYYY-MM-DD (must be >= 2026-01-01)")
    group.add_argument("--today", action="store_true",
                       help="Use today's date as seed (daily challenge mode)")

    parser.add_argument("--challenge", "-c", action="store_true",
                        help="Use Challenge edition dice (Lush Green / Shining Yellow)")
    parser.add_argument("--json", action="store_true",
                        help="Output structured JSON instead of terminal display")
    return parser.parse_args()


def main():
    args = parse_args()

    # --- Resolve seed ---
    if args.seed:
        try:
            seed_str = validate_seed(args.seed)
            source = "manual"
        except ValueError as e:
            print(f"[Error] {e}")
            return

    elif args.date:
        try:
            d = datetime.strptime(args.date, "%Y-%m-%d").date()
            seed_str = date_to_seed(d)
            source = f"date {d.isoformat()}"
        except ValueError as e:
            print(f"[Error] {e}")
            return

    elif args.today:
        d = date.today()
        try:
            seed_str = date_to_seed(d)
        except ValueError as e:
            print(f"[Error] {e}")
            return
        source = f"today ({d.isoformat()})"

    else:
        seed_str = generate_random_seed()
        source = "random"

    # --- Roll ---
    results = roll_all_rounds(seed_str, challenge=args.challenge)

    # --- Output ---
    if args.json:
        import json
        data = to_streamlit_data(seed_str, results, challenge=args.challenge)
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print_all(seed_str, source, results, challenge=args.challenge)


if __name__ == "__main__":
    main()
