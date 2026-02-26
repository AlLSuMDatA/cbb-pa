"""Sports-Reference game results ingestion.

PA Section 1: Data design + leakage control + reproducible pipeline.

Outputs saved by downstream scripts:
- data/raw/games_2024_25.csv
- data/raw/games_early_2025_26.csv

Granularity: one row per game.
Target: home_team_win (binary).

Only use this as the game-results backbone; do NOT add post-game features.
"""

from __future__ import annotations

import datetime as dt
import logging
import re
from typing import Iterator, Optional

import pandas as pd
import requests
from bs4 import BeautifulSoup


_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)
_GAMES_INDEX_URL = (
    "https://www.sports-reference.com/cbb/boxscores/index.cgi"
    "?month={month}&day={day}&year={year}"
)
_SCORE_RE = re.compile(r"^\s*\d+\s*-\s*\d+\s*$")


logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _date_iter(start: dt.date, end: dt.date) -> Iterator[dt.date]:
    """Yield dates inclusive."""
    current = start
    while current <= end:
        yield current
        current += dt.timedelta(days=1)


def _read_html_table(text: str) -> Optional[pd.DataFrame]:
    """Read the daily boxscore table robustly.

    Sports-Reference is consistent but their HTML can vary slightly.
    This keeps ingestion stable (PA: reproducible pipeline).
    """
    tables = pd.read_html(text, flavor="bs4")
    if not tables:
        return None
    # The first table on the daily boxscore index is what we want.
    df = tables[0]
    if df.empty:
        return None
    return df


def fetch_daily_boxscores(date: dt.date) -> pd.DataFrame:
    """Fetch daily boxscore index table."""
    url = _GAMES_INDEX_URL.format(month=date.month, day=date.day, year=date.year)

    resp = requests.get(url, headers={"User-Agent": _USER_AGENT}, timeout=30)
    if resp.status_code != 200:
        logger.warning("%s -> status %s", url, resp.status_code)
        return pd.DataFrame()

    df = _read_html_table(resp.text)
    if df is None:
        return pd.DataFrame()

    df["date"] = date
    return df


def _normalize(df: pd.DataFrame, season_label: int) -> pd.DataFrame:
    """Normalize raw Sports-Reference index rows into modeling-ready game rows."""
    if df.empty:
        return df

    df = df.copy()

    # Normalize column names (strip, lower).
    df.columns = [str(c).strip().lower() for c in df.columns]

    rename_map = {}
    for col in df.columns:
        if col in {"home", "home/neutral"}:
            rename_map[col] = "home_team"
        elif col in {"road", "visitor/neutral"}:
            rename_map[col] = "away_team"
        elif col == "score":
            rename_map[col] = "score"
    if rename_map:
        df = df.rename(columns=rename_map)

    required = {"date", "home_team", "away_team", "score"}
    if not required.issubset(set(df.columns)):
        # If the website changes, fail gracefully.
        missing = sorted(required - set(df.columns))
        logger.warning("Missing required columns: %s", ", ".join(missing))
        return pd.DataFrame()

    df["season"] = season_label

    # Keep only rows with standard score pattern (e.g., 85-78).
    mask = df["score"].astype(str).str.match(_SCORE_RE, na=False)
    df = df[mask].copy()
    if df.empty:
        return df

    scores = df["score"].astype(str).str.split("-", expand=True).astype(int)
    df["home_score"] = scores[0]
    df["away_score"] = scores[1]

    df["home_team"] = df["home_team"].astype(str).str.strip()
    df["away_team"] = df["away_team"].astype(str).str.strip()

    # PA target: binary indicator (classification-ready).
    df["home_team_win"] = (df["home_score"] > df["away_score"]).astype(int)

    keep = [
        "date",
        "season",
        "home_team",
        "away_team",
        "home_score",
        "away_score",
        "home_team_win",
    ]
    return df[keep].reset_index(drop=True)


def fetch_season(start: dt.date, end: dt.date, season_label: int) -> pd.DataFrame:
    """Fetch and normalize all boxscore index tables for a season."""
    frames: list[pd.DataFrame] = []
    for date in _date_iter(start, end):
        daily_raw = fetch_daily_boxscores(date)
        if daily_raw.empty:
            continue
        daily = _normalize(daily_raw, season_label=season_label)
        if not daily.empty:
            frames.append(daily)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def ingest_2024_25(output_path: str) -> None:
    """Training data: full 2024-25 season."""
    df = fetch_season(
        dt.date(2024, 11, 1),
        dt.date(2025, 4, 30),
        season_label=2024,
    )
    df.to_csv(output_path, index=False)


def ingest_early_2025_26(output_path: str) -> None:
    """Evaluation data: early 2025-26 season (first ~2 months)."""
    df = fetch_season(
        dt.date(2025, 11, 1),
        dt.date(2025, 12, 31),
        season_label=2025,
    )
    df.to_csv(output_path, index=False)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Ingest Sports-Reference game results.")
    parser.add_argument(
        "--run",
        choices=["2024_25", "early_2025_26"],
        required=True,
        help="Which ingestion to run.",
    )
    parser.add_argument(
        "--output",
        type=str,
        required=True,
        help="Where to write the CSV.",
    )

    args = parser.parse_args()

    if args.run == "2024_25":
        ingest_2024_25(args.output)
    else:
        ingest_early_2025_26(args.output)
