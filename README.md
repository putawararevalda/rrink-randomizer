# Railroad Ink — Seeded Dice Roller

Deterministic dice roller for Railroad Ink (base game and Challenge edition),
with a Balatro-style 8-character seed system.

## Run with uv

```bash
# Install uv if you don't have it
curl -LsSf https://astral.sh/uv/install.sh | sh

# Run the Streamlit app
uv run streamlit run app.py
```

## Run with Docker Compose

```bash
docker compose up --build
```

Then open http://localhost:8501

## Run the CLI (no UI)

```bash
# Base game, random seed
uv run python railroad_ink_seed.py

# Manual seed
uv run python railroad_ink_seed.py --seed XD55DZ57

# Challenge edition
uv run python railroad_ink_seed.py --seed XD55DZ57 --challenge

# Date-based seed
uv run python railroad_ink_seed.py --date 2026-01-01

# Today's seed
uv run python railroad_ink_seed.py --today

# JSON output (for custom integrations)
uv run python railroad_ink_seed.py --seed XD55DZ57 --json
```

## File structure

```
.
├── app.py                  # Streamlit UI
├── railroad_ink_seed.py    # Core roller logic + CLI
├── assets/
│   └── dice/               # 15 die face JPGs (256x256)
├── pyproject.toml          # uv / pip metadata
├── requirements.txt        # Docker deps
├── Dockerfile
└── docker-compose.yml
```
