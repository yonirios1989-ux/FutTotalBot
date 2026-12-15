import math
from stats_report import report

def screen(db,markets,cutoff):
    accepted=[]; rejected=[]
    for m in markets:
        try:
            odds=float(m["odds"])
            if not math.isfinite(odds) or odds<=1: raise ValueError("Invalid odds")
            r=report(db,m["sport"],str(m["player"]),m["fields"],float(m["line"]),m["side"],cutoff)
            w=r["windows"]
            recent=w.get("10",w.get(10))
            longer=w.get("20",w.get(20))
            if recent["valid"]<10 or longer["valid"]<20 or recent["missing"] or longer["missing"]:
                raise ValueError("Insufficient complete history")
            if recent["frequency"] is None or longer["frequency"] is None: raise ValueError("No settled observations")
            accepted.append({"market":m,"frequency10":recent["frequency"],"frequency20":longer["frequency"],"break_even":1/odds,"warning":"Descriptive screening only; not estimated probability or betting advice"})
        except (ValueError,KeyError,TypeError) as e:
            rejected.append({"market":m,"reason":str(e)})
    accepted.sort(key=lambda x:min(x["frequency10"],x["frequency20"]),reverse=True)
    return {"observations":accepted,"excluded":rejected}
