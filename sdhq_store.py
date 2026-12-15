import sqlite3,json,datetime as dt
from sdhq_history import history

def connect(path):
    db=sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS sdhq_games(
    sport TEXT, player TEXT, game TEXT, played TEXT NOT NULL,
    payload TEXT NOT NULL, fetched TEXT NOT NULL,
    PRIMARY KEY(sport,player,game))""")
    return db

def save(db,sport,player,rows):
    now=dt.datetime.now(dt.timezone.utc).isoformat()
    with db:
        for row in rows:
            db.execute("""INSERT INTO sdhq_games VALUES(?,?,?,?,?,?)
            ON CONFLICT(sport,player,game) DO UPDATE SET
            played=excluded.played,payload=excluded.payload,fetched=excluded.fetched""",
            (sport,str(player),str(row["Game_ID"]),row["GAME_DATE"],json.dumps(row),now))

def load(db,sport,player,cutoff,limit=50):
    return [json.loads(x[0]) for x in db.execute(
        "SELECT payload FROM sdhq_games WHERE sport=? AND player=? AND played<? ORDER BY played DESC,game DESC LIMIT ?",
        (sport,str(player),cutoff,limit))]

def refresh(db,sport,player,season=None,limit=50):
    result=history(sport,player,season,limit)
    if not result["rows"]: raise ValueError("Empty history")
    save(db,sport,player,result["rows"])
    return {"count":len(result["rows"]),"credits_used":result["credits_used"],"next_offset":result["next_offset"]}
