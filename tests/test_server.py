# SPDX-License-Identifier: GPL-3.0-or-later
"""Startet den Server und prüft Lesen, Schreiben, Ablehnung, Token und Live-Strom."""
import json, os, subprocess, sys, time, urllib.error, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ruf(port, pfad, daten=None, token=None):
    k = {"Content-Type": "application/json"}
    if token:
        k["Authorization"] = "Bearer " + token
    r = urllib.request.Request(f"http://127.0.0.1:{port}/{pfad}", None if daten is None else json.dumps(daten).encode(), k, method="GET" if daten is None else "PATCH")
    try:
        with urllib.request.urlopen(r, timeout=5) as a:
            return a.status, a.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def start(port, token=""):
    p = subprocess.Popen([sys.executable, os.path.join(ROOT, "server.py"), "--port", str(port)], env={**os.environ, "SAQ_TOKEN": token}, stdout=subprocess.DEVNULL)
    for _ in range(50):
        try:
            ruf(port, "api/v1/values")
            return p
        except OSError:
            time.sleep(0.1)
    raise SystemExit("Server startet nicht")


p = start(8918)
try:
    assert ruf(8918, "")[0] == 200
    assert ruf(8918, "server.py")[0] == 404
    assert ruf(8918, "api/v1/values", {"ia": 63.5})[0] == 200
    assert json.loads(ruf(8918, "api/v1/values")[1])["values"] == {"ia": 63.5}
    assert ruf(8918, "api/v1/values", {"gibtsnicht": 1})[0] == 400
    with urllib.request.urlopen("http://127.0.0.1:8918/api/v1/stream", timeout=5) as s:
        assert json.loads(s.readline()[6:]) == {"ia": 63.5}
finally:
    p.terminate()
p = start(8919, "geheim")
try:
    assert ruf(8919, "api/v1/values", {"ia": 1})[0] == 401
    assert ruf(8919, "api/v1/values", {"ia": 1}, "geheim")[0] == 200
finally:
    p.terminate()
print("Server in Ordnung")
