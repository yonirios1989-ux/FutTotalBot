from collections import defaultdict
from period_reconcile import reconcile

def normalize_game(plays, boxes):
    # Inputs are one completed game, exported from HoopR; no inferred zero participation.
    games={str(r["game_id"]) for r in plays+boxes}
    if len(games)!=1: raise ValueError("Expected one game")
    game=games.pop()
    periods={int(r["period_number"]) for r in plays}
    if not periods or periods!=set(range(1,max(periods)+1)) or max(periods)<4:
        raise ValueError("Missing periods")
    complete={(game,int(r["period_number"])) for r in plays if r["type_text"]=="End Period"}
    if complete!={(game,q) for q in periods}: raise ValueError("Missing end markers")
    totals={}
    for r in boxes:
        if r["did_not_play"] is True: continue
        if r["did_not_play"] is not False: raise ValueError("Unknown participation")
        p=str(r["athlete_id"])
        if (game,p) in totals: raise ValueError("Duplicate box row")
        totals[game,p]={k:int(r[v]) for k,v in (("PTS","points"),("FG3M","three_point_field_goals_made"),("FTM","free_throws_made"))}
    events=[]; participants=set()
    for r in plays:
        q=int(r["period_number"])
        for field in ("shooter_player_id","assist_player_id","block_player_id","steal_player_id","rebound_player_id","sub_in_player_id","sub_out_player_id"):
            p=str(r.get(field))
            if (game,p) in totals: participants.add((game,q,p))
        if r["scoring_play"] is not True: continue
        p=str(r["shooter_player_id"])
        value=int(r["score_value"])
        if value not in (1,2,3) or (game,p) not in totals: raise ValueError("Unmapped scoring event")
        participants.add((game,q,p))
        events.append({"game_id":game,"period":q,"player_id":p,"event_id":str(r["id"]),"kind":{1:"made_ft",2:"made_2",3:"made_3"}[value]})
    result=reconcile(events,participants,complete,totals,{game:sorted(periods)})
    return result
