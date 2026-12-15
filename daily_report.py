import argparse,datetime,json,os,urllib.request
from sdhq_store import connect
from opportunity_scan import screen

def format_report(result,day):
    lines=["PRO STATS | "+day,"Informe descriptivo simulado; no probabilidades futuras."]
    for x in result["observations"][:3]:
        m=x["market"]
        lines.append(f'{m["sport"]} | ID {m["player"]} | {"+".join(m["fields"])} {m["side"]} {m["line"]}: L10 {x["frequency10"]:.0%}, L20 {x["frequency20"]:.0%}; equilibrio {x["break_even"]:.0%}')
    if not result["observations"]: lines.append("Sin mercados con historial suficiente.")
    lines.append(f'Analizados: {len(result["observations"])} | Excluidos: {len(result["excluded"])}')
    return "\n".join(lines)

def send_telegram(message):
    token=os.environ["TELEGRAM_TOKEN"]
    chat=os.environ["TELEGRAM_CHAT_ID"]
    req=urllib.request.Request("https://api.telegram.org/bot"+token+"/sendMessage",data=json.dumps({"chat_id":chat,"text":message}).encode(),headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=20) as r:
            if not json.load(r).get("ok"): raise RuntimeError("Telegram rejected message")
    except Exception:
        raise RuntimeError("Telegram delivery failed") from None

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",default="sdhq.db")
    p.add_argument("--markets",required=True)
    p.add_argument("--date",required=True)
    p.add_argument("--telegram",action="store_true")
    a=p.parse_args()
    day=datetime.date.fromisoformat(a.date).isoformat()
    with open(a.markets,encoding="utf-8") as f: markets=json.load(f)
    if not isinstance(markets,list): p.error("Expected market list")
    db=connect(a.db)
    try: message=format_report(screen(db,markets,day),day)
    finally: db.close()
    print(message)
    if a.telegram: send_telegram(message)
if __name__=="__main__": main()
