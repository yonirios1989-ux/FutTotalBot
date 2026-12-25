"""Read published HoopR ESPN box scores; never mix ESPN and NBA Stats IDs."""
import argparse
import datetime as dt
import json
import re
import subprocess
from nba_historicos import METRICS, summarize

FIELDS = dict(PTS="points", REB="rebounds", AST="assists",
              FG3M="three_point_field_goals_made", FTM="free_throws_made",
              STL="steals", BLK="blocks", TOV="turnovers", PF="fouls", MIN="minutes")

R_SCRIPT = """
args <- commandArgs(trailingOnly=TRUE)
d <- hoopR::load_nba_player_box(seasons=as.integer(args[1]))
required <- c("athlete_id","season","season_type","game_id","game_date",
              "did_not_play","points","rebounds","assists",
              "three_point_field_goals_made","free_throws_made",
              "steals","blocks","turnovers","fouls","minutes")
stopifnot(all(required %in% names(d)))
d <- d[which(d$athlete_id == as.integer(args[2]) &
             d$season == as.integer(args[1]) & d$season_type == 2 &
             !is.na(d$did_not_play) & !d$did_not_play), required]
d$game_date <- as.character(d$game_date)
cat(jsonlite::toJSON(d, dataframe="rows", na="null"))
"""

def normalize(rows, player_id, year):
    if not isinstance(rows, list) or not rows:
        raise RuntimeError("HoopR: no verified player records")
    result = []
    for row in rows:
        if (row["athlete_id"] != player_id or row["season"] != year
                or row["season_type"] != 2 or row["did_not_play"] is not False):
            raise ValueError("HoopR: unexpected identity or season")
        if not row["game_id"]:
            raise ValueError("HoopR: missing game ID")
        result.append({"Game_ID": str(row["game_id"]),
                       "GAME_DATE": dt.date.fromisoformat(row["game_date"]).isoformat(),
                       **{key: row[value] for key, value in FIELDS.items()}})
    return result

def fetch(player_id, seasons):
    if not isinstance(player_id, int) or player_id <= 0:
        raise ValueError("Explicit positive ESPN athlete ID required")
    rows = []
    for season in dict.fromkeys(seasons):
        if not re.fullmatch(r"20\d{2}-\d{2}", season):
            raise ValueError("Expected YYYY-YY season")
        year = int(season[:4]) + 1
        if season[-2:] != str(year)[-2:]:
            raise ValueError("Invalid season")
        proc = subprocess.run(["Rscript", "--vanilla", "-e", R_SCRIPT,
                               str(year), str(player_id)], capture_output=True,
                              text=True, timeout=180, check=True)
        rows.extend(normalize(json.loads(proc.stdout), player_id, year))
    if not rows:
        raise RuntimeError("HoopR: no seasons loaded")
    return rows

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--espn-id", type=int, required=True)
    p.add_argument("--season", action="append", required=True)
    p.add_argument("--metric", choices=METRICS, required=True)
    p.add_argument("--line", type=float, required=True)
    p.add_argument("--side", choices=("over","under"), default="over")
    p.add_argument("--cutoff", type=dt.date.fromisoformat, required=True)
    a = p.parse_args()
    report = summarize(fetch(a.espn_id, a.season), a.metric, a.line, a.cutoff, a.side)
    print(json.dumps({"source":"hoopR/load_nba_player_box", "id_namespace":"ESPN",
                      "player_id":a.espn_id, "seasons":a.season, "metric":a.metric,
                      "line":a.line, "side":a.side, "cutoff":str(a.cutoff),
                      "windows":report, "warning":"Descriptive frequencies only"},
                     allow_nan=False))

if __name__ == "__main__":
    main()
