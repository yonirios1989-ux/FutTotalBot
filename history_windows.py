import math
import statistics

def windows(rows, fields, line, side="over", cutoff=None):
    if side not in ("over","under") or not math.isfinite(line) or not fields:
        raise ValueError("Invalid market")
    unique={}
    for r in rows:
        if cutoff and r["GAME_DATE"]>=cutoff: continue
        k=r["Game_ID"]
        if k in unique and unique[k]!=r: raise ValueError("Conflicting game")
        unique[k]=r
    ordered=sorted(unique.values(),key=lambda r:r["GAME_DATE"],reverse=True)
    result={}
    for n in (5,10,20,50):
        sample=ordered[:n]
        values=[]
        for r in sample:
            try:
                minutes=float(r["MIN"])
                v=[float(r[f]) for f in fields]
                if not math.isfinite(minutes) or minutes<=0 or any(not math.isfinite(x) or x<0 for x in v): continue
                values.append(sum(v))
            except (KeyError,TypeError,ValueError): continue
        pushes=sum(x==line for x in values)
        hits=sum(x>line if side=="over" else x<line for x in values)
        settled=len(values)-pushes
        result[n]={"available":len(sample),"valid":len(values),"missing":len(sample)-len(values),"hits":hits,"pushes":pushes,"frequency":hits/settled if settled else None,"mean":statistics.mean(values) if values else None,"values":values}
    return result
