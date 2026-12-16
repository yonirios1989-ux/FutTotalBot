import math,datetime as dt

def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS paper_picks(
    id TEXT PRIMARY KEY, created TEXT NOT NULL, sport TEXT NOT NULL,
    event TEXT NOT NULL, player TEXT NOT NULL, market TEXT NOT NULL,
    line REAL NOT NULL, side TEXT NOT NULL, odds REAL NOT NULL,
    stake REAL NOT NULL, result TEXT, profit REAL)""")

def record(db,id,sport,event,player,market,line,side,odds,stake=1):
    if side not in ("over","under") or not all(math.isfinite(x) for x in (line,odds,stake)) or odds<=1 or stake<=0 or line<0:
        raise ValueError("Invalid prediction")
    init(db)
    with db:
        db.execute("INSERT INTO paper_picks VALUES(?,?,?,?,?,?,?,?,?,?,NULL,NULL)",
        (id,dt.datetime.now(dt.timezone.utc).isoformat(),sport,event,player,market,line,side,odds,stake))

def settle(db,id,actual=None,void=False):
    init(db)
    with db:
        row=db.execute("SELECT line,side,odds,stake,result FROM paper_picks WHERE id=?",(id,)).fetchone()
        if not row or row[4] is not None: raise ValueError("Unknown or settled prediction")
        line,side,odds,stake,_=row
        if not void and (actual is None or not math.isfinite(actual) or actual<0): raise ValueError("Invalid result")
        result="void" if void or actual==line else "win" if (actual>line if side=="over" else actual<line) else "loss"
        profit=0 if result=="void" else stake*(odds-1) if result=="win" else -stake
        updated = db.execute("UPDATE paper_picks SET result=?,profit=? WHERE id=? AND result IS NULL",(result,profit,id))
        if updated.rowcount != 1:
            raise ValueError("Unknown or settled prediction")
    return result

def summary(db):
    init(db)
    rows=db.execute("SELECT result,stake,profit FROM paper_picks").fetchall()
    settled=[r for r in rows if r[0] is not None]
    risk=sum(r[1] for r in settled)
    profit=sum(r[2] for r in settled)
    return {"pending":len(rows)-len(settled),"wins":sum(r[0]=="win" for r in settled),"losses":sum(r[0]=="loss" for r in settled),"voids":sum(r[0]=="void" for r in settled),"profit_units":profit,"roi":profit/risk if risk else None}
