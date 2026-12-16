"""Yerel web sunucusu. Python 3.10+ ile çalışır."""
import json
import threading
import webbrowser
import os
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from core import ROOT,analyze,MODEL

PORT = int(os.getenv("RADAR_PORT","8765"))
ADDRESS = f"http://127.0.0.1:{PORT}"
FILES = {"/":("index.html","text/html"),"/ui.js":("ui.js","text/javascript"),
         "/style.css":("style.css","text/css")}

class Handler(BaseHTTPRequestHandler):
    def send(self,status,body,typ="application/json"):
        if not isinstance(body,bytes):
            body = json.dumps(body,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type",typ+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/examples":
            cases=json.loads((ROOT/"tests/cases.json").read_text(encoding="utf8"))
            return self.send(200,dict(model=MODEL,cases=[dict(name=c["name"],text=c["text"]) for c in cases]))
        if self.path in FILES:
            path,typ=FILES[self.path]
            return self.send(200,(ROOT/"web"/path).read_bytes(),typ)
        self.send(404,{})

    def do_POST(self):
        if self.path!="/analyze":
            return self.send(404,{})
        if self.headers.get("Origin",ADDRESS)!=ADDRESS or self.headers.get_content_type()!="application/json":
            return self.send(403,{"error":"Yalnızca yerel uygulamadan JSON kabul edilir."})
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0 < length <= 40000:
                raise ValueError("İstek boyutu uygun değil.")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data,dict):
                raise ValueError("JSON nesnesi gerekli.")
            self.send(200,analyze(data.get("text"),data.get("version")))
        except (ValueError,RuntimeError) as exc:
            self.send(422,{"error":str(exc)})

if __name__=="__main__":
    with ThreadingHTTPServer(("127.0.0.1",PORT),Handler) as server:
        print("Duyuru Radar •",ADDRESS,flush=True)
        if not os.getenv("RADAR_NO_BROWSER"):
            threading.Timer(.5,webbrowser.open,args=[ADDRESS]).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
