from history_windows import windows

def opponent_context(rows,fields,line,opponent,side="over",cutoff=None):
    if not opponent.strip(): raise ValueError("Opponent required")
    target=opponent.strip().casefold()
    matching=[r for r in rows if isinstance(r.get("opponent"),str) and r["opponent"].strip().casefold()==target]
    return {"opponent":opponent,"overall":windows(rows,fields,line,side,cutoff),
            "head_to_head":windows(matching,fields,line,side,cutoff),
            "warning":"Player history against opponent only; not opponent-wide defensive statistics."}
