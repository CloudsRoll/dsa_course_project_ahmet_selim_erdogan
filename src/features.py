"""Load data/games.csv and add the columns used in the analysis.

Everything is from my point of view (ahmet2004). Times are converted to
Istanbul time.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "games.csv"
TZ = "Europe/Istanbul"

OPENING_MOVES = 10       # "opening phase" = my first 10 moves
MIN_GAMES_PER_OPENING = 40


def clock_list(clocks_cs) -> np.ndarray:
    """My remaining clock (seconds) after each of my moves."""
    if not isinstance(clocks_cs, str) or not clocks_cs.strip():
        return np.array([])
    return np.array([int(x) for x in clocks_cs.split()]) / 100


def think_times(clocks: np.ndarray, increment_s: float) -> np.ndarray:
    """Seconds spent on each of my moves (the first move is not timed on Lichess)."""
    if len(clocks) < 2:
        return np.array([])
    return np.clip(-np.diff(clocks) + (increment_s or 0), 0, None)


def opening_time_share(clocks: np.ndarray, initial_s: float, increment_s: float,
                       n: int = OPENING_MOVES) -> float:
    """Share of my starting clock used on my first n moves."""
    if len(clocks) < n or not initial_s:
        return np.nan
    used = initial_s - clocks[n - 1] + (increment_s or 0) * n
    return used / initial_s


def load(path: Path = DATA, standard_only: bool = True) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["start"] = pd.to_datetime(df["played_at_utc"], utc=True, format="mixed").dt.tz_convert(TZ)
    df["end"] = pd.to_datetime(df["ended_at_utc"], utc=True, format="mixed").dt.tz_convert(TZ)
    if standard_only:
        df = df[df["variant"] == "standard"]
    df = df.sort_values("start").reset_index(drop=True)

    local = df["start"].dt.tz_localize(None)
    df["date"] = local.dt.normalize()
    df["year"] = local.dt.year
    df["hour"] = local.dt.hour

    df["time_control"] = (df["clock_initial_s"].fillna(0).astype(int).astype(str) + "+"
                          + df["clock_increment_s"].fillna(0).astype(int).astype(str))
    df["duration_min"] = (df["end"] - df["start"]).dt.total_seconds() / 60

    # result and rating-adjusted performance
    df["score"] = df["result"].map({"win": 1.0, "draw": 0.5, "loss": 0.0})
    df["rating_diff"] = df["opp_rating"] - df["my_rating"]          # > 0: stronger opponent
    df["expected"] = 1 / (1 + 10 ** (df["rating_diff"] / 400))      # Elo expected score
    df["surprise"] = df["score"] - df["expected"]                   # > 0: better than expected

    # how the game ended
    df["lost_on_time"] = (df["result"] == "loss") & df["status"].isin(["outoftime", "timeout"])
    df["resigned"] = (df["result"] == "loss") & (df["status"] == "resign")
    df["ending"] = np.select(
        [df["result"] == "win", df["result"] == "draw", df["lost_on_time"], df["resigned"]],
        ["win", "draw", "lost on time", "resigned"], "lost by mate / other")

    # openings (names come from Lichess, e.g. "Sicilian Defense: Grand Prix Attack")
    name = df["opening_name"].fillna("Unknown")
    df["opening_family"] = name.str.split(":").str[0].str.strip()
    df["opening_variation"] = name.str.split(":").str[1].str.strip().fillna("(main line)")
    df["eco_group"] = df["opening_eco"].str[0]                      # A-E
    moves = df["moves"].fillna("").str.split()
    df["white_first_move"] = moves.str[0]
    df["black_first_move"] = moves.str[1]
    df["opening_key"] = df["opening_family"] + " (" + df["color"] + ")"

    # clock use
    clocks = [clock_list(c) for c in df["my_clocks_cs"]]
    tt = [think_times(c, i) for c, i in zip(clocks, df["clock_increment_s"])]
    df["median_think_s"] = [np.median(t) if len(t) else np.nan for t in tt]
    df["opening_time_share"] = [opening_time_share(c, i0, inc) for c, i0, inc in
                                zip(clocks, df["clock_initial_s"], df["clock_increment_s"])]
    return df


def human_games(df: pd.DataFrame) -> pd.DataFrame:
    """Rated games against people, with a known opponent rating."""
    return df[df["rated"] & ~df["opp_is_bot"] & df["opp_rating"].notna()].copy()


def common_openings(df: pd.DataFrame, min_games: int = MIN_GAMES_PER_OPENING) -> pd.DataFrame:
    """Keep opening + colour combinations with at least `min_games` games."""
    counts = df["opening_key"].value_counts()
    return df[df["opening_key"].isin(counts[counts >= min_games].index)].copy()
