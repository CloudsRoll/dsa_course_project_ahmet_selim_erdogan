# How my openings shape my chess games

DSA210 course project, Fall 2026 · Ahmet Selim Erdoğan

I have played on Lichess since 2017 (account `ahmet2004`). This project uses all of my games to ask
one question: **how does the opening I play shape my games?** Does it change whether I win, and does
it change *how* the game goes: how long it lasts, how much of my clock I spend early on, and how the
game ends?

## Data

- **Source:** my own games, downloaded with the Lichess API (`src/fetch_lichess.py`).
- **Size:** 3,046 games (3,014 standard chess), June 2017 – December 2026. Most are 1-minute bullet.
- **One row per game** (`data/games.csv`): time, time control, colour, result and how the game ended,
  my rating and the opponent's rating, the opening (name and ECO code, as classified by Lichess),
  the moves, and my remaining clock after every move.
- **Privacy:** opponent usernames are replaced by a short one-way hash. The raw API export stays in
  `data/raw/` and is not committed.

## Repository

```
data/games.csv            one row per game
src/fetch_lichess.py      downloads my games from the Lichess API
src/build_games_table.py  raw export -> data/games.csv
src/features.py           loads the table and adds analysis columns (opening family, rating-adjusted score, clock use)
notebooks/01_eda.ipynb    exploratory data analysis
figures/                  charts saved by the notebooks
```

## Reproduce

```bash
pip install -r requirements.txt
# optional, to download the games again (needs a Lichess API token in .env)
python src/fetch_lichess.py ahmet2004
python src/build_games_table.py ahmet2004
jupyter notebook notebooks/01_eda.ipynb
```

## Status

- [x] Data collection
- [x] Exploratory data analysis
- [ ] Hypothesis tests
- [ ] Rating over time
- [ ] Machine learning
- [ ] Presentation
