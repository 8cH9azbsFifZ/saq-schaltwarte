# Sources and rights

Last checked against the sources on 24 December 2026.

## Sources

1. Alexander association: [The Alexanderson transmitter](https://alexander.n.se/en/the-radio-station-saq-grimeton/the-alexanderson-transmitter/)
2. Alexander association: [Technical answers by AlexanderSAQ in the SAQ forum](https://alexander.n.se/SAQ-Forum/users/alexander/replies/?lang=en)
3. E. F. W. Alexanderson: [Transoceanic Radio Communication](https://earlyradiohistory.us/1920alt.htm), General Electric Review, October 1920. Describes the 200 kW machine in New Brunswick (USA), not the one in Grimeton.
4. Alexander association: live video of SAQ transmissions with spoken commentary on the start-up, for example the streams [fCdIiQundqg](https://www.youtube.com/watch?v=fCdIiQundqg), [J_cM10GTxXA](https://www.youtube.com/watch?v=J_cM10GTxXA) and [-xxFHA5lWbU](https://www.youtube.com/watch?v=-xxFHA5lWbU). The order of the start-up, its figures and the sound of the machine follow these recordings.
5. Photographs and two short films of the station on [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:Grimeton_VLF_transmitter), among them the series “Grimetons radiostation – KMB” of the Swedish National Heritage Board, “Varberg Radio Station 03, 04, 06”, “Bediening machinezender”, “Inductiemotor”, “Alexanderson Alternator” and “Grimeton machinezender opstarten”. They were used to look at, as a guide for modelling. No part of them is contained in this repository.
6. UNESCO World Heritage Centre: [Grimeton Radio Station, Varberg](https://whc.unesco.org/en/list/1134), description and nomination file. Antenna: six steel towers of 127 m in a straight line, 380 m apart.
7. Wikipedia: [Grimeton Radio Station](https://en.wikipedia.org/wiki/Grimeton_Radio_Station). Cross-arms of 46 m at the top of the towers, eight wires today, twelve originally.
8. Alexander association, SAQ forum: [Antenna conductor details](https://alexander.n.se/SAQ-Forum/topic/antenna-conductor-details/).
9. Robert Petersson, Alexander association: [Generating 200 kW of CW in 1920’s](https://indico.cern.ch/event/1651528/contributions/7236087/attachments/3340925/5987567/SAQ%20CWRF26_Grimeton.pdf), talk at CWRF26 in Lund. Schematic of the antenna with spans and down-leads.
10. Alexander association: [SAQ transmission on UN Day, 24 October 2026](https://alexander.n.se/two-transmissions-from-saq-on-alexanderson-day-2026-2/). Wording of the telegram that the demo sends; sent with a hand key at about 15 words per minute.

## Documented

| Fact | Source |
|---|---|
| Motor 500 HP, two-phase, 2200 V, 711.3 rpm; three-phase rotor with slip rings | 1 |
| Generator 2115 rpm, disc 1.6 m, 488 slots filled with brass, air gap below 1 mm | 1 |
| 64 windings with 100 V and 30 A each | 1, 2, 3 |
| Output today about 80 kW, machine set about 50 t | 1, 2 |
| Two liquid rheostats and a spare tank, water with sodium carbonate | 1, 2 |
| Two transformers, 2000 V; additional winding 250 V, 12 A | 2 |
| Magnetic amplifier with two transductors, 250 V and 30 A | 2 |
| Speed regulator with resonant circuit and four transductors, usually ±10 Hz | 2 |
| DC supplies of 125, 250 and 500 V | 2 |
| “3 + 1” contactors: three for compensation, one for speed control | 2 |
| Remote line from Gothenburg, 48 V and 30 mA with polarity reversal | 2 |
| Antenna current: scale up to 200 A, logarithmic, target 65 A | 2 |
| Antenna about 47 nF, six tuning coils of about 0.01 H each | 2 |
| Gear ratio 2.97 : 1, full load 100 A at 2000 V, oil cooling of the magnetic amplifier | 3 |
| Order of the start-up: main switch and alarm bell, cooling water at 30 psi or more, circulation pumps, auxiliary oil pump, main motor on the start rheostat | 4 |
| About 150 A and 1200 to 1300 V at the start, 75 to 80 A at about 600 rpm after three minutes; 500 V excitation raises the motor voltage to about 2000 V | 4 |
| Rough tuning to 17,190 to 17,200 Hz, then automatic regulation; air blower for the keying relays; compensation and variometer set with the key down | 4 |
| Tape loop “VVV VVV VVV de SAQ” before the message; antenna current 50 to 70 A | 2, 4 |
| Layout of the switchboard: three rows of black panels, panel letters, position and type of the meters, wording of the plates that can be read | 5 |
| Motor nameplate 500 HP, 2000 V, 110 A, 730 rpm | 5 |
| Six towers of 127 m, 380 m apart (1.9 km from the first to the last), cross-arms 46 m | 6, 7 |
| Top wires of phosphor bronze, rope of 7 × 2.5 mm, insulators 2.9 m, sag about 17 m | 8 |
| Down-leads: sloping top wires at the first and last tower, cages of six wires at towers 2 to 5; coils 2.7 m across and 1.8 m high | 8, 9 |
| Earth wires on wooden poles about 4 m high beside the antenna | 8 |

The forum also mentions 600 HP and 2300 V for the motor. This project uses the values from the description of the transmitter.

## Assumed

Plates that cannot be read on the photographs, several scales, the lamp colours, the position of some switches, the starter panel and the exact layout of the machine hall, the level glasses of the rheostat tanks, the oil and water gauges, the copper bars above the switchboard, and the landscape around the antenna. In the machine hall the set itself (alternator, gear, motor, couplings, the lettering on the bed frame) follows the photographs; the starter panel with its gauges and the bell, the look of the liquid rheostats, the run of the copper pipes and all dimensions are our own additions. At the antenna the foot width and bracing of the towers, the transmitter building and the exact position of the coils are estimated. The user interface says so for each element; in `docs/texte.js` it is `q:0`.

The simulation is a simplified model. Its figures are tuned to match the documented readings; how the real machine gets from one to the next is only approximated.

The antenna page shows the principle, not a field calculation: near the towers the waves are slowed and shortened so that dots and dashes can be told apart. The view across the Atlantic is to scale along the path (6024 km from Grimeton to Long Island, speed of light, 15 words per minute); height is exaggerated eight times and the strength of the signal is not to scale.

## Rights

- **Texts:** only facts and figures were taken from the sources. The explanations are our own wording. Texts, photographs and drawings from the sources are not included and remain with their owners; they are **not** covered by the licences of this repository.
- **Telegram:** the demo sends the telegram of UN Day, 24 October 2026, word for word, as a quotation with its source (`docs/telegramm.js`). The text belongs to World Heritage Grimeton and the Alexander association and is **not** covered by the licences of this repository. The telegram of 24 December 2026 had not been published when this version was made.
- **Images:** all images are rendered from our own 3D models with the scripts in `build/`. All materials are generated by the scripts. The images contain no photographs and no third-party textures, models or logos. Maker names appear only as plain lettering where the real machine carries them.
- **English plates:** the real switchboard is lettered in Swedish. The English plates are our own translations and exist only in this simulation.
- **Names:** “SAQ”, “Grimeton”, “Alexander” and “UNESCO” are only used to name the simulated transmitter and the organisations around it. The licences of this repository grant no rights to these names.
- **Typeface:** Sofia Sans, SIL Open Font License 1.1, licence text in [`docs/fonts/OFL.txt`](../docs/fonts/OFL.txt).
- **Tools:** Blender (`bpy`), Playwright and Pillow are only needed for rendering and are not included. The GPL of the code is compatible with the GPL of Blender.

Rights holders with concerns can open an [issue](https://github.com/8cH9azbsFifZ/saq-schaltwarte/issues).
