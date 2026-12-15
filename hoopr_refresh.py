"""Refresh completed-game snapshots in an isolated transaction."""
import sqlite3
from hoopr_batch import ingest_batch
from period_calendar_store import save_boxes, init as calendar_init

def refresh(db, plays, boxes):
    if db.in_transaction:
        raise ValueError("Refresh requires an idle database connection")
    plays, boxes = list(plays), list(boxes)
    if not boxes:
        raise ValueError("No completed box scores supplied")
    games = {str(r["game_id"]) for r in boxes}
    if any(str(r["game_id"]) not in games for r in plays):
        raise ValueError("Events without completed box scores")
    # Existing helpers commit their transactions; stage on a private copy.
    stage = sqlite3.connect(":memory:")
    try:
        db.backup(stage)
        calendar_init(stage)
        with stage:
            stage.executemany("DELETE FROM nba_period_calendar WHERE source='hoopr' AND game=?", [(g,) for g in games])
        count = save_boxes(stage, boxes)
        result = ingest_batch(stage, plays, boxes)
        # Copy only refreshed games, not unrelated database state.
        calendar = stage.execute("SELECT * FROM nba_period_calendar WHERE source='hoopr'").fetchall()
        scores = stage.execute("SELECT * FROM nba_period_results WHERE source='hoopr'").fetchall()
        from period_store import init as scores_init
        with db:
            calendar_init(db)
            scores_init(db)
            for table in ("nba_period_calendar", "nba_period_results"):
                db.executemany("DELETE FROM "+table+" WHERE source='hoopr' AND game=?", [(g,) for g in games])
            db.executemany("INSERT INTO nba_period_calendar VALUES(?,?,?,?,?)", [r for r in calendar if r[1] in games])
            db.executemany("INSERT INTO nba_period_results VALUES(?,?,?,?,?,?,?)", [r for r in scores if r[1] in games])
        return {**result, "calendar": count}
    finally:
        stage.close()
