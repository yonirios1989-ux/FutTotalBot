"""Refresh completed-game snapshots in an isolated transaction."""
import sqlite3
from hoopr_batch import ingest_batch
from player_catalog import init as catalog_init, key as catalog_key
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
        # Preserve the last verified snapshot for rejected games.
        games -= set(result["rejected"])
        # Independently verified participation is useful even without events,
        # but never replace an existing calendar for a rejected game.
        existing = {r[0] for r in db.execute("SELECT DISTINCT game FROM nba_period_calendar WHERE source='hoopr'")} if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='nba_period_calendar'").fetchone() else set()
        calendar_games = games | (set(result["rejected"]) - existing)
        count = stage.execute("SELECT game FROM nba_period_calendar WHERE source='hoopr'").fetchall()
        count = sum(row[0] in calendar_games for row in count)
        names = {}
        for row in sorted(boxes, key=lambda r: str(r["game_date"])):
            name = row.get("athlete_display_name")
            if str(row["game_id"]) in games and isinstance(name, str) and name.strip():
                names[str(row["athlete_id"])] = name.strip()
        # Copy only verified refreshed games, not unrelated database state.
        calendar = stage.execute("SELECT * FROM nba_period_calendar WHERE source='hoopr'").fetchall()
        scores = stage.execute("SELECT * FROM nba_period_results WHERE source='hoopr'").fetchall()
        from period_store import init as scores_init
        with db:
            calendar_init(db)
            scores_init(db)
            catalog_init(db)
            db.executemany("INSERT OR REPLACE INTO player_catalog VALUES(?,?,?,?,?)",
                [("nba", "hoopr", p, n, catalog_key(n)) for p,n in names.items()])
            for table, selected in (("nba_period_calendar", calendar_games), ("nba_period_results", games)):
                db.executemany("DELETE FROM "+table+" WHERE source='hoopr' AND game=?", [(g,) for g in selected])
            db.executemany("INSERT INTO nba_period_calendar VALUES(?,?,?,?,?)", [r for r in calendar if r[1] in calendar_games])
            db.executemany("INSERT INTO nba_period_results VALUES(?,?,?,?,?,?,?)", [r for r in scores if r[1] in games])
        return {**result, "calendar": count, "catalog": len(names)}
    finally:
        stage.close()


def main():
    """Import an authorized local HoopR JSON snapshot; never publish the database."""
    import argparse
    import json
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--db", required=True, type=Path)
    args = parser.parse_args()
    with args.input.open(encoding="utf-8") as source:
        payload = json.load(source)
    if not isinstance(payload, dict) or any(
        not isinstance(payload.get(key), list) for key in ("plays", "boxes")
    ):
        parser.error("Expected JSON object with plays and boxes arrays")
    db = sqlite3.connect(args.db)
    try:
        result = refresh(db, payload["plays"], payload["boxes"])
        print(json.dumps({"stored": result["stored"], "calendar": result["calendar"],
                          "catalog": result["catalog"], "rejected_games": len(result["rejected"])}))
    finally:
        db.close()


if __name__ == "__main__":
    main()
