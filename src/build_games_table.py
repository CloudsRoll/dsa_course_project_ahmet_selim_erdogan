"""Turn the raw Lichess export into one tidy row per game, from *my* point of view.

Usage:
    python src/build_games_table.py <username> [<username> ...]

Reads  data/raw/lichess_<username>.ndjson for each account
Writes data/processed/games.csv
Opponent names are hashed so they don't appear in the CSV. The games themselves
are public on Lichess, and game_id links to them.
"""
import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "games.csv"


def anon(name: str | None) -> str | None:
    """Stable short hash so repeat opponents can still be grouped without exposing names."""
    if not name:
        return None
    return hashlib.sha256(name.lower().encode()).hexdigest()[:10]


def row(g: dict, me: str) -> dict | None:
    players = g.get("players", {})
    white_id = players.get("white", {}).get("user", {}).get("id")
    color = "white" if white_id == me else "black"
    opp_color = "black" if color == "white" else "white"
    mine, opp = players.get(color, {}), players.get(opp_color, {})
    if mine.get("user", {}).get("id") != me:
        return None  # shouldn't happen, but skip anything odd

    winner = g.get("winner")
    result = "draw" if winner is None else ("win" if winner == color else "loss")

    moves = (g.get("moves") or "").split()
    clocks = g.get("clocks") or []                    # centiseconds, alternating W/B
    my_clocks = clocks[0::2] if color == "white" else clocks[1::2]
    clock = g.get("clock") or {}
    my_an = mine.get("analysis") or {}
    opening = g.get("opening") or {}

    return {
        "account": me,
        "game_id": g["id"],
        "played_at_utc": pd.to_datetime(g["createdAt"], unit="ms", utc=True),
        "ended_at_utc": pd.to_datetime(g.get("lastMoveAt", g["createdAt"]), unit="ms", utc=True),
        "rated": g.get("rated"),
        "variant": g.get("variant"),
        "speed": g.get("speed"),
        "clock_initial_s": clock.get("initial"),
        "clock_increment_s": clock.get("increment"),
        "color": color,
        "result": result,
        "status": g.get("status"),                    # mate, resign, outoftime, draw, ...
        "my_rating": mine.get("rating"),
        "my_rating_diff": mine.get("ratingDiff"),
        "opp_rating": opp.get("rating"),
        "opp_is_bot": opp.get("aiLevel") is not None or opp.get("user", {}).get("title") == "BOT",
        "opp_hash": anon(opp.get("user", {}).get("name")),
        "n_plies": len(moves),
        "n_my_moves": (len(moves) + (color == "white")) // 2,
        "opening_eco": opening.get("eco"),
        "opening_name": opening.get("name"),
        "my_final_clock_s": my_clocks[-1] / 100 if my_clocks else None,
        "analysed": bool(my_an),
        "my_acpl": my_an.get("acpl"),
        "my_accuracy": my_an.get("accuracy"),
        "my_inaccuracies": my_an.get("inaccuracy"),
        "my_mistakes": my_an.get("mistake"),
        "my_blunders": my_an.get("blunder"),
        "moves": " ".join(moves),
        "my_clocks_cs": " ".join(map(str, my_clocks)),
    }


def main(usernames: list[str]) -> pd.DataFrame:
    rows = []
    for username in usernames:
        me = username.lower()
        with (RAW_DIR / f"lichess_{me}.ndjson").open(encoding="utf-8") as f:
            for line in f:
                r = row(json.loads(line), me)
                if r:
                    rows.append(r)
    df = pd.DataFrame(rows).sort_values("played_at_utc").reset_index(drop=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("usernames", nargs="+")
    df = main(ap.parse_args().usernames)
    print(f"Wrote {len(df)} games to {OUT.relative_to(ROOT)}")
    print(df[["account", "speed", "result"]].value_counts().unstack(fill_value=0))
