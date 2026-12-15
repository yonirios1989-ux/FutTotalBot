import argparse,json,datetime as dt
from sdhq_store import connect,refresh,load
from history_windows import windows
from sdhq_history import FIELDS

def report(db,sport,player,fields,line,side,cutoff):
    allowed=set(FIELDS[sport])
    if not fields or not set(fields)<=allowed or len(set(fields))!=len(fields):
        raise ValueError("Unsupported metric")
    rows=load(db,sport,player,cutoff)
    return {"sport":sport,"player":str(player),"fields":fields,"line":line,"side":side,
            "cutoff":cutoff,"windows":windows(rows,fields,line,side,cutoff),
            "warning":"Descriptive frequencies only; not calibrated predictions."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",default="sdhq.db")
    p.add_argument("--sport",choices=["nba","soccer"],required=True)
    p.add_argument("--player",required=True)
    p.add_argument("--fields",nargs="+",required=True)
    p.add_argument("--line",type=float,required=True)
    p.add_argument("--side",choices=["over","under"],default="over")
    p.add_argument("--cutoff",default=dt.date.today().isoformat())
    p.add_argument("--refresh",action="store_true")
    p.add_argument("--season",type=int)
    a=p.parse_args()
    db=connect(a.db)
    try:
        if a.refresh: refresh(db,a.sport,a.player,a.season)
        print(json.dumps(report(db,a.sport,a.player,a.fields,a.line,a.side,a.cutoff),indent=2))
    finally: db.close()

if __name__=="__main__": main()
