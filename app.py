"""
Railroad Ink - Seeded Dice Roller (Streamlit UI)
"""

import base64
import streamlit as st
from datetime import date, datetime
from pathlib import Path
from railroad_ink_seed import (
    validate_seed, date_to_seed, generate_random_seed,
    roll_all_rounds, roll_challenge_cards, get_edition_config,
    ROUNDS, EXPANSION_ROUNDS, BASE_DATE, SEED_CHARS,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _img_b64(path: str) -> str:
    try:
        return base64.b64encode(Path(path).read_bytes()).decode()
    except Exception:
        return ""


def _dice_row_html(rolls: list, labels: list, revealed: bool) -> str:
    """Render all dice for one round as a single flex-row HTML string."""
    if not revealed:
        placeholder = (
            '<div style="flex:1;min-width:0;background:#12122a;border:1px dashed #2a2a4a;'
            'border-radius:10px;aspect-ratio:1;display:flex;align-items:center;'
            'justify-content:center;color:#2a2a4a;font-size:1.4rem">?</div>'
        )
        return (
            '<div style="display:flex;gap:8px;margin-bottom:0.6rem">'
            + placeholder * len(rolls)
            + '</div>'
        )

    cells = []
    for i, face in enumerate(rolls):
        b64 = _img_b64(face.image_path)
        img = (
            f'<img src="data:image/jpeg;base64,{b64}" '
            f'style="width:100%;border-radius:6px;display:block">'
            if b64
            else f'<div style="font-size:1.6rem;text-align:center;padding:0.5rem">{face.emoji}</div>'
        )
        lbl = labels[i].split("(")[1].rstrip(")") if "(" in labels[i] else labels[i]
        
        badge = ""
        if face.challenge_only:
            badge = (
                '<div style="font-size:0.5rem;font-weight:700;text-transform:uppercase;'
                'background:#e63946;color:white;border-radius:3px;padding:1px 4px;'
                'display:inline-block;margin-top:2px;letter-spacing:0.08em">Challenge</div>'
            )
        elif getattr(face, "expansion", "") == "forest":
            badge = (
                '<div style="font-size:0.5rem;font-weight:700;text-transform:uppercase;'
                'background:#2d6a4f;color:#d8f3dc;border-radius:3px;padding:1px 4px;'
                'display:inline-block;margin-top:2px;letter-spacing:0.08em">Forest</div>'
            )
        elif getattr(face, "expansion", "") == "trail":
            badge = (
                '<div style="font-size:0.5rem;font-weight:700;text-transform:uppercase;'
                'background:#588157;color:#e9f5db;border-radius:3px;padding:1px 4px;'
                'display:inline-block;margin-top:2px;letter-spacing:0.08em">Trail</div>'
            )

        cells.append(
            f'<div style="flex:1;min-width:0;text-align:center;background:#0f3460;padding:6px;border-radius:8px;border:1px solid #2a2a4a">'
            f'{img}'
            f'<div style="font-size:0.55rem;font-weight:600;text-transform:uppercase;'
            f'letter-spacing:0.08em;color:#a09080;margin-top:4px">{lbl}</div>'
            f'<div style="font-size:0.65rem;font-weight:600;color:#e8e0d0;'
            f'line-height:1.2;margin-top:1px">{face.name}</div>'
            f'{badge}'
            f'</div>'
        )

    return (
        '<div style="display:flex;gap:8px;margin-bottom:0.6rem">'
        + "".join(cells)
        + '</div>'
    )


# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Railroad Ink Roller",
    page_icon="🚂",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Inter:wght@400;500;600&display=swap');

/* ── Base ── */
html, body, [data-testid="stAppViewContainer"] {
    background-color: #1a1a2e;
    color: #e8e0d0;
}
[data-testid="stSidebar"] {
    background-color: #16213e;
    border-right: 2px solid #e63946;
}
[data-testid="stSidebar"] * { color: #e8e0d0 !important; }

/* ── Header ── */
.rr-title {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 3.2rem;
    letter-spacing: 0.08em;
    color: #e63946;
    line-height: 1;
    margin-bottom: 0;
}
.rr-subtitle {
    font-family: 'Inter', sans-serif;
    font-size: 0.85rem;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: #a09080;
    margin-top: 0.2rem;
    margin-bottom: 1.5rem;
}

/* ── Seed pill ── */
.seed-display {
    display: inline-block;
    font-family: 'Bebas Neue', monospace;
    font-size: 2rem;
    letter-spacing: 0.25em;
    background: #0f3460;
    color: #e2c275;
    padding: 0.3rem 1.2rem;
    border-radius: 6px;
    border: 1px solid #e2c275;
    margin-bottom: 1rem;
}

/* ── Round header ── */
.round-header {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 1.4rem;
    letter-spacing: 0.12em;
    color: #e2c275;
    border-bottom: 2px solid #e63946;
    padding-bottom: 4px;
    margin-bottom: 0.8rem;
}
.round-header.future {
    color: #3a3a5c;
    border-color: #3a3a5c;
}

/* ── Divider ── */
.rr-divider {
    border: none;
    border-top: 1px solid #2a2a4a;
    margin: 1.2rem 0;
}

/* ── Goal card section ── */
.challenge-cards-header {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 1.4rem;
    letter-spacing: 0.15em;
    color: #e63946;
    border-bottom: 2px solid #e63946;
    padding-bottom: 4px;
    margin-bottom: 1rem;
    text-transform: uppercase;
}
.challenge-card-box {
    background: #151528;
    border: 2px solid #e63946;
    border-radius: 10px;
    padding: 1rem 0.8rem;
    text-align: center;
    min-height: 140px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
}
.challenge-card-box.forest-card {
    border-color: #2d6a4f;
    background: #0f241a;
}
.challenge-card-box.trail-card {
    border-color: #588157;
    background: #172417;
}

.challenge-card-id {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 2.5rem;
    color: #e63946;
    line-height: 1;
    margin-bottom: 0.2rem;
}
.forest-card .challenge-card-id { color: #52b788; }
.trail-card .challenge-card-id { color: #a3b18a; }

.challenge-card-name {
    font-family: 'Inter', sans-serif;
    font-size: 0.8rem;
    font-weight: 600;
    color: #e8e0d0;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}
.challenge-card-desc {
    font-family: 'Inter', sans-serif;
    font-size: 0.72rem;
    color: #a09080;
    margin-top: 0.35rem;
    line-height: 1.25;
}

/* ── Rules Banner ── */
.rules-banner {
    background: #12122a;
    border-left: 3px solid #e2c275;
    padding: 0.6rem 0.8rem;
    border-radius: 4px;
    font-size: 0.75rem;
    color: #c9c0b0;
    line-height: 1.4;
    margin-top: 0.6rem;
}

/* ── Streamlit overrides ── */
div[data-testid="stImage"] img {
    border-radius: 8px;
}
.stSelectbox label, .stTextInput label, .stDateInput label,
.stRadio label, .stNumberInput label {
    color: #a09080 !important;
    font-family: 'Inter', sans-serif;
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
}
.stButton > button {
    background: #e63946;
    color: white;
    border: none;
    border-radius: 6px;
    font-family: 'Bebas Neue', sans-serif;
    font-size: 1.1rem;
    letter-spacing: 0.1em;
    padding: 0.4rem 1.2rem;
    width: 100%;
}
.stButton > button:hover { background: #c1121f; }

input[type="text"], input[type="number"] {
    background: #0f3460 !important;
    color: #e2c275 !important;
    border: 1px solid #2a2a4a !important;
    font-family: 'Bebas Neue', monospace !important;
    letter-spacing: 0.2em !important;
    font-size: 1.1rem !important;
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Sidebar — controls
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown('<div class="rr-title">🚂 RR INK</div>', unsafe_allow_html=True)
    st.markdown('<div class="rr-subtitle">Seeded Dice Roller</div>', unsafe_allow_html=True)

    # Edition toggle
    edition = st.radio("Edition", ["Base Game", "Challenge", "Forest", "Trail"], horizontal=False)

    st.markdown('<hr class="rr-divider">', unsafe_allow_html=True)

    # Seed mode
    seed_mode = st.selectbox("Seed mode", ["Random", "Manual", "By date", "Today"])

    seed_str = None
    error_msg = None

    if seed_mode == "Manual":
        raw = st.text_input("Seed (8 chars, A–Z / 0–9)", max_chars=8,
                            placeholder="XD55DZ57").strip().upper()
        if raw:
            try:
                seed_str = validate_seed(raw)
            except ValueError as e:
                error_msg = str(e)

    elif seed_mode == "By date":
        min_date = BASE_DATE
        chosen = st.date_input("Date", value=date.today(), min_value=min_date)
        try:
            seed_str = date_to_seed(chosen)
        except ValueError as e:
            error_msg = str(e)

    elif seed_mode == "Today":
        try:
            seed_str = date_to_seed(date.today())
        except ValueError as e:
            error_msg = str(e)

    # Random: generate once per session, or on button press
    if seed_mode == "Random":
        if "random_seed" not in st.session_state:
            st.session_state.random_seed = generate_random_seed()
        seed_str = st.session_state.random_seed
        if st.button("🎲 New random seed"):
            st.session_state.random_seed = generate_random_seed()
            seed_str = st.session_state.random_seed

    st.markdown('<hr class="rr-divider">', unsafe_allow_html=True)

    # Legend & Rules for the selected edition
    num_rounds, _, labels = get_edition_config(edition=edition)
    st.markdown(f"**Dice ({len(labels)} dice · {num_rounds} rounds)**")
    for i, lbl in enumerate(labels):
        sub_lbl = lbl.split('(')[1].rstrip(')') if '(' in lbl else lbl
        st.markdown(f"<small style='color:#a09080'>Die {i+1}: {sub_lbl}</small>",
                    unsafe_allow_html=True)

    # Edition quick rules guide
    if edition == "Forest":
        st.markdown(
            '<div class="rules-banner">'
            '🌲 <b>Forest Expansion Rules:</b><br>'
            '• 6 rounds total.<br>'
            '• Forest dice are <i>optional</i> to draw.<br>'
            '• Do <i>not</i> need to connect to existing routes or trees.<br>'
            '• Score your top 2 largest forests (2 pts/tile for largest, 1 pt/tile for 2nd).'
            '</div>',
            unsafe_allow_html=True
        )
    elif edition == "Trail":
        st.markdown(
            '<div class="rules-banner">'
            '🥾 <b>Trail Expansion Rules:</b><br>'
            '• 6 rounds total.<br>'
            '• Trails travel through <i>corners</i> of spaces.<br>'
            '• Auto-connect to Stations touching that corner.<br>'
            '• Open trail ends do <i>not</i> count as errors.<br>'
            '• Score half network value for connected Stations.'
            '</div>',
            unsafe_allow_html=True
        )
    elif edition == "Challenge":
        st.markdown(
            '<div class="rules-banner">'
            '★ <b>Challenge Edition Rules:</b><br>'
            '• 7 rounds total.<br>'
            '• Trigger Special Buildings: Factories (duplicate die), Universities (free special route), Villages (bonus pts).<br>'
            '• Complete Goals before opponents for bonus points.'
            '</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="rules-banner">'
            '🚂 <b>Base Game Rules:</b><br>'
            '• 7 rounds total.<br>'
            '• Connect Exits, extend longest Highway & Railway, avoid incomplete route errors.'
            '</div>',
            unsafe_allow_html=True
        )

# ---------------------------------------------------------------------------
# Main area
# ---------------------------------------------------------------------------

edition_titles = {
    "Base Game": "Base Game",
    "Challenge": "Challenge Edition",
    "Forest": "Forest Expansion (Challenge)",
    "Trail": "Trail Expansion (Challenge)",
}

# Header
st.markdown('<div class="rr-title">Railroad Ink</div>', unsafe_allow_html=True)
st.markdown(
    f'<div class="rr-subtitle">{edition_titles.get(edition, edition)} · Seeded Dice Roller</div>',
    unsafe_allow_html=True,
)

if error_msg:
    st.error(error_msg)
    st.stop()

if seed_str is None:
    st.info("Enter a seed in the sidebar to get started.")
    st.stop()

# Show seed pill
st.markdown(f'<div class="seed-display">{seed_str}</div>', unsafe_allow_html=True)
if seed_mode == "By date":
    st.caption(f"Date seed · {chosen.strftime('%B %d, %Y')}")
elif seed_mode in ("Today", "Random"):
    st.caption(f"{'Today · ' + date.today().isoformat() if seed_mode == 'Today' else 'Random seed'}")

# Reset round counter when seed or edition changes
if st.session_state.get("last_seed") != seed_str or st.session_state.get("last_edition") != edition:
    st.session_state.current_round = 0
    st.session_state.last_seed = seed_str
    st.session_state.last_edition = edition
if "current_round" not in st.session_state:
    st.session_state.current_round = 0

# Roll
results = roll_all_rounds(seed_str, edition=edition)
num_rounds, _, labels = get_edition_config(edition=edition)

# ---------------------------------------------------------------------------
# Goal / Challenge cards (Challenge, Forest, Trail)
# ---------------------------------------------------------------------------

if edition != "Base Game":
    header_titles = {
        "Challenge": "Challenge Goals (3 Basic Cards)",
        "Forest": "Challenge & Forest Goals (2 Basic + 1 Forest Card)",
        "Trail": "Challenge & Trail Goals (2 Basic + 1 Trail Card)",
    }
    st.markdown(f'<div class="challenge-cards-header">{header_titles.get(edition, "Goal Cards")}</div>', unsafe_allow_html=True)

    active_cards = roll_challenge_cards(seed_str, edition=edition)
    card_cols = st.columns(3)
    for col, card in zip(card_cols, active_cards):
        extra_class = ""
        card_badge = ""
        if getattr(card, "expansion", "") == "forest":
            extra_class = "forest-card"
            card_badge = '<div style="font-size:0.55rem;font-weight:700;color:#52b788;text-transform:uppercase;letter-spacing:0.08em;margin-top:3px">Forest Expansion Goal</div>'
        elif getattr(card, "expansion", "") == "trail":
            extra_class = "trail-card"
            card_badge = '<div style="font-size:0.55rem;font-weight:700;color:#a3b18a;text-transform:uppercase;letter-spacing:0.08em;margin-top:3px">Trail Expansion Goal</div>'
        else:
            card_badge = '<div style="font-size:0.55rem;font-weight:700;color:#a09080;text-transform:uppercase;letter-spacing:0.08em;margin-top:3px">Basic Goal</div>'

        with col:
            st.markdown(
                f'<div class="challenge-card-box {extra_class}">'
                f'<div class="challenge-card-id">{card.id}</div>'
                f'<div class="challenge-card-name">{card.name}</div>'
                f'<div class="challenge-card-desc">{getattr(card, "description", "")}</div>'
                f'{card_badge}'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown('<hr class="rr-divider">', unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Rounds grid
# ---------------------------------------------------------------------------

for r in results:
    rnum = r["round"]
    revealed = rnum <= st.session_state.current_round

    hdr_class = "round-header" if revealed else "round-header future"
    hdr_col, btn_col = st.columns([9, 1])
    with hdr_col:
        st.markdown(f'<div class="{hdr_class}">Round {rnum}</div>', unsafe_allow_html=True)
    with btn_col:
        if rnum == st.session_state.current_round + 1:
            if st.button("+", key=f"reveal_{rnum}"):
                st.session_state.current_round = rnum
                st.rerun()

    st.markdown(_dice_row_html(r["rolls"], labels, revealed), unsafe_allow_html=True)

    st.markdown('<hr class="rr-divider">', unsafe_allow_html=True)
