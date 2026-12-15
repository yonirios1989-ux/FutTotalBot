"""Report verified quarter statistics against an independent game calendar."""
from history_windows import windows

def report_period(db,source,player,period,calendar,fields,line,side,cutoff):
    if not isinstance(period,int) or period<1: raise ValueError("Invalid period")
    if not fields or len(set(fields))!=len(fields) or any(f not in ("PTS","FG3M","FTM") for f in fields):
        raise ValueError("Unsupported period metric")
    from period_store import load
    stored={str(r["game_id"]):r for r in load(db,source,player,period)}
    rows=[]
    for g in calendar:
        if g["GAME_DATE"]>=cutoff: continue
        # Calendar must independently identify games played by the player.
        if g.get("played") is not True: continue
        k=str(g["Game_ID"])
        r=stored.get(k)
        row={"Game_ID":k,"GAME_DATE":g["GAME_DATE"],"MIN":1 if r is not None else 0}
        if r is not None: row.update({f:r[f] for f in fields})
        rows.append(row)
    return {"source":source,"player":player,"period":period,"windows":windows(rows,fields,line,side,cutoff),
            "warning":"Missing quarter records are excluded, not counted as zero. Calendar must be independently verified."}
