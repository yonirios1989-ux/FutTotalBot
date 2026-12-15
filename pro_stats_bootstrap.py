import argparse
from sdhq_store import connect,refresh
from catalog_import import import_catalog

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",default="sdhq.db")
    p.add_argument("--sport",choices=["nba","soccer"],required=True)
    p.add_argument("--catalog",required=True)
    p.add_argument("--player",action="append",required=True)
    p.add_argument("--season",type=int)
    p.add_argument("--max-players",type=int,default=2)
    a=p.parse_args()
    if not 1<=a.max_players<=20 or len(set(a.player))>a.max_players:
        p.error("Player budget exceeded")
    db=connect(a.db)
    try:
        print("Catalog:",import_catalog(db,a.sport,"sdhq",a.catalog))
        for player in dict.fromkeys(a.player):
            print(player,refresh(db,a.sport,player,a.season,50))
    finally: db.close()
if __name__=="__main__": main()
