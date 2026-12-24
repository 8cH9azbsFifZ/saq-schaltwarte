# SAQ Grimeton Schaltwarte

Gerenderte Bedientafeln des Längstwellensenders SAQ Grimeton (17,2 kHz) im Browser. Zeiger, Lampen und Relais laufen in einer Simulation oder folgen Werten, die per API kommen. Ein Klick auf jedes Element erklärt, was es zeigt, was es bewirkt und wie es funktioniert.

Privater Prototyp, kein offizielles Angebot der Station oder des Vereins Alexander.

## Starten

```sh
python3 server.py
```

Dann <http://localhost:8017> öffnen. Es wird nur Python 3 gebraucht, keine weiteren Pakete.

## Werte senden

```sh
curl -X PATCH http://localhost:8017/api/v1/values \
  -H "Content-Type: application/json" \
  -d '{"ia": 63.5, "key": 1}'
```

| Aufruf | Zweck |
|---|---|
| `GET /api/v1/values` | letzter Stand |
| `PATCH /api/v1/values` | einzelne Werte ändern |
| `GET /api/v1/stream` | Live-Strom (Server-Sent Events) |
| `GET /api/v1/tags` | alle Namen und Bereiche |

Im Netz betreiben:

```sh
SAQ_TOKEN=geheim python3 server.py --host 0.0.0.0
```

Schreibende Aufrufe brauchen dann `-H "Authorization: Bearer geheim"`. Ohne Token nimmt der Server Werte nur vom eigenen Rechner an. Für das offene Internet gehört ein HTTPS-Proxy davor. Der Knopf „Wert senden“ auf der Seite schickt kein Token mit und funktioniert deshalb nur ohne `SAQ_TOKEN`.

Der Server zeigt nur an. Er kann in der Station nichts schalten.

## GitHub Pages

Die Seite liegt in `docs/`. Unter **Settings → Pages** den Branch `main` und den Ordner `/docs` wählen. Auf Pages läuft nur die Simulation, weil es dort keinen Server für die API gibt.

## Aufbau

| Pfad | Inhalt |
|---|---|
| `docs/index.html` | Oberfläche |
| `docs/texte.js` | Erklärungen zu jedem Element |
| `docs/sim.js` | Modell der Station |
| `docs/geo.js`, `docs/tags.json`, `docs/img/` | erzeugt, nicht von Hand ändern |
| `server.py` | Anzeigeserver mit API |
| `build/spec.py` | Instrumente, Skalen, Anordnung |
| `build/scene.py` | 3D-Modelle und Licht |

## Prüfen

```sh
npm test
```

## Bilder neu rendern

```sh
npm install
pip install -r build/requirements.txt
playwright install chromium
build/all.sh
```

`bpy` ist Blender als Python-Paket und braucht die passende Python-Version (Blender 5.3 lief hier mit Python 3.13).

## Was belegt ist

Funktionen und viele Kennwerte stammen aus Veröffentlichungen des Vereins Alexander. Anordnung und Aussehen der Tafeln, einige Skalen und die schwedischen Schilder sind nachempfunden. In `docs/texte.js` steht `q:1` für belegt und `q:0` für angenommen.

- [Der Alexanderson-Sender](https://alexander.n.se/en/the-radio-station-saq-grimeton/the-alexanderson-transmitter/)
- [Technikantworten im SAQ-Forum](https://alexander.n.se/SAQ-Forum/users/alexander/replies/?lang=en)
- [Beschreibung der 200-kW-Maschine, 1920](https://earlyradiohistory.us/1920alt.htm)
