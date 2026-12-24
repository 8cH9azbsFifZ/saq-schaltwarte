# Technik

## Aufbau

| Pfad | Inhalt |
|---|---|
| `docs/index.html` | Oberfläche, reines HTML, CSS und JavaScript ohne Bibliotheken |
| `docs/texte.js` | Erklärungen zu jedem Element; `q:1` = belegt, `q:0` = angenommen |
| `docs/sim.js` | Modell der Station |
| `docs/fonts/` | Schrift Sofia Sans, lokal eingebunden |
| `docs/geo.js`, `docs/tags.json`, `docs/img/` | erzeugt von `build/`, nicht von Hand ändern |
| `server.py` | Anzeigeserver mit API, nur Python-Standardbibliothek |
| `build/spec.py` | Instrumente, Skalen und Anordnung |
| `build/scene.py` | 3D-Modelle und Licht |
| `tests/` | Prüfung von Simulation und Server |

Der Ordner `docs/` ist die fertige Webseite. GitHub Pages liefert ihn vom Branch `main` aus. Die Dokumentation liegt deshalb in `doku/`.

## Simulation

`step(dt, key)` in `docs/sim.js` rechnet aus den Schaltern und Handrädern (`S`) und der Morsetaste alle Messwerte (`V`). Es ist ein vereinfachtes Modell zum Verstehen, keine Berechnung der echten Maschine.

- **Frequenz:** Drehzahl × 488 Nuten ÷ 60. Bei 2115 U/min sind das rund 17,2 kHz.
- **Antrieb:** Das Drehmoment hängt vom Pegel im Flüssigkeitswiderstand 1 ab. Beim Tasten kommt Widerstand 2 dazu und gleicht die Last der Antenne aus.
- **Regler:** gleicht nur feine Abweichungen aus. Der Pegel muss grob stimmen.
- **Tastung:** In der Pause sperren 30 A Steuerstrom den Magnetverstärker, beim Zeichen fällt der Strom weg.
- **Verriegelung:** Der Motor startet nur mit Öldruck, Wasserdruck und niedrigem Pegel. Das ist eine Annahme.

Der Hochlauf dauert Sekunden statt Minuten.

## API

| Aufruf | Zweck |
|---|---|
| `GET /api/v1/values` | letzter Stand |
| `PATCH /api/v1/values` | einzelne Werte ändern, als JSON-Objekt |
| `GET /api/v1/stream` | Live-Strom (Server-Sent Events) |
| `GET /api/v1/tags` | alle Namen und Bereiche |

Antworten beim Schreiben: `200` übernommen, `400` unbekannter Name oder keine Zahl, `401` Token falsch, `403` Schreiben von außen ohne Token, `413` zu groß, `415` falscher Content-Type.

`key` steht für die Morsetaste. Kommt nur `key`, stellt die Anzeige die Relais passend dazu.

## Im Netz betreiben

```sh
SAQ_TOKEN=geheim python3 server.py --host 0.0.0.0
```

Schreibende Aufrufe brauchen dann `-H "Authorization: Bearer geheim"`. Ohne Token nimmt der Server Werte nur vom eigenen Rechner an. Lesen kann jeder, der den Server erreicht. Für das offene Internet gehört ein HTTPS-Proxy davor. Der Knopf „Wert senden“ schickt kein Token mit und funktioniert deshalb nur ohne `SAQ_TOKEN`.

Der Server zeigt nur an. Er hat keinen Weg zu einer Anlage.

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

`bpy` ist Blender als Python-Paket und braucht die passende Python-Version (Blender 5.3 lief mit Python 3.13). Der Lauf dauert auf zwei CPU-Kernen rund 40 Minuten.
