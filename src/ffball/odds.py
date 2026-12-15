"""Betting lines (The Odds API): implied team totals and spreads.

Implied team total = (game total - team spread) / 2, using the median line
across US sportsbooks. Logged with every projection as information only (they
do NOT change projections yet): the free API plan has no history, so this can't
be backtested and has to prove itself on new data first.

Needs ODDS_API_KEY (GitHub secret / .env). Without it, this quietly does nothing.
Each fetch costs 2 of the free plan's 500 monthly credits; results are cached
for 3 hours.
"""

from __future__ import annotations

import json
import os
import statistics
import time
import urllib.parse
import urllib.request
from pathlib import Path

URL = "https://api.the-odds-api.com/v4/sports/americanfootball_nfl/odds/"
CACHE = Path(__file__).resolve().parents[2] / ".cache" / "odds.json"
CACHE_SECONDS = 3 * 3600

TEAM_CODES = {
    "Arizona Cardinals": "ARI", "Atlanta Falcons": "ATL", "Baltimore Ravens": "BAL",
    "Buffalo Bills": "BUF", "Carolina Panthers": "CAR", "Chicago Bears": "CHI",
    "Cincinnati Bengals": "CIN", "Cleveland Browns": "CLE", "Dallas Cowboys": "DAL",
    "Denver Broncos": "DEN", "Detroit Lions": "DET", "Green Bay Packers": "GB",
    "Houston Texans": "HOU", "Indianapolis Colts": "IND", "Jacksonville Jaguars": "JAX",
    "Kansas City Chiefs": "KC", "Las Vegas Raiders": "LV", "Los Angeles Chargers": "LAC",
    "Los Angeles Rams": "LAR", "Miami Dolphins": "MIA", "Minnesota Vikings": "MIN",
    "New England Patriots": "NE", "New Orleans Saints": "NO", "New York Giants": "NYG",
    "New York Jets": "NYJ", "Philadelphia Eagles": "PHI", "Pittsburgh Steelers": "PIT",
    "San Francisco 49ers": "SF", "Seattle Seahawks": "SEA", "Tampa Bay Buccaneers": "TB",
    "Tennessee Titans": "TEN", "Washington Commanders": "WSH",
}


def parse(events: list) -> dict[str, dict]:
    """{team_code: {"implied_total", "spread", "game_total"}} from Odds API events."""
    out: dict[str, dict] = {}
    # The API lists every upcoming game; keep each team's NEXT game only.
    for ev in sorted(events or [], key=lambda e: e.get("commence_time") or ""):
        home, away = ev.get("home_team"), ev.get("away_team")
        totals, spreads = [], {home: [], away: []}
        for bk in ev.get("bookmakers") or []:
            for m in bk.get("markets") or []:
                for o in m.get("outcomes") or []:
                    if o.get("point") is None:
                        continue
                    if m.get("key") == "totals" and o.get("name") == "Over":
                        totals.append(float(o["point"]))
                    elif m.get("key") == "spreads" and o.get("name") in spreads:
                        spreads[o["name"]].append(float(o["point"]))
        if not totals:
            continue
        total = statistics.median(totals)
        for team in (home, away):
            code = TEAM_CODES.get(team)
            if not code or not spreads[team] or code in out:
                continue
            spread = statistics.median(spreads[team])
            out[code] = {"implied_total": round((total - spread) / 2, 2),
                         "spread": spread, "game_total": total}
    return out


def fetch(api_key: str | None = None, timeout: int = 30) -> tuple[dict[str, dict], str]:
    """Returns (lines by team, note). Empty dict when no key or on failure."""
    key = (api_key or os.getenv("ODDS_API_KEY") or "").strip()
    if not key:
        return {}, "Betting lines: no ODDS_API_KEY set"
    try:
        if CACHE.exists() and time.time() - CACHE.stat().st_mtime < CACHE_SECONDS:
            return parse(json.loads(CACHE.read_text())), "Betting lines: cached"
    except Exception:  # noqa: BLE001
        pass
    q = urllib.parse.urlencode({"apiKey": key, "regions": "us", "markets": "spreads,totals",
                                "oddsFormat": "american"})
    with urllib.request.urlopen(URL + "?" + q, timeout=timeout) as r:
        events = json.load(r)
        left = r.headers.get("x-requests-remaining", "?")
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps(events))
    except Exception:  # noqa: BLE001
        pass
    lines = parse(events)
    return lines, f"Betting lines: {len(lines)} teams ({left} API credits left this month)"
