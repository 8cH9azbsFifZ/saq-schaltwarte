# Changelog

## 2.1.0 – 2026-12-24

- Demo: one button starts the station and sends a real SAQ telegram of 2026 (UN Day, 24 October) at 15 words per minute; the antenna page can send it too
- Punched tape under the picture: the Morse characters run through the reading head of the sender, with the letters underneath
- Meters are easier to read: matt ivory dials with bold black scales and larger figures; less glare on the glass
- English plates: a button switches the plates in the picture from Swedish to English; Swedish, as on the real switchboard, stays the default
- Faster start: the page shows a small image first and fetches the sharp one only when the screen needs it; switches and lamps load when they are first used. A desktop now transfers about 560 KB instead of 850 KB to open the control room, the antenna page 300 KB instead of 800 KB
- Morse keyer knows `!` and the end-of-work sign

## 2.0.0 – 2026-12-24

Rebuilt to be close to the real station.

- New 3D models after photographs of Grimeton: switchboard with its three rows of panels, machine hall with alternator, gear, motor and liquid rheostats, antenna field with six towers
- Images rendered in 8K with Cycles; the page loads 4K and fetches the 8K tiles when zooming
- Simulation follows the documented start-up: interlocks, alarm bell, run-up on the liquid rheostat, 500 V excitation, automatic regulation, compensation, variometer; real-time with time-lapse
- Cold start in 18 steps instead of 13, with the readings the operators quote
- Sound of the machine, alarm bell and sidetone
- New antenna page: waves leave the antenna in the rhythm of the key; to-scale view across the Atlantic
- Interface in copper, brass, ivory plates and cloth cable; adapts to desktop, tablet and phone
- BREAKING: the views and the names of the readings in the API changed; `GET /api/v1/tags` lists the new ones

## 1.1.0 – 2026-12-24

- Page, controls, explanations, API messages and documentation are now in English
- API errors use the key `error` instead of `fehler`

## 1.0.0 – 2026-12-24

First public version.

- Licences: code GPL-3.0-or-later, images and texts CC BY-SA 4.0
- Typeface Sofia Sans is part of the repository; the page no longer loads anything from Google
- The page is marked as an unofficial simulation and links to the Alexander association, the transmissions and World Heritage Grimeton
- Fourth contactor: function added, based on an answer in the SAQ forum
- Capacitor banks: number marked as assumed, because the sources do not mention it
- Line relay: note on the spring-loaded relay in use today
- Documentation in `doku/`
