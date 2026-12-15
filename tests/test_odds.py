from ffball import odds

EVENTS = [{
    "home_team": "Kansas City Chiefs", "away_team": "Denver Broncos",
    "bookmakers": [
        {"markets": [
            {"key": "spreads", "outcomes": [{"name": "Kansas City Chiefs", "point": -7.0},
                                            {"name": "Denver Broncos", "point": 7.0}]},
            {"key": "totals", "outcomes": [{"name": "Over", "point": 45.0},
                                           {"name": "Under", "point": 45.0}]}]},
        {"markets": [
            {"key": "spreads", "outcomes": [{"name": "Kansas City Chiefs", "point": -6.0},
                                            {"name": "Denver Broncos", "point": 6.0}]},
            {"key": "totals", "outcomes": [{"name": "Over", "point": 44.0}]}]},
    ],
}]


def test_implied_team_totals_from_median_lines():
    lines = odds.parse(EVENTS)
    # median total 44.5, KC spread -6.5 -> (44.5 + 6.5)/2 = 25.5 ; DEN (44.5 - 6.5)/2 = 19.0
    assert lines["KC"]["implied_total"] == 25.5
    assert lines["DEN"]["implied_total"] == 19.0
    assert lines["KC"]["spread"] == -6.5


def test_no_key_does_nothing(monkeypatch):
    monkeypatch.delenv("ODDS_API_KEY", raising=False)
    assert odds.fetch()[0] == {}


def test_keeps_each_teams_next_game_only():
    later = {**EVENTS[0], "commence_time": "2026-12-27T18:00:00Z",
             "bookmakers": [{"markets": [
                 {"key": "spreads", "outcomes": [{"name": "Kansas City Chiefs", "point": -1.0},
                                                 {"name": "Denver Broncos", "point": 1.0}]},
                 {"key": "totals", "outcomes": [{"name": "Over", "point": 50.0}]}]}]}
    sooner = {**EVENTS[0], "commence_time": "2026-12-20T18:00:00Z"}
    lines = odds.parse([later, sooner])
    assert lines["KC"]["spread"] == -6.5
