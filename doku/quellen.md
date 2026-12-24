# Sources and rights

Last checked against the sources on 24 December 2026.

## Sources

1. Alexander association: [The Alexanderson transmitter](https://alexander.n.se/en/the-radio-station-saq-grimeton/the-alexanderson-transmitter/)
2. Alexander association: [Technical answers by AlexanderSAQ in the SAQ forum](https://alexander.n.se/SAQ-Forum/users/alexander/replies/?lang=en)
3. E. F. W. Alexanderson: [Transoceanic Radio Communication](https://earlyradiohistory.us/1920alt.htm), General Electric Review, October 1920. Describes the 200 kW machine in New Brunswick (USA), not the one in Grimeton.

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

The forum also mentions 600 HP and 2300 V for the motor. This project uses the values from the description of the transmitter.

## Assumed

Layout and look of the panels, the Swedish labels, the lamp colours, the capacitor banks, many scales, as well as oil and water pressure, temperatures and field current. The user interface says so for each element; in `docs/texte.js` it is `q:0`.

## Rights

- **Texts:** only facts and figures were taken from the sources. The explanations are our own wording. Texts, photographs and drawings from the sources are not included and remain with their owners; they are **not** covered by the licences of this repository.
- **Images:** all images are rendered from our own 3D models with the scripts in `build/`. They contain no photographs and no third-party textures, models or logos.
- **Names:** “SAQ”, “Grimeton”, “Alexander” and “UNESCO” are only used to name the simulated transmitter and the organisations around it. The licences of this repository grant no rights to these names.
- **Typeface:** Sofia Sans, SIL Open Font License 1.1, licence text in [`docs/fonts/OFL.txt`](../docs/fonts/OFL.txt).
- **Tools:** Blender (`bpy`), Playwright and Pillow are only needed for rendering and are not included. The GPL of the code is compatible with the GPL of Blender.

Rights holders with concerns can open an [issue](https://github.com/8cH9azbsFifZ/saq-schaltwarte/issues).
