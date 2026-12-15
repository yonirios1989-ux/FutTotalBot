import argparse,csv
from sdhq_store import connect
from player_catalog import save_players

def import_catalog(db,sport,provider,path):
    with open(path,encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not {"id","name"}<=set(reader.fieldnames or []):
            raise ValueError("CSV requires id,name columns")
        players={}
        for row in reader:
            pid=row["id"].strip()
            name=row["name"].strip()
            if not pid or not name: raise ValueError("Missing player identity")
            if pid in players and players[pid]!=name: raise ValueError("Conflicting player identity")
            players[pid]=name
    if not players: raise ValueError("Empty catalog")
    save_players(db,sport,provider,[{"id":i,"name":n} for i,n in players.items()])
    return len(players)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--db",default="sdhq.db")
    p.add_argument("--sport",choices=["nba","soccer"],required=True)
    p.add_argument("--provider",required=True)
    p.add_argument("--csv",required=True)
    a=p.parse_args()
    db=connect(a.db)
    try: print("Imported:",import_catalog(db,a.sport,a.provider,a.csv))
    finally: db.close()
