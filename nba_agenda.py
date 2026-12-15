import argparse
import datetime as dt
import json
import sqlite3
from zoneinfo import ZoneInfo
from nba_bdl import catalog

def save(db, day, teams, players, games):
    for result in (teams, players, games):
        if not result["complete"]:
            raise ValueError("Incomplete catalog; snapshot rejected")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS teams(id INTEGER PRIMARY KEY, payload TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS players(id INTEGER PRIMARY KEY, team_id INTEGER REFERENCES teams(id), payload TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS games(id INTEGER PRIMARY KEY, home_id INTEGER NOT NULL REFERENCES teams(id), away_id INTEGER NOT NULL REFERENCES teams(id), payload TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS agenda(day TEXT NOT NULL, game_id INTEGER REFERENCES games(id), PRIMARY KEY(day,game_id));
    CREATE TABLE IF NOT EXISTS snapshots(day TEXT PRIMARY KEY, updated_at TEXT NOT NULL, game_count INTEGER NOT NULL);
    """)
    with db:
        for t in teams["data"]:
            db.execute("INSERT INTO teams VALUES (?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",(t["id"],json.dumps(t)))
        for p in players["data"]:
            team=(p.get("team") or {}).get("id")
            db.execute("INSERT INTO players VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET team_id=excluded.team_id,payload=excluded.payload",(p["id"],team,json.dumps(p)))
        db.execute("DELETE FROM agenda WHERE day=?",(day,))
        for g in games["data"]:
            home,away=g["home_team"]["id"],g["visitor_team"]["id"]
            if home==away: raise ValueError("Invalid matchup")
            db.execute("INSERT INTO games VALUES (?,?,?,?) ON CONFLICT(id) DO UPDATE SET home_id=excluded.home_id,away_id=excluded.away_id,payload=excluded.payload",(g["id"],home,away,json.dumps(g)))
            db.execute("INSERT INTO agenda VALUES (?,?)",(day,g["id"]))
        db.execute("INSERT INTO snapshots VALUES (?,?,?) ON CONFLICT(day) DO UPDATE SET updated_at=excluded.updated_at,game_count=excluded.game_count",(day,dt.datetime.now(dt.timezone.utc).isoformat(),len(games["data"])))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--date",default=dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat())
    p.add_argument("--db",default="nba_agenda.db")
    a=p.parse_args()
    day=dt.date.fromisoformat(a.date).isoformat()
    teams=catalog("teams",{"per_page":100})
    players=catalog("players",{"per_page":100},max_pages=100)
    games=catalog("games",{"dates[]":[day],"per_page":100})
    if not teams["data"] or not players["data"]: raise ValueError("Empty catalog")
    with sqlite3.connect(a.db) as db:
        save(db,day,teams,players,games)
    print(json.dumps({"date":day,"teams":len(teams["data"]),"players":len(players["data"]),"games":len(games["data"])}))

if __name__=="__main__": main()
