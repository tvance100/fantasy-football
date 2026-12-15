"""Dry run: project this week's rosters with the current model; print, send nothing."""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ffball.config import load_settings  # noqa: E402
from ffball.espn import load_league  # noqa: E402
from ffball.projections import MODEL_VERSION, project_roster  # noqa: E402
from ffball.shared_data import load_shared_data  # noqa: E402
from ffball.slate import ET, current_nfl_week  # noqa: E402

s = load_settings()
week = s.week or current_nfl_week(s.season, datetime.now(ET))
sd = load_shared_data(s.season, week, s.stats_season)
print(f"model {MODEL_VERSION} · week {week}")
for n in sd.notes:
    print("  ·", n)
for cfg in s.leagues:
    ld = load_league(cfg, s.season, week, s.espn_s2, s.swid)
    print(f"\n[{cfg.league_name}]  {'player':24}{'pos':>4}{'ESPN':>7}{'Sleeper':>9}{'ours':>7}")
    for p in sorted(project_roster(ld, sd), key=lambda p: (p.position, -p.our_points)):
        sp = p.factors.get("sleeper_pts")
        print(f"  {p.name[:24]:24}{p.position:>4}{p.espn_points:7.1f}"
              f"{'' if sp is None else f'{sp:.1f}':>9}{p.our_points:7.1f}")
