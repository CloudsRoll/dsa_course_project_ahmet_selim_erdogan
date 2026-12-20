"""Download all of a user's Lichess games via the public API.

Usage:
    python src/fetch_lichess.py <lichess_username> [--max N]

Writes newline-delimited JSON (one game per line) to data/raw/lichess_<username>.ndjson.
data/raw/ is git-ignored, so the raw export never leaves your machine.

Lichess no longer serves bulk game exports to anonymous requests, so a personal
API token is required. Create one (no scopes needed) at
https://lichess.org/account/oauth/token/create and put it in a `.env` file in the
repo root (git-ignored):

    LICHESS_TOKEN=lip_xxxxxxxxxxxx
API docs: https://lichess.org/api#tag/Games/operation/apiGamesUser
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env"
RAW_DIR = ROOT / "data" / "raw"


def out_path(username: str) -> Path:
    return RAW_DIR / f"lichess_{username.lower()}.ndjson"


def load_token() -> str:
    token = os.environ.get("LICHESS_TOKEN")
    if not token and ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            key, _, value = line.partition("=")
            if key.strip() == "LICHESS_TOKEN":
                token = value.strip().strip('"').strip("'")
    if not token:
        sys.exit("No LICHESS_TOKEN found. See the docstring at the top of this file.")
    return token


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
    headers = {"Accept": "application/x-ndjson", "Authorization": f"Bearer {load_token()}"}

    out = out_path(username)
    tmp = out.with_suffix(".part")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    n = 0
    for attempt in range(3):
        with requests.get(url, params=params, headers=headers, stream=True, timeout=60) as r:
            if r.status_code == 429:  # rate-limited: Lichess asks clients to wait a minute
                print("Rate limited, waiting 60s...", file=sys.stderr)
                time.sleep(60)
                continue
            if r.status_code == 401:
                sys.exit("Lichess rejected the token (401). Check LICHESS_TOKEN in .env.")
            if r.status_code == 404:
                sys.exit(f"User '{username}' not found on Lichess.")
            r.raise_for_status()
            with tmp.open("w", encoding="utf-8") as f:
                for line in r.iter_lines():
                    if not line:
                        continue
                    json.loads(line)  # validate
                    f.write(line.decode("utf-8") + "\n")
                    n += 1
                    if n % 500 == 0:
                        print(f"  {username}: {n} games...", file=sys.stderr, flush=True)
        tmp.replace(out)  # only overwrite the old file once the download finished
        return n
    sys.exit("Gave up after repeated rate limiting.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("username")
    ap.add_argument("--max", type=int, default=None, help="only fetch the N most recent games")
    a = ap.parse_args()
    count = fetch(a.username, a.max)
    print(f"Saved {count} games to {out_path(a.username).relative_to(ROOT)}")
