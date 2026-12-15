"""Backtest: Sleeper projections vs ESPN vs our model, on the league-wide log.

For every graded league-wide row (Weeks 10+), fetch Sleeper's projection for
that week, score it with that league's ESPN scoring rules, and write a compact,
secret-free CSV (ops/sleeper-backtest.csv) for analysis. Sends no email.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ffball import evaluate as ev  # noqa: E402
from ffball import league_wide as lw  # noqa: E402
from ffball import sleeper, tracking  # noqa: E402
from ffball.config import load_settings  # noqa: E402
from ffball.espn import _setup_league, connect  # noqa: E402

settings = load_settings()
season = settings.season
conn = tracking.connect()
conn.executescript(lw.LW_SCHEMA)
weeks = [w for w in lw.logged_weeks(conn, season)
         if conn.execute("SELECT 1 FROM lw_actuals WHERE season=? AND week=? LIMIT 1",
                         (season, w)).fetchone()]

formats = {}
for cfg in settings.leagues:
    lg = connect(cfg, season, settings.espn_s2, settings.swid)
    _setup_league(lg, cfg, weeks[-1] if weeks else None)
    formats[str(cfg.league_id)] = cfg.scoring_format

out = ROOT / "ops" / "sleeper-backtest.csv"
n = matched = 0
with out.open("w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["week", "league_id", "name_key", "position", "model", "espn", "ours",
                 "sleeper", "actual"])
    for w in weeks:
        proj = sleeper.fetch(season, w)
        for r in ev.gradable(lw.graded_rows(conn, season, w)):
            n += 1
            sp = None
            if r["position"] in sleeper.POSITIONS:
                sp = sleeper.points(proj.get(r["name_key"]), formats[str(r["league_id"])])
                matched += sp is not None
            wr.writerow([w, r["league_id"], r["name_key"], r["position"], r.get("model"),
                         r["espn"], r["ours"], "" if sp is None else sp, r["actual"]])
        print(f"week {w}: {len(proj)} Sleeper projections")
print(f"rows {n}, Sleeper matched {matched}")
