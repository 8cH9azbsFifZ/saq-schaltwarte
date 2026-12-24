# Quellen und Rechte

Zuletzt mit den Quellen abgeglichen am 24. Dezember 2026.

## Quellen

1. Verein Alexander: [The Alexanderson transmitter](https://alexander.n.se/en/the-radio-station-saq-grimeton/the-alexanderson-transmitter/)
2. Verein Alexander: [Technikantworten von AlexanderSAQ im SAQ-Forum](https://alexander.n.se/SAQ-Forum/users/alexander/replies/?lang=en)
3. E. F. W. Alexanderson: [Transoceanic Radio Communication](https://earlyradiohistory.us/1920alt.htm), General Electric Review, Oktober 1920. Beschreibt die 200-kW-Maschine in New Brunswick (USA), nicht die in Grimeton.

## Belegt

| Angabe | Quelle |
|---|---|
| Motor 500 PS, zweiphasig, 2200 V, 711,3 U/min; Läufer dreiphasig über Schleifringe | 1 |
| Generator 2115 U/min, Scheibe 1,6 m, 488 Nuten mit Messing, Luftspalt unter 1 mm | 1 |
| 64 Wicklungen mit je 100 V und 30 A | 1, 2, 3 |
| Sendeleistung heute etwa 80 kW, Maschinensatz etwa 50 t | 1, 2 |
| Zwei Flüssigkeitswiderstände und ein Reservetank, Wasser mit Natriumkarbonat | 1, 2 |
| Zwei Transformatoren, 2000 V; Zusatzwicklung 250 V, 12 A | 2 |
| Magnetverstärker mit zwei Transduktoren, 250 V und 30 A | 2 |
| Drehzahlregler mit Schwingkreis und vier Transduktoren, üblich ±10 Hz | 2 |
| Gleichstromnetze 125, 250 und 500 V | 2 |
| Schütze „3 + 1“: drei für die Kompensation, eines für die Drehzahlregelung | 2 |
| Fernleitung aus Göteborg, 48 V und 30 mA mit Umpolung | 2 |
| Antennenstrom: Skala bis 200 A, logarithmisch, Ziel 65 A | 2 |
| Antenne etwa 47 nF, sechs Abstimmspulen mit je etwa 0,01 H | 2 |
| Getriebe 2,97 : 1, Volllast 100 A bei 2000 V, Ölkühlung des Magnetverstärkers | 3 |

Die Quellen nennen für den Motor auch 600 PS und 2300 V (Forum). Verwendet sind die Werte der Beschreibung des Senders.

## Angenommen

Anordnung und Aussehen der Tafeln, die schwedischen Schilder, die Farben der Lampen, die Kondensatorbänke, viele Skalen sowie Öl- und Wasserdruck, Temperaturen und Feldstrom. In der Oberfläche steht das bei jedem Element, in `docs/texte.js` als `q:0`.

## Rechte

- **Texte:** Aus den Quellen stammen nur Tatsachen und Messwerte. Die Erklärungen sind selbst formuliert. Texte, Fotos und Zeichnungen der Quellen sind nicht enthalten und bleiben bei ihren Rechteinhabern; sie stehen **nicht** unter den Lizenzen dieses Repos.
- **Bilder:** Alle Bilder sind mit den Skripten in `build/` aus eigenen 3D-Modellen gerendert. Es sind keine Fotos und keine fremden Texturen, Modelle oder Logos enthalten.
- **Namen:** „SAQ“, „Grimeton“, „Alexander“ und „UNESCO“ dienen nur dazu, den nachgebildeten Sender und seine Betreiber zu benennen. Die Lizenzen dieses Repos geben keine Rechte an diesen Namen.
- **Schrift:** Sofia Sans, SIL Open Font License 1.1, Lizenztext in [`docs/fonts/OFL.txt`](../docs/fonts/OFL.txt).
- **Werkzeuge:** Blender (`bpy`), Playwright und Pillow werden nur zum Rendern gebraucht und nicht mitgeliefert. Die GPL des Codes passt zur GPL von Blender.

Rechteinhaber, die etwas beanstanden, können ein [Issue](https://github.com/8cH9azbsFifZ/saq-schaltwarte/issues) anlegen.
