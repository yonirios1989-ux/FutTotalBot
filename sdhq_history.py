import datetime as dt
from sdhq_client import request

FIELDS={
"nba":{"PTS":"pts","REB":"reb","AST":"ast","FG3M":"tpm","FTM":"ftm","STL":"stl","BLK":"blk","TOV":"tov","PF":"pf"},
"soccer":{"shots":"shots","shots_on_target":"shots_on_target","fouls_committed":"fouls_committed","fouls_suffered":"fouls_suffered","yellow_cards":"yellow_cards"}
}

def normalize(sport, data, player_id):
    if str(data["player_id"]) != str(player_id): raise ValueError("Player mismatch")
    rows=[]
    seen=set()
    for g in data["games"]:
        gid=str(g["game_id"])
        if gid in seen: raise ValueError("Duplicate game")
        seen.add(gid)
        date=dt.date.fromisoformat(g["date" if sport=="nba" else "game_date"][:10]).isoformat()
        if g.get("did_not_play") is True: continue
        row={"Game_ID":gid,"GAME_DATE":date,"MIN":g.get("minutes"),"opponent":g.get("opponent"),"home":g.get("home")}
        row.update({k:g.get(v) for k,v in FIELDS[sport].items()})
        rows.append(row)
    return rows

def history(sport, player_id, season=None, limit=50):
    if not 1<=limit<=100: raise ValueError("Invalid limit")
    payload={"player_id":str(player_id),"limit":limit}
    if season is not None: payload["season"]=season
    result=request(sport,"get_player_games",payload)
    return {"rows":normalize(sport,result["data"],player_id),"next_offset":result["data"].get("next_offset"),"credits_used":result["credits_used"]}
