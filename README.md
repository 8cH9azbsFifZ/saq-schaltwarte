# SAQ Grimeton Schaltwarte

Interaktive Simulation der Schaltwarte des Längstwellensenders **SAQ Grimeton** (17,2 kHz) in Schweden, eines noch betriebsfähigen Alexanderson-Maschinensenders von 1924. Du kannst den Sender im Browser anfahren, abstimmen und tasten. Ein Klick auf jedes Instrument erklärt, was es zeigt, was es bewirkt und wie es funktioniert.

**[▶ Demo im Browser starten](https://8ch9azbsfifz.github.io/saq-schaltwarte/)**

[![Kontrolltafel mit Zeigerinstrumenten, Handrädern und Schaltern](doku/kontrolltafel.jpg)](https://8ch9azbsfifz.github.io/saq-schaltwarte/)

> **Inoffiziell.** Privates, nichtkommerzielles Projekt ohne Verbindung zum Verein Alexander, zur Stiftung Världsarvet Grimeton oder zur UNESCO. Es zeigt keine Werte aus der Station und kann dort nichts schalten.

**In English:** An unofficial, interactive browser simulation of the control room of the VLF transmitter SAQ Grimeton (17.2 kHz, Alexanderson alternator). Start it up, tune it, key it, and click any instrument for an explanation. The user interface is in German. For the real station, visit the [Alexander association](https://alexander.n.se/en/).

## Das Original

SAQ wird vom Verein Alexander betriebsfähig gehalten und sendet normalerweise zweimal im Jahr: am Alexandersontag um die Wende Juni/Juli und am Morgen des 24. Dezember.

- [Verein Alexander, Freunde von SAQ Grimeton](https://alexander.n.se/en/)
- [Sendungen](https://alexander.n.se/en/the-radio-station-saq-grimeton/saq-transmissions/) und [SAQ empfangen](https://alexander.n.se/en/the-radio-station-saq-grimeton/lyssna-pa-saq/)
- [Mitglied werden und den Sender unterstützen](https://alexander.n.se/en/member/)
- [Welterbe Grimeton besuchen](https://grimeton.org/) und [UNESCO-Eintrag](https://whc.unesco.org/en/list/1134)

## Was es kann

- Fünf Ansichten: Kontrolltafel, Umformer, Relaisgang, HF-Gang und Maschinenhalle
- Kaltstart in 13 Schritten, von Hand oder automatisch
- Morsen mit der Taste oder als Text, auf Wunsch mit Ton
- Fernanzeige: Zeiger, Lampen und Relais folgen Werten, die über eine kleine API kommen
- Zu jedem Element steht, ob Funktion und Wert belegt oder angenommen sind
- Keine Cookies, keine fremden Server, kein Build-Schritt für die Seite

## Lokal starten

```sh
git clone https://github.com/8cH9azbsFifZ/saq-schaltwarte.git
cd saq-schaltwarte
python3 server.py
```

Dann <http://localhost:8017> öffnen. Es wird nur Python 3 gebraucht. Einen Wert senden:

```sh
curl -X PATCH http://localhost:8017/api/v1/values \
  -H "Content-Type: application/json" -d '{"ia": 63.5, "key": 1}'
```

Die Demo auf GitHub Pages hat keinen Server. Dort läuft die Simulation, und „Wert senden“ wirkt nur im eigenen Fenster.

## Dokumentation

| Datei | Inhalt |
|---|---|
| [doku/technik.md](doku/technik.md) | Aufbau, Simulationsmodell, API, Betrieb im Netz, Bilder neu rendern |
| [doku/quellen.md](doku/quellen.md) | Quellen, was belegt und was angenommen ist, Rechte |
| [CHANGELOG.md](CHANGELOG.md) | Änderungen |

Tests: `npm test` (braucht Node.js und Python 3, keine Pakete).

## Lizenz

| Teil | Lizenz |
|---|---|
| Code (`server.py`, `build/`, `tests/`, `docs/index.html`, `docs/sim.js`, erzeugte Daten) | [GPL-3.0-or-later](LICENSE) |
| Bilder (`docs/img/`, `doku/*.jpg`), Erklärtexte (`docs/texte.js`) und Dokumentation | [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt) |
| Schrift Sofia Sans (`docs/fonts/`) | [SIL OFL 1.1](docs/fonts/OFL.txt), © The Sofia Sans Project Authors |

Namensnennung: „SAQ Grimeton Schaltwarte, 8cH9azbsFifZ, CC BY-SA 4.0“ mit Link auf dieses Repo.

Code, Texte und Bilder sind mit Unterstützung von KI entstanden. Fehler gefunden, besonders bei der Technik? Hinweise mit Quelle sind willkommen.
