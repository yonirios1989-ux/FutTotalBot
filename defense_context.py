import math,statistics

def summarize_defense(games,opponent,metric,cutoff,limit=10):
    if not 1<=limit<=50: raise ValueError("Invalid window")
    selected=[g for g in games if g["defending_team"]==opponent and g["date"]<cutoff]
    ids=[g["game_id"] for g in selected]
    if len(ids)!=len(set(ids)): raise ValueError("Duplicate game")
    selected=sorted(selected,key=lambda g:g["date"],reverse=True)[:limit]
    values=[]
    for g in selected:
        if g.get("complete") is not True: continue
        v=g.get("allowed",{}).get(metric)
        if isinstance(v,(int,float)) and math.isfinite(v) and v>=0: values.append(v)
    return {"opponent":opponent,"metric":metric,"requested":limit,"available":len(selected),"valid":len(values),"missing":len(selected)-len(values),"mean_allowed":statistics.mean(values) if values else None,"values":values,"warning":"Team totals only; not individual matchup projections."}
