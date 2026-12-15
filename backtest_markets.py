import datetime as dt
from opportunity_scan import screen

def evaluate(db,records):
    results=[]; excluded=[]; seen=set()
    for r in sorted(records,key=lambda x:x["date"]):
        day=dt.date.fromisoformat(r["date"]).isoformat()
        m=r["market"]
        key=(day,m["sport"],str(m["player"]),tuple(m["fields"]),m["line"],m["side"])
        if key in seen: raise ValueError("Duplicate observation")
        seen.add(key)
        scan=screen(db,[m],day)
        if not scan["observations"]:
            excluded.extend(scan["excluded"]); continue
        # Outcome must be supplied independently; never used for screening.
        actual=float(r["actual"])
        import math
        if not math.isfinite(actual) or actual<0: raise ValueError("Invalid outcome")
        line=float(m["line"]); odds=float(m["odds"])
        result="void" if actual==line else "win" if (actual>line if m["side"]=="over" else actual<line) else "loss"
        results.append({"date":day,"market":m,"result":result,"profit":0 if result=="void" else odds-1 if result=="win" else -1})
    profit=sum(r["profit"] for r in results)
    return {"results":results,"excluded":excluded,"profit_units":profit,"roi":profit/len(results) if results else None,"warning":"Retrospective evaluation of supplied records; requires independently archived pregame odds and unbiased market coverage."}
