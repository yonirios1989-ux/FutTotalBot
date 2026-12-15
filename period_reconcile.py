from collections import defaultdict
from nba_periods import aggregate

def reconcile(events,participants,complete_periods,final_totals,expected_periods):
    rows=aggregate(events,participants,complete_periods)
    sums=defaultdict(lambda:{"PTS":0,"FG3M":0,"FTM":0})
    for r in rows:
        for field in ("PTS","FG3M","FTM"):
            sums[(r["game_id"],r["player_id"])][field]+=r[field]
    accepted=[]; rejected={}
    for game,periods in expected_periods.items():
        if not periods or not all((game,q) in complete_periods for q in periods):
            rejected[game]="Incomplete periods"; continue
        actual={p:v for (g,p),v in sums.items() if g==game}
        expected={p:v for (g,p),v in final_totals.items() if g==game}
        if not expected or actual!=expected:
            rejected[game]="Player totals mismatch"; continue
        if any(r["game_id"]==game and r["period"] not in periods for r in rows):
            rejected[game]="Unexpected period"; continue
        accepted.extend(r for r in rows if r["game_id"]==game)
    return {"rows":accepted,"rejected":rejected}
