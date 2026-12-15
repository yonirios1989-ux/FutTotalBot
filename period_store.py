from period_reconcile import reconcile

def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS nba_period_results(
    source TEXT NOT NULL, game TEXT NOT NULL, period INTEGER NOT NULL,
    player TEXT NOT NULL, pts INTEGER NOT NULL, fg3m INTEGER NOT NULL,
    ftm INTEGER NOT NULL, PRIMARY KEY(source,game,period,player))""")

def ingest(db,source,events,participants,complete_periods,final_totals,expected_periods):
    result=reconcile(events,participants,complete_periods,final_totals,expected_periods)
    init(db)
    with db:
        for game in expected_periods:
            db.execute("DELETE FROM nba_period_results WHERE source=? AND game=?",(source,game))
        for r in result["rows"]:
            db.execute("INSERT INTO nba_period_results VALUES(?,?,?,?,?,?,?)",
            (source,r["game_id"],r["period"],r["player_id"],r["PTS"],r["FG3M"],r["FTM"]))
    return {"stored":len(result["rows"]),"rejected":result["rejected"]}

def load(db,source,player,period):
    init(db)
    return [{"game_id":g,"PTS":p,"FG3M":t,"FTM":f} for g,p,t,f in db.execute(
    "SELECT game,pts,fg3m,ftm FROM nba_period_results WHERE source=? AND player=? AND period=? ORDER BY game",
    (source,player,period))]
