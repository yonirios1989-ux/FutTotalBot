"""Persist independently verified participation, including missing event coverage."""
from datetime import date
from period_history import report_period

def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS nba_period_calendar(
    source TEXT NOT NULL, game TEXT NOT NULL, player TEXT NOT NULL,
    day TEXT NOT NULL, played INTEGER NOT NULL CHECK(played IN (0,1)),
    PRIMARY KEY(source,game,player))""")

def save_boxes(db, boxes):
    records={}
    for r in boxes:
        game,player=str(r["game_id"]),str(r["athlete_id"])
        day=date.fromisoformat(str(r["game_date"])[:10]).isoformat()
        dnp=r["did_not_play"]
        if type(dnp) is not bool: raise ValueError("Unknown participation")
        key=(game,player)
        value=(day,int(not dnp))
        if key in records and records[key]!=value: raise ValueError("Conflicting box score")
        records[key]=value
    init(db)
    with db:
        db.executemany("""INSERT INTO nba_period_calendar VALUES('hoopr',?,?,?,?)
        ON CONFLICT(source,game,player) DO UPDATE SET day=excluded.day,played=excluded.played""",
        [(g,p,d,v) for (g,p),(d,v) in records.items()])
    return len(records)

def report_saved(db,player,period,fields,line,side,cutoff):
    cutoff=date.fromisoformat(cutoff).isoformat()
    init(db)
    calendar=[{"Game_ID":g,"GAME_DATE":d,"played":bool(p)} for g,d,p in db.execute(
        "SELECT game,day,played FROM nba_period_calendar WHERE source='hoopr' AND player=? AND day<? ORDER BY day DESC,game DESC",
        (str(player),cutoff))]
    return report_period(db,"hoopr",str(player),period,calendar,fields,line,side,cutoff)
