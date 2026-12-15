import argparse,json,math
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
import datetime as dt
from sdhq_store import connect,load
from stats_report import report
from player_catalog import search
from rival_context import opponent_context
from paper_tracker import summary
from period_calendar_store import report_saved

def handler(db_path):
    class Handler(BaseHTTPRequestHandler):
        def send(self,status,body,kind):
            self.send_response(status)
            self.send_header("Content-Type",kind)
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Referrer-Policy","no-referrer")
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, format, *args):
            # Query strings contain player selections; avoid retaining them in logs.
            pass
        def do_GET(self):
            # Reject DNS rebinding and cross-origin browser requests to the local service.
            host=self.headers.get("Host","")
            port=self.server.server_port
            if host not in (f"127.0.0.1:{port}",f"localhost:{port}") or self.headers.get("Sec-Fetch-Site") == "cross-site":
                return self.send(403,b"Forbidden","text/plain")
            u=urlsplit(self.path)
            if u.path=="/":
                return self.send(200,Path(__file__).with_name("pro_stats.html").read_bytes(),"text/html; charset=utf-8")
            if u.path not in ("/api/report","/api/players","/api/paper"): return self.send(404,b"Not found","text/plain")
            db=None
            try:
                q=parse_qs(u.query,max_num_fields=12)
                if any(len(v)!=1 or len(v[0])>256 for v in q.values()): raise ValueError("Invalid query")
                db=connect(db_path)
                if u.path=="/api/paper": data=summary(db)
                else:
                    sport=q["sport"][0]
                    if sport not in ("nba","soccer"): raise ValueError("Invalid sport")
                    if u.path=="/api/players":
                        period=q.get("period",[""])[0]
                        if period and (sport!="nba" or period not in ("1","2","3","4")): raise ValueError("Invalid period")
                        data=search(db,sport,q.get("q",[""])[0],provider="hoopr" if period else "sdhq")
                    else:
                        player=q["player"][0]
                        fields=q["fields"][0].split(",")
                        line=float(q["line"][0])
                        side=q.get("side",["over"])[0]
                        if not math.isfinite(line) or line<0 or side not in ("over","under"): raise ValueError("Invalid line or side")
                        cutoff=dt.date.today().isoformat()
                        period=q.get("period",[""])[0]
                        if period:
                            if sport!="nba" or period not in ("1","2","3","4"):
                                raise ValueError("Invalid period")
                            data=report_saved(db,player,int(period),fields,line,side,cutoff)
                        else:
                            data=report(db,sport,player,fields,line,side,cutoff)
                        if not period and q.get("opponent"):
                            data["context"]=opponent_context(load(db,sport,player,cutoff),fields,line,q["opponent"][0],side,cutoff)
                self.send(200,json.dumps(data,allow_nan=False).encode(),"application/json")
            except (ValueError,KeyError):
                self.send(400,b'{"error":"Invalid market or parameters"}',"application/json")
            finally:
                if db is not None: db.close()
    return Handler

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--db",default="sdhq.db")
    p.add_argument("--port",type=int,default=8080)
    a=p.parse_args()
    ThreadingHTTPServer(("127.0.0.1",a.port),handler(a.db)).serve_forever()
