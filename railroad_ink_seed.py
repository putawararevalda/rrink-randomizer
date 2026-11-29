"""
Railroad Ink - Seed-Based Dice Roller
======================================
Supports four editions:
  - Base Game  (Deep Blue / Blazing Red)     : 9 route types, 4 dice, 7 rounds
  - Challenge  (Lush Green / Shining Yellow) : 15 route types, 4 dice, 7 rounds
  - Forest     (Lush Green Expansion)        : 6 dice (4 route + 2 forest), 6 rounds
  - Trail      (Lush Green Expansion)        : 6 dice (4 route + 2 trail), 6 rounds

Seed formats:
  - Manual  : 8-char alphanumeric string, e.g. "XD55DZ57"
  - Date    : date object -> deterministic base-36 seed string
  - Random  : randomly generated 8-char seed

Usage:
  python railroad_ink_seed.py                          # random seed, base game
  python railroad_ink_seed.py --seed XD55DZ57          # manual seed, base game
  python railroad_ink_seed.py --seed XD55DZ57 --challenge  # Challenge edition
  python railroad_ink_seed.py --seed XD55DZ57 --forest     # Forest edition
  python railroad_ink_seed.py --seed XD55DZ57 --trail      # Trail edition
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

BASE_DATE       = date(2026, 1, 1)
ROUNDS          = 7
EXPANSION_ROUNDS = 6
SEED_CHARS      = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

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
    expansion: str = ""     # "forest", "trail", etc.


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

# ── Forest expansion faces ──────────────────────────────────────────────────

FACE_FOREST_STRAIGHT_HIGHWAY = DieFace(
    name="Forest Straight Highway", emoji="🌲🛣️→", symbol="FSH",
    image_path="assets/dice/forest_straight_highway.jpg",
    expansion="forest",
)
FACE_FOREST_CURVED_HIGHWAY = DieFace(
    name="Forest Curved Highway", emoji="🌲🛣️↩", symbol="FCH",
    image_path="assets/dice/forest_curved_highway.jpg",
    expansion="forest",
)
FACE_FOREST_STRAIGHT_RAILWAY = DieFace(
    name="Forest Straight Railway", emoji="🌲🚂→", symbol="FSR",
    image_path="assets/dice/forest_straight_railway.jpg",
    expansion="forest",
)
FACE_FOREST_CURVED_RAILWAY = DieFace(
    name="Forest Curved Railway", emoji="🌲🚂↩", symbol="FCR",
    image_path="assets/dice/forest_curved_railway.jpg",
    expansion="forest",
)
FACE_FOREST_TJUNC_HIGHWAY = DieFace(
    name="Forest T-Junction Highway", emoji="🌲🛣️⊤", symbol="FTH",
    image_path="assets/dice/forest_tjunction_highway.jpg",
    expansion="forest",
)
FACE_FOREST_TJUNC_RAILWAY = DieFace(
    name="Forest T-Junction Railway", emoji="🌲🚂⊤", symbol="FTR",
    image_path="assets/dice/forest_tjunction_railway.jpg",
    expansion="forest",
)

FACE_FOREST_TREES_SPARSE = DieFace(
    name="Forest Grove (4 Trees)", emoji="🌲🌲", symbol="FT4",
    image_path="assets/dice/forest_trees_sparse.jpg",
    expansion="forest",
)
FACE_FOREST_TREES_DENSE = DieFace(
    name="Dense Forest (6 Trees)", emoji="🌲🌲🌲", symbol="FT6",
    image_path="assets/dice/forest_trees_dense.jpg",
    expansion="forest",
)
FACE_FOREST_TREES_CLEARING = DieFace(
    name="Forest Clearing (3 Trees)", emoji="🌲🌿", symbol="FT3",
    image_path="assets/dice/forest_trees_clearing.jpg",
    expansion="forest",
)
FACE_FOREST_TREES_CLUSTER = DieFace(
    name="Tree Cluster (5 Trees)", emoji="🌲🌳🌲", symbol="FT5",
    image_path="assets/dice/forest_trees_cluster.jpg",
    expansion="forest",
)
FACE_FOREST_TREES_WOODS = DieFace(
    name="Deep Woods (4 Trees)", emoji="🌲🪵", symbol="FT4B",
    image_path="assets/dice/forest_trees_woods.jpg",
    expansion="forest",
)
FACE_FOREST_TREES_ANCIENT = DieFace(
    name="Ancient Forest (6 Trees)", emoji="🌳🌲🌳", symbol="FT6B",
    image_path="assets/dice/forest_trees_ancient.jpg",
    expansion="forest",
)

# ── Trail expansion faces ───────────────────────────────────────────────────

FACE_TRAIL_STRAIGHT_HIGHWAY = DieFace(
    name="Trail Straight Highway (Dual)", emoji="🥾🛣️→", symbol="TSH",
    image_path="assets/dice/trail_straight_highway.jpg",
    expansion="trail",
)
FACE_TRAIL_CURVED_HIGHWAY = DieFace(
    name="Trail Curved Highway", emoji="🥾🛣️↩", symbol="TCH",
    image_path="assets/dice/trail_curved_highway.jpg",
    expansion="trail",
)
FACE_TRAIL_TJUNC_HIGHWAY = DieFace(
    name="Trail T-Junction Highway", emoji="🥾🛣️⊤", symbol="TTH",
    image_path="assets/dice/trail_tjunction_highway.jpg",
    expansion="trail",
)
FACE_TRAIL_STRAIGHT_HIGHWAY_SINGLE = DieFace(
    name="Trail Straight Highway (Single)", emoji="🥾🛣️1", symbol="TSH1",
    image_path="assets/dice/trail_straight_highway_single.jpg",
    expansion="trail",
)
FACE_TRAIL_CURVED_HIGHWAY_DUAL = DieFace(
    name="Trail Curved Highway (Dual)", emoji="🥾🛣️↩2", symbol="TCH2",
    image_path="assets/dice/trail_curved_highway_dual.jpg",
    expansion="trail",
)
FACE_TRAIL_OVERPASS = DieFace(
    name="Trail Overpass", emoji="🥾🌉", symbol="TOP",
    image_path="assets/dice/trail_overpass.jpg",
    expansion="trail",
)

FACE_TRAIL_STRAIGHT_RAILWAY = DieFace(
    name="Trail Straight Railway (Dual)", emoji="🥾🚂→", symbol="TSR",
    image_path="assets/dice/trail_straight_railway.jpg",
    expansion="trail",
)
FACE_TRAIL_CURVED_RAILWAY = DieFace(
    name="Trail Curved Railway", emoji="🥾🚂↩", symbol="TCR",
    image_path="assets/dice/trail_curved_railway.jpg",
    expansion="trail",
)
FACE_TRAIL_TJUNC_RAILWAY = DieFace(
    name="Trail T-Junction Railway", emoji="🥾🚂⊤", symbol="TTR",
    image_path="assets/dice/trail_tjunction_railway.jpg",
    expansion="trail",
)
FACE_TRAIL_STRAIGHT_STATION = DieFace(
    name="Trail Straight Station", emoji="🥾🏛️→", symbol="TSS",
    image_path="assets/dice/trail_straight_station.jpg",
    expansion="trail",
)
FACE_TRAIL_CURVED_STATION = DieFace(
    name="Trail Curved Station", emoji="🥾🏛️↩", symbol="TCS",
    image_path="assets/dice/trail_curved_station.jpg",
    expansion="trail",
)
FACE_TRAIL_STRAIGHT_RAILWAY_SINGLE = DieFace(
    name="Trail Straight Railway (Single)", emoji="🥾🚂1", symbol="TSR1",
    image_path="assets/dice/trail_straight_railway_single.jpg",
    expansion="trail",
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

# ── Forest expansion ─────────────────────────────────────────────────────────

FOREST_DICE_ROUTES = [
    FACE_FOREST_STRAIGHT_HIGHWAY,
    FACE_FOREST_CURVED_HIGHWAY,
    FACE_FOREST_STRAIGHT_RAILWAY,
    FACE_FOREST_CURVED_RAILWAY,
    FACE_FOREST_TJUNC_HIGHWAY,
    FACE_FOREST_TJUNC_RAILWAY,
]

FOREST_DICE_TREES = [
    FACE_FOREST_TREES_SPARSE,
    FACE_FOREST_TREES_DENSE,
    FACE_FOREST_TREES_CLEARING,
    FACE_FOREST_TREES_CLUSTER,
    FACE_FOREST_TREES_WOODS,
    FACE_FOREST_TREES_ANCIENT,
]

FOREST_DICE_POOL = [
    BASE_DICE_A,
    BASE_DICE_A,
    CHALLENGE_DICE_3,
    CHALLENGE_DICE_4,
    FOREST_DICE_ROUTES,
    FOREST_DICE_TREES,
]
FOREST_DICE_LABELS = [
    "Die 1 (Route A)",
    "Die 2 (Route A)",
    "Die 3 (Station/Dead-End)",
    "Die 4 (T-junc/Curve/OP)",
    "Die 5 (Forest Routes)",
    "Die 6 (Forest Trees)",
]

# ── Trail expansion ──────────────────────────────────────────────────────────

TRAIL_DICE_HIGHWAY = [
    FACE_TRAIL_STRAIGHT_HIGHWAY,
    FACE_TRAIL_CURVED_HIGHWAY,
    FACE_TRAIL_TJUNC_HIGHWAY,
    FACE_TRAIL_STRAIGHT_HIGHWAY_SINGLE,
    FACE_TRAIL_CURVED_HIGHWAY_DUAL,
    FACE_TRAIL_OVERPASS,
]

TRAIL_DICE_RAILWAY = [
    FACE_TRAIL_STRAIGHT_RAILWAY,
    FACE_TRAIL_CURVED_RAILWAY,
    FACE_TRAIL_TJUNC_RAILWAY,
    FACE_TRAIL_STRAIGHT_STATION,
    FACE_TRAIL_CURVED_STATION,
    FACE_TRAIL_STRAIGHT_RAILWAY_SINGLE,
]

TRAIL_DICE_POOL = [
    BASE_DICE_A,
    BASE_DICE_A,
    CHALLENGE_DICE_3,
    CHALLENGE_DICE_4,
    TRAIL_DICE_HIGHWAY,
    TRAIL_DICE_RAILWAY,
]
TRAIL_DICE_LABELS = [
    "Die 1 (Route A)",
    "Die 2 (Route A)",
    "Die 3 (Station/Dead-End)",
    "Die 4 (T-junc/Curve/OP)",
    "Die 5 (Trail Highway)",
    "Die 6 (Trail Railway)",
]

# ---------------------------------------------------------------------------
# Goal / Challenge cards
# ---------------------------------------------------------------------------

@dataclass
class ChallengeCard:
    id: str      # "A"-"F", "FA"-"FC", "TA"-"TC"
    name: str
    description: str = ""
    expansion: str = ""


CHALLENGE_CARDS: list = [
    ChallengeCard("A", "5 Central Spaces", "Draw anything in at least 5 Central Spaces"),
    ChallengeCard("B", "Activate 3 Villages", "Activate 3 Villages with Stations"),
    ChallengeCard("C", "Full Row / Column", "Fill all spaces of a single row or column"),
    ChallengeCard("D", "3 Corner Spaces", "Draw anything in at least 3 corner spaces"),
    ChallengeCard("E", "3x3 Area Filled", "Fill all spaces in any 3x3 area"),
    ChallengeCard("F", "Circular Route", "Create a closed circular path starting and ending at the same point"),
]

FOREST_GOAL_CARDS: list = [
    ChallengeCard("FA", "5 Separate Forests", "Draw at least 5 separate Forests (can be merged later)", expansion="forest"),
    ChallengeCard("FB", "Diagonal Tree Streak", "Draw an uninterrupted streak of 4 diagonally adjacent spaces with Trees", expansion="forest"),
    ChallengeCard("FC", "Trees Near Exits", "Draw Trees in at least 4 spaces adjacent to Exits", expansion="forest"),
]

TRAIL_GOAL_CARDS: list = [
    ChallengeCard("TA", "Row/Col Trail Streak", "Draw Trails in 5 adjacent spaces on the same row or column", expansion="trail"),
    ChallengeCard("TB", "Station Trail Hub", "Connect at least 3 Trails to the same Station", expansion="trail"),
    ChallengeCard("TC", "Central Area Trails", "Draw Trails in 5 spaces in the Central Area", expansion="trail"),
]


def roll_challenge_cards(seed_str: str, edition: str = "challenge") -> list:
    """
    Pick 3 goal cards deterministically from seed string.
    - Challenge: 3 cards from basic cards (A-F)
    - Forest: 2 basic cards (A-F) + 1 Forest expansion card (FA-FC)
    - Trail: 2 basic cards (A-F) + 1 Trail expansion card (TA-TC)
    """
    ed = edition.lower().strip()
    card_seed = int(hashlib.md5((seed_str + ":cards").encode()).hexdigest(), 16)
    rng = random.Random(card_seed)

    if ed == "forest":
        basic = rng.sample(CHALLENGE_CARDS, 2)
        exp = [rng.choice(FOREST_GOAL_CARDS)]
        return basic + exp
    elif ed == "trail":
        basic = rng.sample(CHALLENGE_CARDS, 2)
        exp = [rng.choice(TRAIL_GOAL_CARDS)]
        return basic + exp
    else:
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
# Edition configuration & Core roller
# ---------------------------------------------------------------------------

def get_edition_config(edition: str = "base", challenge: bool = False) -> tuple[int, list, list]:
    """
    Returns (num_rounds, dice_pool, dice_labels) for the given edition.
    """
    ed = edition.lower().strip()
    if challenge and ed == "base":
        ed = "challenge"

    if ed in ("forest", "forest edition"):
        return EXPANSION_ROUNDS, FOREST_DICE_POOL, FOREST_DICE_LABELS
    elif ed in ("trail", "trail edition"):
        return EXPANSION_ROUNDS, TRAIL_DICE_POOL, TRAIL_DICE_LABELS
    elif ed in ("challenge", "challenge edition"):
        return ROUNDS, CHALLENGE_DICE_POOL, CHALLENGE_DICE_LABELS
    else:
        return ROUNDS, BASE_DICE_POOL, BASE_DICE_LABELS


def roll_all_rounds(seed_str: str, edition: str = "base", challenge: bool = False) -> list:
    """
    Deterministically roll dice for each round from a seed string.

    Args:
        seed_str  : validated 8-char seed
        edition   : "base", "challenge", "forest", or "trail"
        challenge : True = Challenge edition dice pool (backwards compatibility)

    Returns:
        list of {"round": int, "rolls": [DieFace, ...]}
    """
    seed_int = seed_to_int(seed_str)
    rng = random.Random(seed_int)
    num_rounds, dice_pool, _ = get_edition_config(edition=edition, challenge=challenge)

    results = []
    for round_num in range(1, num_rounds + 1):
        rolls = [rng.choice(die_faces) for die_faces in dice_pool]
        results.append({"round": round_num, "rolls": rolls})
    return results

# ---------------------------------------------------------------------------
# Terminal display
# ---------------------------------------------------------------------------

W   = 24


def print_header(seed_str: str, source: str, edition: str = "base", challenge: bool = False):
    num_rounds, _, labels = get_edition_config(edition=edition, challenge=challenge)
    ed_name = "CHALLENGE" if challenge else edition.upper()
    div = "─" * (10 + W * len(labels))
    print()
    print("╔" + "═" * (8 + W * len(labels)) + "╗")
    print(f"║{'RAILROAD INK  ·  SEEDED DICE ROLLER':^{8 + W * len(labels)}}║")
    print("╚" + "═" * (8 + W * len(labels)) + "╝")
    print(f"  Seed    : {seed_str}   ({source})")
    print(f"  Edition : {ed_name}")
    print(f"  Rounds  : {num_rounds}")
    print()
    hdr = f"  {'Round':^7}  "
    for label in labels:
        hdr += f"  {label:<{W}}"
    print(hdr)
    print(div)


def print_results(results: list):
    for r in results:
        rnum = r["round"]
        line = f"  {f'Round {rnum}':^7}  "
        for face in r["rolls"]:
            cell = f"{face.emoji} {face.name}"
            line += f"  {cell:<{W}}"
        print(line)
        print()


def print_summary(results: list, edition: str = "base", challenge: bool = False):
    _, _, labels = get_edition_config(edition=edition, challenge=challenge)
    div = "─" * (10 + W * len(labels))
    print(div)
    print("  Compact summary (symbol codes):")
    print()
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
        tag = ""
        if face.challenge_only:
            tag = " ★ Challenge"
        elif face.expansion:
            tag = f" 🌲 {face.expansion.capitalize()}" if face.expansion == "forest" else f" 🥾 {face.expansion.capitalize()}"
        print(f"    {sym}  =  {face.emoji}  {face.name}{tag}")
    print()
    print("  Image assets → assets/dice/<name>.jpg  (ready for st.image() in Streamlit)")
    print(div)
    print()


def print_all(seed_str: str, source: str, results: list, edition: str = "base", challenge: bool = False):
    print_header(seed_str, source, edition=edition, challenge=challenge)
    print_results(results)
    print_summary(results, edition=edition, challenge=challenge)

# ---------------------------------------------------------------------------
# Streamlit-ready data export
# ---------------------------------------------------------------------------

def to_streamlit_data(seed_str: str, results: list, edition: str = "base", challenge: bool = False) -> dict:
    num_rounds, _, labels = get_edition_config(edition=edition, challenge=challenge)
    ed_name = "challenge" if challenge else edition.lower()
    return {
        "seed":      seed_str,
        "edition":   ed_name,
        "base_date": BASE_DATE.isoformat(),
        "rounds":    num_rounds,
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
                        "expansion":      face.expansion,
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
  python railroad_ink_seed.py --seed XD55DZ57 --forest     # Forest edition
  python railroad_ink_seed.py --seed XD55DZ57 --trail      # Trail edition
  python railroad_ink_seed.py --date 2026-01-01         # date seed (= 00000000)
  python railroad_ink_seed.py --today --forest          # today + Forest edition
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

    parser.add_argument("--edition", "-e", type=str, default=None,
                        choices=["base", "challenge", "forest", "trail"],
                        help="Edition to play: base, challenge, forest, trail")
    parser.add_argument("--challenge", "-c", action="store_true",
                        help="Shortcut for --edition challenge")
    parser.add_argument("--forest", action="store_true",
                        help="Shortcut for --edition forest")
    parser.add_argument("--trail", action="store_true",
                        help="Shortcut for --edition trail")
    parser.add_argument("--json", action="store_true",
                        help="Output structured JSON instead of terminal display")
    return parser.parse_args()


def main():
    args = parse_args()

    # --- Resolve edition ---
    if args.edition:
        edition = args.edition
    elif args.forest:
        edition = "forest"
    elif args.trail:
        edition = "trail"
    elif args.challenge:
        edition = "challenge"
    else:
        edition = "base"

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
    results = roll_all_rounds(seed_str, edition=edition)

    # --- Output ---
    if args.json:
        import json
        data = to_streamlit_data(seed_str, results, edition=edition)
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print_all(seed_str, source, results, edition=edition)


if __name__ == "__main__":
    main()
