from ffball import sleeper

FMT = [{"id": 3, "points": 0.04}, {"id": 4, "points": 4}, {"id": 24, "points": 0.1},
       {"id": 25, "points": 6}, {"id": 42, "points": 0.1}, {"id": 43, "points": 6},
       {"id": 53, "points": 1}, {"id": 20, "points": -2}]


def test_parse_and_score_with_league_rules():
    data = [
        {"player": {"first_name": "Ja'Marr", "last_name": "Chase", "position": "WR"},
         "team": "CIN", "stats": {"rec": 7, "rec_yd": 90, "rec_td": 0.6, "pts_ppr": 99}},
        {"player": {"first_name": "Some", "last_name": "Kicker", "position": "K"},
         "stats": {"fgm": 2}},
    ]
    proj = sleeper.parse(data)
    assert set(proj) == {"jamarr chase"}
    # 7 rec + 9.0 yds + 3.6 TD = 19.6 under these rules (ignores Sleeper's own pts)
    assert sleeper.points(proj["jamarr chase"], FMT) == 19.6
    assert sleeper.points(None, FMT) is None
