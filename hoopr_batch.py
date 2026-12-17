from collections import defaultdict
from hoopr_scoring import normalize_game
from period_store import init

def ingest_batch(db,plays,boxes):
    groups=defaultdict(list); boxgroups=defaultdict(list)
    for row in plays: groups[str(row["game_id"])].append(row)
    for row in boxes: boxgroups[str(row["game_id"])].append(row)
    init(db)
    rejected={}; stored=0
    with db:
        for game in sorted(groups.keys() | boxgroups.keys()):
            try:
                result=normalize_game(groups[game],boxgroups[game])
            except (ValueError,KeyError,TypeError,OverflowError):
                rejected[game]="Invalid or incomplete provider records"
                continue
            if result["rejected"]:
                rejected.update(result["rejected"]); continue
            db.execute("DELETE FROM nba_period_results WHERE source=? AND game=?",("hoopr",game))
            for r in result["rows"]:
                db.execute("INSERT INTO nba_period_results VALUES(?,?,?,?,?,?,?)",
                    ("hoopr",game,r["period"],r["player_id"],r["PTS"],r["FG3M"],r["FTM"]))
                stored+=1
    return {"stored":stored,"rejected":rejected}
