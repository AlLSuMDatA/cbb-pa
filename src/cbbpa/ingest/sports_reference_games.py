"""sports_reference_games.py

PA coverage: Data design, ingestion pipeline, and leakage avoidance (PA Section 1).

This module pulls daily D1 box score index tables from Sports Reference and assembles
a game-level dataset.

The key PA idea: ingestion must be reproducible and documented.
"""

from __future__ import annotations

import datetime as dt
import time
from typing import Iterable, List

import pandas as pd
import requests


BASE_URL = "https://www.sports-reference.com/cbb/boxscores/index.cgi"


def _date_iter(start: dt.date, end: dt.date) -> Iterable[dt.date]:
    """Yield dates inclusive."""
    d = start
    while d <= end:
        yield d
        d += dt.timedelta(days=1)


def fetch_daily_boxscores(day: dt.date, pause: float = 0.1) -> pd.DataFrame:
    """Fetch the Sports Reference daily boxscore index for a date."""
    params = {"month": day.month, "day": day.day, "year": day.year}
    resp = requests.get(BASE_URL, params=params, timeout=30)
    resp.raise_for_status()

    tables = pd.read_html(resp.text)
    if not tables:
        return pd.DataFrame()

    df = tables[0].copy()
    df["date"] = day

    time.sleep(pause)
    return df


def fetch_season(start_date: dt.date, end_date: dt.date, season_label: int) -> pd.DataFrame:
    """Fetch daily tables over a date range and label the season."""
    frames: List[pd.DataFrame] = []
    for day in _date_iter(start_date, end_date):
        frames.append(fetch_daily_boxscores(day))
    df = pd.concat(frames, ignore_index=True)
    df["season"] = season_label
    return df


def _normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize to the modeling schema (placeholder)."""
    # TODO:
    # - derive home/away from Sports Reference row format
    # - map team names to internal labels
    return df"""sports_reference_games

PA coverage: Data design (granularity), ingestion pipeline, and leakage avoidance.

This module pulls daily boxscore index tables from Sports Reference and assembles a
reproducible game-level dataset.

The key PA idea: ingestion must be deterministic and auditable.
"""

from __future__ import annotations

import datetime as dt
import time
from typing import Iterable, List

import pandas as pd
import requests


BASE_URL = "https://www.sports-reference.com/cbb/boxscores/index.cgi"


def _date_iter(start: dt.date, end: dt.date) -> Iterable[dt.date]:
    """Yield dates inclusive."""
    d = start
    while d <= end:
        yield d
        d += dt.timedelta(days=1)


def fetch_daily_boxscores(day: dt.date, pause: float = 0.1) -> pd.DataFrame:
    """Fetch the Sports Reference daily boxscore index for a given date."""
    params = {"month": day.month, "day": day.day, "year": day.year}
    resp = requests.get(BASE_URL, params=params, timeout=30)
    resp.raise_for_status()

    tables = pd.read_html(resp.text)
    if not tables:
        return pd.DataFrame()

    df = tables[0].copy()
    df["date"] = day

    time.sleep(pause)
    return df


def fetch_season(start_date: dt.date, end_date: dt.date, season_label: int) -> pd.DataFrame:
    """Fetch daily tables over a date range and label the season."""
    frames: List[pd.DataFrame] = []
    for day in _date_iter(start_date, end_date):
        frames.append(fetch_daily_boxscores(day))

    df = pd.concat(frames, ignore_index=True)
    df["season"] = season_label
    return df


def _normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize to the modeling schema (placeholder)."""
    # TODO:
    # - derive home/away from Sports Reference row format
    # - map team names to internal labels
    return df


def ingest_2024_25(output_path: str) -> None:
    """Training data: full 2024-25 season."""
    df = fetch_season(dt.date(2024, 11, 1), dt.date(2025, 4, 30), season_label=2024)
    df = _normalize(df)
    df.to_csv(output_path, index=False)


def ingest_early_2025_26(output_path: str) -> None:
    """Evaluation data: early 2025-26 season (first 2 months)."""
    df = fetch_season(dt.date(2025, 11, 1), dt.date(2025, 12, 31), season_label=2025)
    df = _normalize(df)
    df.to_csv(output_path, index=False)



def ingest_2024_25(output_path: str) -> None:
    """Training data: full 2024-25 season."""
    df = fetch_season(dt.date(2024, 11, 1), dt.date(2025, 4, 30), season_label=2024)
    df = _normalize(df)
    pd.to_csv(output_path, index=False)


def ingest_early_2025_26(output_path: str) -> None:
    """Evaluation data: early 2025-26 season (first 2 months)."""
    df = fetch_season(dt.date(2025, 11, 1), dt.date(2025, 12, 31), season_label=2025)
    df = _normalize(df)
    pd.to_csv(output_path, index=False)
