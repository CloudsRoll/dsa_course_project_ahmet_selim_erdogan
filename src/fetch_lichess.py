"""Download all of a user's Lichess games via the public API.

Usage:
    python src/fetch_lichess.py <lichess_username> [--max N]

Writes newline-delimited JSON (one game per line) to data/raw/lichess_games.ndjson.
data/raw/ is git-ignored, so the raw export never leaves your machine.
API docs: https://lichess.org/api#tag/Games/operation/apiGamesUser
"""
import argparse
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "lichess_games.ndjson"


def fetch(username: str, max_games: int | None = None) -> int:
    url = f"https://lichess.org/api/games/user/{username}"
    params = {
        "moves": "true",
        "clocks": "true",       # remaining clock after each move
        "evals": "true",        # engine evals, if the game was analysed
        "accuracy": "true",
        "opening": "true",
        "pgnInJson": "false",
    }
    if max_games:
        params["max"] = max_games
    headers = {"Accept": "application/x-ndjson"}

    OUT.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    for attempt in range(3):
        with requests.get(url, params=params, headers=headers, stream=True, timeout=60) as r:
            if r.status_code == 429:  # rate-limited: Lichess asks clients to wait a minute
                print("Rate limited, waiting 60s...", file=sys.stderr)
                time.sleep(60)
                continue
            if r.status_code == 404:
                sys.exit(f"User '{username}' not found on Lichess.")
            r.raise_for_status()
            with OUT.open("w", encoding="utf-8") as f:
                for line in r.iter_lines():
                    if not line:
                        continue
                    json.loads(line)  # validate
                    f.write(line.decode("utf-8") + "\n")
                    n += 1
                    if n % 500 == 0:
                        print(f"  {n} games...", file=sys.stderr)
        return n
    sys.exit("Gave up after repeated rate limiting.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("username")
    ap.add_argument("--max", type=int, default=None, help="only fetch the N most recent games")
    a = ap.parse_args()
    count = fetch(a.username, a.max)
    print(f"Saved {count} games to {OUT.relative_to(ROOT)}")
