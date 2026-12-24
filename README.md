# SAQ Grimeton Control Room

An interactive browser simulation of the control room of the VLF transmitter **SAQ Grimeton** (17.2 kHz) in Sweden, an Alexanderson alternator from 1924 that still works. Start the machine the way the operators do, tune it and key it, then watch the Morse characters leave the antenna. Click any instrument to learn what it shows, what it does and how it works.

**[▶ Open the live demo](https://8ch9azbsfifz.github.io/saq-schaltwarte/)**

[![Control panel with meters, handwheels and switches](doku/kontrolltafel.jpg)](https://8ch9azbsfifz.github.io/saq-schaltwarte/)

[![The six antenna towers with the waves leaving them in the rhythm of the key](doku/antenne.jpg)](https://8ch9azbsfifz.github.io/saq-schaltwarte/antenna.html)

> **Unofficial.** A private, non-commercial project. It is not an official offering of the Alexander association, the World Heritage Grimeton foundation or UNESCO, and is not endorsed by them. It shows no values from the station and cannot switch anything there.

## The original

The Alexander association keeps SAQ in working order. It normally transmits twice a year: on Alexanderson Day around the turn of June and July, and on the morning of 24 December.

- [Alexander association, the friends of SAQ Grimeton](https://alexander.n.se/en/)
- [Transmissions](https://alexander.n.se/en/the-radio-station-saq-grimeton/saq-transmissions/) and [how to listen to SAQ](https://alexander.n.se/en/the-radio-station-saq-grimeton/lyssna-pa-saq/)
- [Become a member and support the transmitter](https://alexander.n.se/en/member/)
- [Visit World Heritage Grimeton](https://grimeton.org/) and the [UNESCO listing](https://whc.unesco.org/en/list/1134)

## Features

- Rendered in 8K from 3D models built after photographs of the station: switchboard, machine hall and antenna field. Zoom in until you can read the plates
- Views: overview, three groups of panels, the machine hall, and a separate antenna page
- Cold start in 18 steps that follow the real procedure, by hand or automatically, with the sound of the machine
- Morse code from the tape loop, as text or with the key
- Demo: one button starts the station and sends a real SAQ telegram of 2026, while the punched tape runs through the sender
- Antenna page: the waves leave the six towers in the rhythm of the key, and a to-scale view follows them across the Atlantic
- Plates in Swedish as on the real switchboard; one button turns them into English
- Works on desktop, tablet and phone; starts with a small image and sharpens it when the screen needs it
- Remote display: needles and lamps follow values sent through a small API
- Every element says whether its function and value are documented or assumed
- No cookies, no third-party servers, no build step for the page

The plates on the panels are in Swedish. “English plates” replaces them with English ones in the picture; the wording is our own translation. The “Names” button shows a short English name next to each element.

## Run it locally

```sh
git clone https://github.com/8cH9azbsFifZ/saq-schaltwarte.git
cd saq-schaltwarte
python3 server.py
```

Then open <http://localhost:8017>. You only need Python 3. To send a value:

```sh
curl -X PATCH http://localhost:8017/api/v1/values \
  -H "Content-Type: application/json" -d '{"ia": 63.5, "key": 1}'
```

The demo on GitHub Pages has no server. It runs the simulation, and “Send value” only affects your own window.

## Documentation

| File | Content |
|---|---|
| [doku/technik.md](doku/technik.md) | Structure, simulation model, API, running it on a network, rendering the images |
| [doku/quellen.md](doku/quellen.md) | Sources, what is documented and what is assumed, rights |
| [CHANGELOG.md](CHANGELOG.md) | Changes |

Tests: `npm test` (needs Node.js and Python 3, no packages). Comments in the code are mostly in German.

## Licence

| Part | Licence |
|---|---|
| Code (`server.py`, `build/`, `tests/`, `docs/*.html`, `docs/*.js`, `docs/stil.css`, generated data) | [GPL-3.0-or-later](LICENSE) |
| Images (`docs/img/`, `doku/*.jpg`), explanations (`docs/texte.js`) and documentation | [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt) |
| Typeface Sofia Sans (`docs/fonts/`) | [SIL OFL 1.1](docs/fonts/OFL.txt), © The Sofia Sans Project Authors |
| Text of the SAQ telegram (`docs/telegramm.js`) | A quotation, not covered by the licences above. It belongs to World Heritage Grimeton and the Alexander association; see [doku/quellen.md](doku/quellen.md) |

Attribution: “SAQ Grimeton Control Room, 8cH9azbsFifZ, CC BY-SA 4.0” with a link to this repository.

Code, texts and images were created with the help of AI. Found a mistake, especially a technical one? Corrections with a source are welcome.
