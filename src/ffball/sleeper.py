"""Sleeper's weekly projections, as a second opinion next to ESPN's.

Sleeper publishes projected stat lines (not just points) through its free,
no-key public API. We score those stat lines with each league's own ESPN
scoring rules, so the number is comparable to ESPN's projection for that
league. Kickers and defenses are left to ESPN (their scoring doesn't map
cleanly).

Used in "shadow" mode first: logged and graded on the scorecard, without
changing any start/sit pick, until the data shows it helps.
"""

from __future__ import annotations

import json
import urllib.request

from .scoring import score_stat_line
from .shared_data import norm_name

API = "https://api.sleeper.app/projections/nfl/{season}/{week}?season_type=regular" \
      "&position[]=QB&position[]=RB&position[]=WR&position[]=TE"

# Sleeper stat key -> ESPN stat-line key used by scoring.score_stat_line
KEY_MAP = {
    "pass_att": "passingAttempts",
    "pass_cmp": "passingCompletions",
    "pass_yd": "passingYards",
    "pass_td": "passingTouchdowns",
    "pass_int": "passingInterceptions",
    "pass_2pt": "passing2PtConversions",
    "rush_att": "rushingAttempts",
    "rush_yd": "rushingYards",
    "rush_td": "rushingTouchdowns",
    "rush_2pt": "rushing2PtConversions",
    "rec": "receivingReceptions",
    "rec_tgt": "receivingTargets",
    "rec_yd": "receivingYards",
    "rec_td": "receivingTouchdowns",
    "rec_2pt": "receiving2PtConversions",
    "fum_lost": "lostFumbles",
    "fum": "fumbles",
}
POSITIONS = {"QB", "RB", "WR", "TE"}


def fetch(season: int, week: int, timeout: int = 30) -> dict[str, dict]:
    """{norm_name: {"pos", "team", "stats": {espn_key: value}}} for QB/RB/WR/TE."""
    req = urllib.request.Request(API.format(season=season, week=week),
                                 headers={"User-Agent": "ffball-startsit"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    return parse(data)


def parse(data: list) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for row in data or []:
        pl = row.get("player") or {}
        pos = pl.get("position")
        if pos not in POSITIONS:
            continue
        name = norm_name(f"{pl.get('first_name', '')} {pl.get('last_name', '')}")
        stats = {KEY_MAP[k]: float(v) for k, v in (row.get("stats") or {}).items()
                 if k in KEY_MAP and v is not None}
        if not name or not stats:
            continue
        prev = out.get(name)
        # duplicate names: keep the one with more projected volume
        if prev and sum(prev["stats"].values()) >= sum(stats.values()):
            continue
        out[name] = {"pos": pos, "team": row.get("team") or pl.get("team"), "stats": stats}
    return out


def points(entry: dict | None, scoring_format: list[dict]) -> float | None:
    if not entry:
        return None
    pts, _, _ = score_stat_line(dict(entry["stats"]), scoring_format)
    return round(pts, 2)
