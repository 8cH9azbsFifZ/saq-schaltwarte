#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Kleiner Anzeigeserver für die SAQ-Schaltwarte. Nur Python-Standardbibliothek.

Start:            python3 server.py            (http://localhost:8017)
Im Netz:          SAQ_TOKEN=geheim python3 server.py --host 0.0.0.0
GET   /api/v1/values   letzter Stand
PATCH /api/v1/values   einzelne Werte ändern, z. B. {"ia": 63.5, "key": 1}
GET   /api/v1/stream   Live-Strom (Server-Sent Events)
GET   /api/v1/tags     alle Namen und Bereiche

Der Server zeigt nur an. Er hat keinen Weg zurück zur Anlage.
"""
import argparse, hmac, json, math, os, queue, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")
TAGS = json.load(open(os.path.join(HIER, "tags.json"), encoding="utf-8"))
BEREICH = {m["id"]: (m["min"], m["max"]) for m in TAGS["meters"]}
ERLAUBT = set(BEREICH) | set(TAGS["switches"]) | set(TAGS["wheels"]) | set(TAGS["extra"])
TOKEN = os.environ.get("SAQ_TOKEN", "")
stand, hoerer, sperre = {}, set(), threading.Lock()


def pruefe(daten):
    if not isinstance(daten, dict) or not daten:
        raise ValueError("JSON-Objekt mit mindestens einem Wert erwartet")
    out = {}
    for k, v in daten.items():
        if k not in ERLAUBT:
            raise ValueError(f"unbekannter Name: {k}")
        if isinstance(v, bool):
            v = int(v)
        if not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError(f"{k}: Zahl erwartet")
        out[k] = v
    return out


class H(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def __init__(self, *a, **k):
        super().__init__(*a, directory=HIER, **k)

    def log_message(self, *a):
        pass

    def antwort(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/api/v1/values":
            with sperre:
                return self.antwort(200, {"values": dict(stand)})
        if p == "/api/v1/tags":
            return self.antwort(200, TAGS)
        if p == "/api/v1/stream":
            return self.strom()
        super().do_GET()

    def strom(self):
        q = queue.Queue(maxsize=200)
        with sperre:
            q.put(dict(stand))
            hoerer.add(q)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        try:
            while True:
                try:
                    self.wfile.write(f"data: {json.dumps(q.get(timeout=15))}\n\n".encode())
                except queue.Empty:
                    self.wfile.write(b": lebt\n\n")
                self.wfile.flush()
        except OSError:
            pass
        finally:
            with sperre:
                hoerer.discard(q)

    def do_PATCH(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 65536:
            self.close_connection = True
            return self.antwort(413, {"fehler": "zu groß"})
        roh = self.rfile.read(n)
        if self.path.split("?")[0] != "/api/v1/values":
            return self.antwort(404, {"fehler": "nicht gefunden"})
        if TOKEN:
            if not hmac.compare_digest(self.headers.get("Authorization", "").encode(), f"Bearer {TOKEN}".encode()):
                return self.antwort(401, {"fehler": "Token fehlt oder ist falsch"})
        elif self.client_address[0] not in ("127.0.0.1", "::1"):
            return self.antwort(403, {"fehler": "Schreiben von außen nur mit SAQ_TOKEN"})
        if "application/json" not in self.headers.get("Content-Type", ""):
            return self.antwort(415, {"fehler": "Content-Type application/json erwartet"})
        try:
            neu = pruefe(json.loads(roh))
        except ValueError as e:
            return self.antwort(400, {"fehler": str(e)})
        with sperre:
            stand.update(neu)
            for q in list(hoerer):
                try:
                    q.put_nowait(neu)
                except queue.Full:
                    hoerer.discard(q)
        self.antwort(200, {"ok": True, "values": neu})


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--host", default="127.0.0.1")
    a.add_argument("--port", type=int, default=8017)
    a = a.parse_args()
    s = ThreadingHTTPServer((a.host, a.port), H)
    s.daemon_threads = True
    print(f"SAQ-Schaltwarte: http://{a.host}:{a.port}", flush=True)
    s.serve_forever()
