"""Local cache of historical player rows, isolated by provider and season."""
import sqlite3
import json
import datetime as dt

def connect(path):
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS nba_history (
        source TEXT NOT NULL, player_id TEXT NOT NULL, season TEXT NOT NULL,
        game_id TEXT NOT NULL, payload TEXT NOT NULL, fetched_at TEXT NOT NULL,
        PRIMARY KEY(source, player_id, season, game_id))""")
    return db

def store(db, source, player_id, season, rows):
    if not source or not season or not rows:
        raise ValueError("Missing source, season or rows")
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    records = []
    seen = {}
    for row in rows:
        game_id = str(row["Game_ID"])
        if not game_id or game_id == "None":
            raise ValueError("Missing game ID")
        payload = json.dumps(row, allow_nan=False, sort_keys=True)
        if game_id in seen and seen[game_id] != payload:
            raise ValueError("Conflicting game rows")
        seen[game_id] = payload
    for game_id, payload in seen.items():
        records.append((source, str(player_id), season, game_id, payload, now))
    with db:
        db.executemany("""INSERT INTO nba_history VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(source, player_id, season, game_id) DO UPDATE SET
            payload=excluded.payload, fetched_at=excluded.fetched_at""", records)
    return len(records)

def load(db, source, player_id, season):
    rows = db.execute("""SELECT payload, fetched_at FROM nba_history
        WHERE source=? AND player_id=? AND season=? ORDER BY game_id""",
        (source, str(player_id), season))
    return [{"row": json.loads(payload), "fetched_at": fetched_at}
            for payload, fetched_at in rows]
