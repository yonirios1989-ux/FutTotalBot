"""Aggregate normalized scoring events; require verified participation and coverage.
Provider adapters must independently validate event semantics and completeness.
"""
from collections import defaultdict

def aggregate(events, participants, complete_periods):
    totals = defaultdict(lambda: {"PTS":0,"FG3M":0,"FTM":0})
    allowed = set(participants)
    complete = set(complete_periods)
    seen = {}
    for event in events:
        game, period, player = event["game_id"], event["period"], event["player_id"]
        key = (game, event["event_id"])
        if key in seen:
            if seen[key] != event:
                raise ValueError("Conflicting event")
            continue
        seen[key] = event
        if (game, period) not in complete:
            continue
        if event["kind"] not in ("made_2","made_3","made_ft"):
            raise ValueError("Unexpected normalized scoring event")
        if (game,period,player) not in allowed:
            raise ValueError("Scorer without verified participation")
        row = totals[(game,period,player)]
        row["PTS"] += {"made_2":2,"made_3":3,"made_ft":1}[event["kind"]]
        row["FG3M"] += int(event["kind"]=="made_3")
        row["FTM"] += int(event["kind"]=="made_ft")
    return [{"game_id":g,"period":q,"player_id":p,**totals[(g,q,p)]}
            for g,q,p in sorted(allowed) if (g,q) in complete]
