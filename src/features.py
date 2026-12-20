"""Load data/games.csv and add the columns used in the analysis.

Everything is from my point of view (ahmet2004). Times are converted to
Istanbul time, because "night", "weekday" and exam weeks only make sense locally.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "games.csv"
TZ = "Europe/Istanbul"

# --- life periods -----------------------------------------------------------
# Schools in Turkey closed on 16 March 2020 and reopened on 6 September 2021.
LOCKDOWN = ("2020-03-16", "2021-09-05")
# I started at Sabancı in autumn 2022.
UNI_START = "2022-09-26"

# Final weeks: first two weeks of June (spring) and of January (fall), +/- 3 days.
FINAL_WINDOWS = [((5, 29), (6, 17)), ((12, 29), (1, 17))]

SESSION_GAP_MIN = 30  # a break longer than this starts a new session


def in_final_window(ts: pd.Timestamp) -> bool:
    md = (ts.month, ts.day)
    for start, end in FINAL_WINDOWS:
        if start <= end:
            if start <= md <= end:
                return True
        elif md >= start or md <= end:  # window wraps over new year
            return True
    return False


def period(ts: pd.Timestamp) -> str:
    if pd.Timestamp(LOCKDOWN[0]) <= ts <= pd.Timestamp(LOCKDOWN[1]) + pd.Timedelta(days=1):
        return "lockdown"
    if ts >= pd.Timestamp(UNI_START):
        return "uni_finals" if in_final_window(ts) else "uni_normal"
    return "other"


def think_times(clocks_cs: str, increment_s: float) -> np.ndarray:
    """Seconds spent on each of my moves, from the remaining-clock list."""
    if not isinstance(clocks_cs, str) or not clocks_cs.strip():
        return np.array([])
    c = np.array([int(x) for x in clocks_cs.split()]) / 100
    spent = -np.diff(c) + (increment_s or 0)
    return np.clip(spent, 0, None)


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
    df["weekday"] = local.dt.dayofweek          # 0 = Monday
    df["is_weekend"] = df["weekday"] >= 5
    df["is_night"] = df["hour"].between(0, 5)
    df["period"] = local.map(period)

    # time control, e.g. "60+0"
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

    # sessions
    gap = df["start"].diff().dt.total_seconds() / 60
    df["session_id"] = ((gap > SESSION_GAP_MIN) | gap.isna()).cumsum()
    df["game_in_session"] = df.groupby("session_id").cumcount() + 1
    df["prev_result"] = df.groupby("session_id")["result"].shift()

    # clock use
    tt = [think_times(c, i) for c, i in zip(df["my_clocks_cs"], df["clock_increment_s"])]
    df["median_think_s"] = [np.median(t) if len(t) else np.nan for t in tt]
    df["max_think_s"] = [t.max() if len(t) else np.nan for t in tt]
    df["moves_under_5s_left"] = [
        int((np.array([int(x) for x in c.split()]) < 500).sum()) if isinstance(c, str) and c.strip() else 0
        for c in df["my_clocks_cs"]
    ]
    return df


def human_games(df: pd.DataFrame) -> pd.DataFrame:
    """Rated games against people, with a known opponent rating."""
    return df[df["rated"] & ~df["opp_is_bot"] & df["opp_rating"].notna()].copy()


def daily_counts(df: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    """One row per calendar day (including days with no games)."""
    days = pd.date_range(start, end, freq="D")
    counts = df.groupby("date").size().reindex(days, fill_value=0)
    out = pd.DataFrame({"date": days, "games": counts.values})
    out["weekday"] = out["date"].dt.dayofweek
    out["is_weekend"] = out["weekday"] >= 5
    out["period"] = out["date"].map(period)
    return out
