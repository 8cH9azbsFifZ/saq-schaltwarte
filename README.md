# SAQ Grimeton Control Room

An interactive browser simulation of the control room of the VLF transmitter **SAQ Grimeton** (17.2 kHz) in Sweden, an Alexanderson alternator from 1924 that still works. Start the transmitter, tune it and key it. Click any instrument to learn what it shows, what it does and how it works.

**[▶ Open the live demo](https://8ch9azbsfifz.github.io/saq-schaltwarte/)**

[![Control panel with meters, handwheels and switches](doku/kontrolltafel.jpg)](https://8ch9azbsfifz.github.io/saq-schaltwarte/)

> **Unofficial.** A private, non-commercial project. It is not an official offering of the Alexander association, the World Heritage Grimeton foundation or UNESCO, and is not endorsed by them. It shows no values from the station and cannot switch anything there.

## The original

The Alexander association keeps SAQ in working order. It normally transmits twice a year: on Alexanderson Day around the turn of June and July, and on the morning of 24 December.

- [Alexander association, the friends of SAQ Grimeton](https://alexander.n.se/en/)
- [Transmissions](https://alexander.n.se/en/the-radio-station-saq-grimeton/saq-transmissions/) and [how to listen to SAQ](https://alexander.n.se/en/the-radio-station-saq-grimeton/lyssna-pa-saq/)
- [Become a member and support the transmitter](https://alexander.n.se/en/member/)
- [Visit World Heritage Grimeton](https://grimeton.org/) and the [UNESCO listing](https://whc.unesco.org/en/list/1134)

## Features

- Five views: control panel, converters, relay corridor, HF corridor and machine hall
- Cold start in 13 steps, by hand or automatically
- Morse code with the key or as text, with optional sound
- Remote display: needles, lamps and relays follow values sent through a small API
- Every element says whether its function and value are documented or assumed
- No cookies, no third-party servers, no build step for the page

The labels on the panels are in Swedish. The “English names” button shows a translation.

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
| Code (`server.py`, `build/`, `tests/`, `docs/index.html`, `docs/sim.js`, generated data) | [GPL-3.0-or-later](LICENSE) |
| Images (`docs/img/`, `doku/*.jpg`), explanations (`docs/texte.js`) and documentation | [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt) |
| Typeface Sofia Sans (`docs/fonts/`) | [SIL OFL 1.1](docs/fonts/OFL.txt), © The Sofia Sans Project Authors |

Attribution: “SAQ Grimeton Control Room, 8cH9azbsFifZ, CC BY-SA 4.0” with a link to this repository.

Code, texts and images were created with the help of AI. Found a mistake, especially a technical one? Corrections with a source are welcome.
