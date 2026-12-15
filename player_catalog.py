import unicodedata

def key(s):
    return "".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c)).strip()

def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS player_catalog(
    sport TEXT, provider TEXT, player_id TEXT, name TEXT NOT NULL,
    search_name TEXT NOT NULL, PRIMARY KEY(sport,provider,player_id))""")

def save_players(db,sport,provider,players):
    init(db)
    with db:
        for p in players:
            name=p["name"].strip()
            if not name: raise ValueError("Empty name")
            db.execute("INSERT OR REPLACE INTO player_catalog VALUES(?,?,?,?,?)",
                (sport,provider,str(p["id"]),name,key(name)))

def search(db,sport,query,provider="sdhq",limit=20):
    init(db)
    q=key(query)
    if len(q)<2: return []
    return [{"id":i,"name":n,"provider":provider} for i,n in db.execute(
        "SELECT player_id,name FROM player_catalog WHERE sport=? AND provider=? AND instr(search_name,?)>0 ORDER BY name LIMIT ?",
        (sport,provider,q,min(max(limit,1),50)))]
