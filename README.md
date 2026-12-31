# My chess with a lot of time vs. very little time

DSA210 course project, Fall 2026 · Ahmet Selim Erdoğan

I have played on Lichess since 2017 (account `ahmet2004`). This project uses all of my games to ask
how my chess changes depending on how much free time I have. Three periods of my life give a natural
comparison:

| Period | Dates | Free time |
|---|---|---|
| Lockdown | 16 Mar 2020 – 5 Sep 2021 (schools closed in Turkey) | a lot |
| University, final weeks | first two weeks of January and June, ±3 days (2022 onwards) | very little |
| University, normal weeks | the rest of the university period | normal |

## Data

- **Source:** my own games, downloaded with the Lichess API (`src/fetch_lichess.py`).
- **Size:** 3,046 games (3,014 standard chess), June 2017 – December 2026.
- **One row per game** (`data/games.csv`): time, time control, colour, result and how the game
  ended, my rating and the opponent's rating, opening, number of moves, and my remaining clock after every move.
- **Privacy:** opponent usernames are replaced by a short hash. The raw API export stays in
  `data/raw/` and is not committed.

## Repository

```
data/games.csv          one row per game
src/fetch_lichess.py    downloads my games from the Lichess API
src/build_games_table.py  raw export -> data/games.csv
src/features.py         loads the table and adds the analysis columns (periods, sessions, surprise, clock use)
notebooks/01_eda.ipynb  exploratory data analysis
figures/                charts saved by the notebooks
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
- [ ] Causal analysis (lockdown)
- [ ] Machine learning
- [ ] Presentation
