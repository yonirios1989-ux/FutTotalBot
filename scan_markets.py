import argparse,json,datetime
from sdhq_store import connect
from opportunity_scan import screen
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",default="sdhq.db")
    p.add_argument("--markets",required=True)
    p.add_argument("--cutoff",required=True)
    a=p.parse_args()
    datetime.date.fromisoformat(a.cutoff)
    with open(a.markets,encoding="utf-8") as f: markets=json.load(f)
    if not isinstance(markets,list): p.error("Expected a list of markets")
    db=connect(a.db)
    try: print(json.dumps(screen(db,markets,a.cutoff),ensure_ascii=False,allow_nan=False,indent=2))
    finally: db.close()
if __name__=="__main__": main()
