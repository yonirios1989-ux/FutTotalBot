import argparse,json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
import datetime as dt
from sdhq_store import connect
from stats_report import report

def handler(db_path):
    class Handler(BaseHTTPRequestHandler):
        def send(self,status,body,kind):
            self.send_response(status)
            self.send_header("Content-Type",kind)
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            u=urlsplit(self.path)
            if u.path=="/":
                return self.send(200,Path(__file__).with_name("pro_stats.html").read_bytes(),"text/html; charset=utf-8")
            if u.path!="/api/report": return self.send(404,b"Not found","text/plain")
            db=None
            try:
                q=parse_qs(u.query)
                db=connect(db_path)
                data=report(db,q["sport"][0],q["player"][0],q["fields"][0].split(","),float(q["line"][0]),q.get("side",["over"])[0],dt.date.today().isoformat())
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
