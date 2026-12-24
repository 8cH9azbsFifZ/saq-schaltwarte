# SPDX-License-Identifier: GPL-3.0-or-later
"""Gemeinsame Beschreibung der Schalttafel: Felder, Instrumente, Skalen, Bedienelemente, Schilder.

Daraus entstehen die Texturen (tex.py), die 3D-Szene (wall.py) und die Daten für den Browser (pack.py).
Maße in Metern. x läuft an der Tafel entlang nach rechts, z nach oben, die Tafelvorderseite liegt bei y = 0.
Aufbau, Instrumententypen und die lesbaren Schilder folgen Fotos der Tafel in Grimeton (doku/quellen.md).
Was dort nicht lesbar ist, ist frei ergänzt und in docs/texte.js als Annahme gekennzeichnet.
"""
import math

# Tafelfelder mit den weißen Feldbuchstaben der echten Tafel: linke und rechte Kante
PAN = dict(K1=(0.0, .62), K2=(.62, 1.24), L=(1.24, 2.34), D=(2.34, 2.98), F=(2.98, 3.74), G=(3.74, 4.34),
           N=(4.34, 4.84), M=(4.84, 5.46), O=(5.46, 6.08))
LETTER = dict(K2='K', L='L', D='D', F='F', G='G', N='N', M='M', O='O')
Z0, ZB, ZM, ZT = .06, .88, 1.70, 2.64          # Sockel, Fugen zwischen den drei Reihen, Oberkante
XEND = 6.14

# Ansichten: Bildmitte x, unterer und oberer Bildrand z (16:9), Kameraabstand folgt daraus
VIEWS = dict(motor=dict(cx=1.50, z0=.98, z1=2.80), regler=dict(cx=3.28, z0=.98, z1=2.80), sender=dict(cx=4.60, z0=.98, z1=2.80))

# Rundinstrument von General Electric, um 1920: Maße als Vielfache des Gehäuseradius R
GE = dict(R=.118, depth=.082, pivot=.50, scale_r=.90, sweep=45.0, needle=.975,
          win_outer=(-.19, 1.0), win_inner=(-.62, .727), win_x=(.914, .527))
# Profilinstrumente: Thomson (groß) und "Direct Current" (klein). x0/x1: Skalenanfang und -ende im Fenster
EDGE = dict(big=dict(w=.31, h=.105, D=.10, win=.05), small=dict(w=.25, h=.088, D=.09, win=.042), x0=.10, x1=.90)
NICK = dict(R=.13, pivot=.42, scale_r=1.03, sweep=40.0, needle=1.0)      # vernickeltes Rundinstrument, Zeiger hängt
PLATE_MM_PER_PX = .145


def frac(m, v):
    """Zeigerstellung 0..1 für den Wert v."""
    if m.get('pts'):
        p = m['pts']
        if v <= p[0][0]:
            return p[0][1]
        for (a, fa), (b, fb) in zip(p, p[1:]):
            if v <= b:
                return fa + (fb - fa) * (v - a) / (b - a)
        return p[-1][1]
    a, b = m['min'], m['max']
    if m.get('law') == 'sq':
        return max(0.0, (v - a) / (b - a)) ** 2
    return (v - a) / (b - a)


def lin(a, b, step, fmt='{:g}'):
    n = round((b - a) / step)
    return [(a + i * step, fmt.format(a + i * step)) for i in range(n + 1)]


def sub(a, b, step, skip=()):
    n = round((b - a) / step)
    return [a + i * step for i in range(n + 1) if not any(abs(a + i * step - s) < 1e-9 for s in skip)]


meters, controls, deco = [], [], []
PLATES = {}                                     # (Zeilen) -> Stil


def P(*lines, st='ivory'):
    PLATES[tuple(lines)] = st
    return list(lines)


def M(id, x, z, unit, mn, mx, major, plate=None, kind='ge', **k):
    m = dict(id=id, x=x, z=z, unit=unit, min=mn, max=mx, major=major, plate=plate, kind=kind, **k)
    meters.append(m)
    return m


def C(id, kind, x, z, plate=None, **k):
    c = dict(id=id, kind=kind, x=x, z=z, plate=plate, **k)
    (controls if id else deco).append(c)
    return c


def X(k, **v):
    return v.get(k)


# ---------------------------------------------------------------- Instrumente
VOLT = dict(pts=[(0, 0), (1000, .09), (1500, .22), (2000, .41), (2500, .62), (3000, .82), (3500, 1)],
            major=[(0, '0'), (1000, '1000'), (1500, '1500'), (2000, '2000'), (2500, '2500'), (3000, '3000'), (3500, '3500')],
            minor=sub(1000, 3500, 100, (1000, 1500, 2000, 2500, 3000, 3500)))
P('THOMSON VOLTMETER', st='brass'); P('THOMSON AMMETER', st='brass'); P('GENERAL ELECTRIC COMPANY', st='brass')
P('DIRECT CURRENT', st='brass'); P('GENERAL ELECTRIC CO.', st='brass')


def E(id, x, z, mn, mx, step, plate, size='small', minor=None, top='DIRECT CURRENT', bottom='GENERAL ELECTRIC CO.', **k):
    return M(id, x, z, '', mn, mx, lin(mn, mx, step), plate, 'edge', size=size, top=[top], bottom=[bottom],
             minor=minor or sub(mn, mx, step / 5, sub(mn, mx, step)), **k)


# Feld K: Einspeisung 2300 V, zweiphasig
M('ul', .31, 2.495, '', 0, 3500, VOLT['major'], None, 'edge', size='big', pts=VOLT['pts'], minor=VOLT['minor'], top=['THOMSON VOLTMETER'], bottom=['GENERAL ELECTRIC COMPANY'], mark=2300)
E('il1', .31, 2.255, 0, 300, 50, P('LINJE', 'STRÖM FAS 1'), 'big', top='THOMSON AMMETER', bottom='GENERAL ELECTRIC COMPANY', plate_dz=.185)
E('il2', .93, 2.33, 0, 300, 50, P('LINJE', 'STRÖM FAS 2'), 'big', top='THOMSON AMMETER', bottom='GENERAL ELECTRIC COMPANY', plate_dz=.185)
# Feld L: zwei jüngere vernickelte Instrumente
M('uaux', 1.56, 2.40, 'V', 0, 600, lin(0, 600, 100), P('HJÄLPKRAFT', '440 VOLT'), 'nick', minor=sub(0, 600, 20, sub(0, 600, 100)), mark=440)
M('im', 2.02, 2.40, 'A', 0, 200, lin(0, 200, 50), P('HUVUDMOTOR', 'STRÖM'), 'nick', minor=sub(0, 200, 10, sub(0, 200, 50)))
# Feld D: Gleichstrom-Umformer
E('u125', 2.50, 2.525, 0, 150, 25, P('125 VOLT'), plate_dx=-.068, plate_dz=.135)
E('u250', 2.82, 2.525, 0, 300, 50, P('250 VOLT'), plate_dx=.068, plate_dz=.135, mark=250)
E('i250', 2.66, 2.335, 0, 60, 10, P('250 VOLT', 'STRÖM'), plate_dz=.19)
E('u500', 2.50, 2.145, 0, 750, 250, P('500 VOLT'), plate_dx=-.068, plate_dz=-.15, minor=sub(0, 750, 50, (0, 250, 500, 750)), mark=500)
E('i500', 2.82, 2.145, 0, 15, 5, P('500 VOLT', 'STRÖM'), plate_dx=.068, plate_dz=-.15)
# Feld N, M, O: Rundinstrumente von General Electric. Schilder von M und O nach Foto gelesen.
DC = 'D.C. AMPERES'
ZA, ZU = 2.47, 2.14
M('ist', 4.59, ZA, DC, 0, 10, lin(0, 10, 2), P('REGULATOR', 'LIKSTRÖM'), minor=sub(0, 10, .2, sub(0, 10, 2)))
M('ikr', 5.00, ZA, DC, 0, 1.5, lin(0, 1.5, .3), P('HUVUDRELÄ', '500 VOLT', 'LIKRIKTARSTRÖM'), minor=sub(0, 1.5, .05, sub(0, 1.5, .3)))
M('ikd', 5.31, ZA, DC, 0, 1.5, lin(0, 1.5, .3), P('HUVUDRELÄ', '500 VOLT', 'LIKSTRÖM'), minor=sub(0, 1.5, .05, sub(0, 1.5, .3)))
M('nmot', 5.00, ZU, 'R. P. M.', 0, 1000, lin(0, 1000, 200), P('HUVUDMOTOR', 'VARVANTAL'), minor=sub(0, 1000, 20, sub(0, 1000, 200)),
  brand='Telco', maker="THE ELECTRIC TACHOMETER CORP'N  PHILA. PA. U.S.A.", medal=False, mark=711)
M('ifg', 5.31, ZU, DC, 0, 3.5, [(0, '0'), (1, '1'), (2, '2'), (3, '3')], P('GENERATOR', '1 OCH 2', '500 VOLT', 'FÄLTSTRÖM'), minor=sub(0, 3.5, .1, (0, 1, 2, 3)),
  inner=[(0, '0'), (1.75, '1'), (3.5, '2')])
ANT = [(50, '50'), (75, '75'), (100, '100'), (125, '125'), (150, '150')]
M('ia2', 5.62, ZA, 'RADIO A.C. AMPERES', 0, 150, [(50, '100'), (75, '150'), (100, '200'), (125, '250'), (150, '300')], P('ANTENNSTRÖM', 'RESERV', 'INSTRUMENT'),
  law='sq', inner=ANT, minor=sub(40, 150, 5, (50, 75, 100, 125, 150)))
M('ia', 5.93, ZA, 'RADIO A.C. AMPERES', 0, 150, [(50, '400'), (75, '600'), (100, '800'), (125, '1000'), (150, '1200')], P('ANTENNSTRÖM'),
  law='sq', inner=ANT, minor=sub(40, 150, 5, (50, 75, 100, 125, 150)), mark=60)
M('ife', 5.62, ZU, DC, 0, 10, lin(0, 10, 2), P('FÄLTSTRÖM', 'HÖGFREKVENS-', 'GENERATOR'), minor=sub(0, 10, .2, sub(0, 10, 2)))
M('imag', 5.93, ZU, DC, 0, 30, lin(0, 30, 5), P('HÖGFREKVENS-', 'FÖRSTÄRKARE', 'LIKSTRÖM'), minor=sub(0, 30, 1, sub(0, 30, 5)))
M('um', 5.135, 1.865, '', 0, 3500, VOLT['major'], P('HUVUDMOTOR', 'SPÄNNING'), 'edge', size='big', pts=VOLT['pts'], minor=VOLT['minor'],
  top=['THOMSON VOLTMETER'], bottom=['GENERAL ELECTRIC COMPANY'], mark=2000, diamond=2000, plate_dz=0, plate_dx=.215)

# ---------------------------------------------------------------- Bedienelemente (mit Kennung) und Schmuck (ohne)
# Feld K: Schutzrelais hinter Glas, Voltmeter-Umschalter, Not-Aus
for x in (.20, .42, .82, 1.04):
    C(None, 'relay', x, 1.885)
C(None, 'knob', .31, 2.018, P('VOLTMETER', 'OMKOPPLARE'), plate_dz=.046)
C(None, 'knob', .93, 2.07, None, bar=True)
C(None, 'plate', .93, 2.0, P('ÖVERSTRÖMS-', 'RELÄ'))
C('sw_stop', 'redbox', .20, 1.50, P('NÖDSTOPP'), plate_dz=-.105)
C(None, 'plug', .80, 1.55, None, rows=3, cols=3)
C(None, 'plug', .80, 1.40, None, rows=2, cols=3)
C(None, 'knob', 1.10, 1.52, None)
C(None, 'knob', 1.10, 1.40, None)
C(None, 'knob', .46, 1.50, None)
C(None, 'plate', .93, 1.27, P('RELÄPROV'))
C(None, 'plate', .31, 1.27, P('LARMKLOCKA'))
C(None, 'bell', .46, 1.15)
C(None, 'mech', .25, .62)
C(None, 'mech', .93, .62)
# Feld L: Ölschalter-Hebel und kleine Messerschalter
C('sw_main', 'lever', 1.52, 1.36, P('HUVUD-', 'BRYTARE'), plate_dz=.24)
C('sw_motor', 'lever', 1.79, 1.36, P('HUVUDMOTOR'), plate_dz=.24)
C('sw_dc', 'lever', 2.06, 1.36, P('OMFORMARE'), plate_dz=.24)
for x, t in ((1.50, P('VOLTMETER')), (1.79, P('PUMPAR', '440 VOLT')), (2.05, P('AMPERE-', 'METER'))):
    C(None, 'sknife', x, 1.99, t, plate_dz=-.09, poles=2 if x != 1.79 else 3)
C(None, 'bplate', 1.93, 1.03, P('SWITCHBOARD', 'RADIO CORPORATION OF AMERICA', 'GENERAL ELECTRIC CO.  U.S.A.', st='brass'))
C(None, 'lever', 1.60, .52, None)
C(None, 'lever', 1.95, .52, None)
# Feld D: Feldsteller als Handräder, Steckfelder, Trennlaschen
C('wexc', 'wheel', 2.70, 1.93, P('FÄLTREGULATOR', '500 VOLT'), plate_dx=-.165, plate_dz=-.035)
C('w250', 'wheel', 2.47, 1.815, P('FÄLTREGULATOR', '250 VOLT'), plate_dx=.02, plate_dz=.087)
C(None, 'wheel', 2.86, 1.815, P('125 VOLT'), plate_dz=.087)
C(None, 'plug', 2.44, 1.63, None, rows=2, cols=3)
C(None, 'plug', 2.56, 1.63, None, rows=2, cols=3)
C(None, 'redbox', 2.70, 1.63, None, small=True)
C(None, 'plug', 2.84, 1.645, None, rows=1, cols=3)
C(None, 'links', 2.66, 1.44, P('UTJÄMNARE'), plate_dz=-.125, n=5)
C(None, 'wheel', 2.72, 1.17, P('SHUNT'), plate_dx=-.15, plate_dz=0)
C(None, 'sknife', 2.46, 1.10, None, poles=2, big=True)
C(None, 'sknife', 2.60, .70, None, poles=2, big=True)
# Feld F: Drehzahlregler
C(None, 'cab', 3.36, 2.30, None, w=.27, h=.46, sort='reg')
C('sw_reg', 'knife', 3.36, 1.91, P('AUTOMATISK', 'REGLERING'), plate_dz=.115, poles=2)
C(None, 'links', 3.15, 1.91, None, n=3, small=True)
C(None, 'links', 3.57, 1.91, None, n=3, small=True)
C(None, 'cab', 3.20, 1.35, None, w=.31, h=.68, sort='rel', name='F10')
C(None, 'cab', 3.53, 1.35, None, w=.31, h=.68, sort='rel', name='F11')
C(None, 'links', 3.36, .62, None, n=6, small=True)
# Feld G: Schreiber
C(None, 'rec', 4.04, 2.28, None)
C(None, 'twin', 3.93, 1.915, None)
C(None, 'sign', 4.25, 1.93, None)
C(None, 'rec', 4.04, 1.38, None)
C(None, 'wheel', 4.04, .62, None, steel=True)
C(None, 'wheel', 4.04, .36, None, steel=True)
# Feld N: Feineinstellung der Frequenz, Steckknöpfe
C('wtrim', 'dial', 4.47, 2.085, P('FREKVENS', 'FININSTÄLLNING'), plate_dz=.115)
C(None, 'dial', 4.71, 2.085, P('RESERV'), plate_dz=.115)
C(None, 'knob', 4.59, 1.88, None, big=True)
for j, z in enumerate((1.55, 1.33, 1.11)):
    for i, x in enumerate((4.44, 4.57, 4.72)):
        C(None, 'socket', x, z, None, red=(j == 2 and i == 1))
    C(None, 'plate', 4.50, z - .095, P('LINJE %d' % (j + 1)))
# Feld M: Meldelampen, Feldschalter, Taster der Flüssigkeitsanlasser
C(None, 'plug', 5.07, 1.635, None, rows=3, cols=2)
for i, (id, t) in enumerate((('l_oil', 'OLJETRYCK'), ('l_wat', 'KYLVATTEN'), ('l_circ', 'CIRKULATION'), ('l_air', 'FLÄKT'), ('l_dc', 'LIKSTRÖM'), ('l_field', 'FÄLT'), ('l_ant', 'ANTENN'))):
    C(id, 'lamp', 4.975, 1.60 - i * .09, P(t), plate_dx=-.068, plate_dz=0)
C(None, 'lbox', 5.11, 1.52, None)
C('sw_field', 'knife', 5.30, 1.47, P('FÄLT', '250 VOLT'), plate_dz=-.125, poles=2, big=True)
C('b1', 'push', 5.11, 1.29, P('START-', 'MOTSTÅND'), plate_dx=.11, plate_dz=0)
C('b2', 'push', 5.11, 1.08, P('KOMPENSERINGS-', 'MOTSTÅND'), plate_dx=.125, plate_dz=0)
C(None, 'bplate', 5.10, .70, P('SWITCHBOARD', 'RADIO CORPORATION OF AMERICA', 'GENERAL ELECTRIC CO.  U.S.A.', st='brass'))
C(None, 'tbox', 5.20, .40, None)
# Feld O: Antenne, Abstimmung, Tastung
C(None, 'knob', 5.72, 1.875, P('ANTENNSTRÖM', 'OMKOPPLARE'), plate_dx=.14, plate_dz=0, big=True)
C('key', 'key', 5.93, 1.615, P('NYCKEL'), plate_dz=.07)
C(None, 'sknife', 5.63, 1.52, P('RELÄER'), plate_dz=-.105, poles=2, big=True)
C(None, 'links', 5.85, 1.40, None, n=4, small=True, vertical=True)
C('l_key', 'lamp', 5.60, 1.31, P('TECKEN'), plate_dx=.062, plate_dz=0)
C('l_reg', 'lamp', 5.60, 1.06, P('REGULATOR'), plate_dx=.07, plate_dz=0, green=True)
C('sw_ant', 'toggle', 5.76, 1.215, P('ANTENN'), plate_dz=-.062)
C('sw_loop', 'toggle', 5.92, 1.215, P('AUTOMAT'), plate_dz=-.062)
C('b3', 'push', 5.84, 1.06, P('VARIOMETER'), plate_dz=-.085)
for x, z in ((5.60, .62), (5.80, .70), (5.70, .44), (5.92, .50)):
    C(None, 'wheel', x, z, None, steel=True, r=.05)
# oben auf der Tafel
C('f', 'led', 5.10, ZT, None)

# Englische Fassung der schwedischen Schilder: gleiche Schildgröße, die Schrift wird eingepasst (tex.py).
# Der Browser legt sie auf Wunsch über das schwedische Original. Was in beiden Sprachen gleich lautet, steht in SAME.
EN = {
    ('LINJE', 'STRÖM FAS 1'): ('LINE', 'CURRENT PHASE 1'), ('LINJE', 'STRÖM FAS 2'): ('LINE', 'CURRENT PHASE 2'),
    ('HJÄLPKRAFT', '440 VOLT'): ('AUXILIARY', 'POWER', '440 VOLT'), ('HUVUDMOTOR', 'STRÖM'): ('MAIN MOTOR', 'CURRENT'),
    ('250 VOLT', 'STRÖM'): ('250 VOLT', 'CURRENT'), ('500 VOLT', 'STRÖM'): ('500 VOLT', 'CURRENT'),
    ('REGULATOR', 'LIKSTRÖM'): ('REGULATOR', 'DIRECT', 'CURRENT'),
    ('HUVUDRELÄ', '500 VOLT', 'LIKRIKTARSTRÖM'): ('MAIN RELAY', '500 VOLT', 'RECTIFIER CURRENT'),
    ('HUVUDRELÄ', '500 VOLT', 'LIKSTRÖM'): ('MAIN RELAY', '500 VOLT', 'DIRECT', 'CURRENT'),
    ('HUVUDMOTOR', 'VARVANTAL'): ('MAIN MOTOR', 'SPEED'),
    ('GENERATOR', '1 OCH 2', '500 VOLT', 'FÄLTSTRÖM'): ('GENERATOR', '1 AND 2', '500 VOLT', 'FIELD', 'CURRENT'),
    ('ANTENNSTRÖM', 'RESERV', 'INSTRUMENT'): ('ANTENNA CURRENT', 'SPARE', 'INSTRUMENT'), ('ANTENNSTRÖM',): ('ANTENNA CURRENT',),
    ('FÄLTSTRÖM', 'HÖGFREKVENS-', 'GENERATOR'): ('FIELD CURRENT', 'HIGH-FREQUENCY', 'GENERATOR'),
    ('HÖGFREKVENS-', 'FÖRSTÄRKARE', 'LIKSTRÖM'): ('HIGH-FREQUENCY', 'AMPLIFIER', 'DIRECT CURRENT'),
    ('HUVUDMOTOR', 'SPÄNNING'): ('MAIN MOTOR', 'VOLTAGE'), ('VOLTMETER', 'OMKOPPLARE'): ('VOLTMETER', 'SWITCH'),
    ('ÖVERSTRÖMS-', 'RELÄ'): ('OVERCURRENT', 'RELAY'), ('NÖDSTOPP',): ('EMERGENCY', 'STOP'), ('RELÄPROV',): ('RELAY TEST',),
    ('LARMKLOCKA',): ('ALARM BELL',), ('HUVUD-', 'BRYTARE'): ('MAIN', 'SWITCH'), ('HUVUDMOTOR',): ('MAIN MOTOR',),
    ('OMFORMARE',): ('CONVERTER',), ('PUMPAR', '440 VOLT'): ('PUMPS', '440 VOLT'), ('AMPERE-', 'METER'): ('AMMETER',),
    ('FÄLTREGULATOR', '500 VOLT'): ('FIELD RHEOSTAT', '500 VOLT'), ('FÄLTREGULATOR', '250 VOLT'): ('FIELD RHEOSTAT', '250 VOLT'),
    ('UTJÄMNARE',): ('EQUALISER',), ('AUTOMATISK', 'REGLERING'): ('AUTOMATIC', 'REGULATION'),
    ('FREKVENS', 'FININSTÄLLNING'): ('FREQUENCY', 'FINE ADJUSTMENT'), ('RESERV',): ('SPARE',),
    ('LINJE 1',): ('LINE 1',), ('LINJE 2',): ('LINE 2',), ('LINJE 3',): ('LINE 3',),
    ('OLJETRYCK',): ('OIL PRESSURE',), ('KYLVATTEN',): ('COOLING WATER',), ('CIRKULATION',): ('CIRCULATION',), ('FLÄKT',): ('BLOWER',),
    ('LIKSTRÖM',): ('DIRECT', 'CURRENT'), ('FÄLT',): ('FIELD',), ('ANTENN',): ('ANTENNA',), ('FÄLT', '250 VOLT'): ('FIELD', '250 VOLT'),
    ('START-', 'MOTSTÅND'): ('STARTING', 'RHEOSTAT'), ('KOMPENSERINGS-', 'MOTSTÅND'): ('COMPENSATION', 'RHEOSTAT'),
    ('ANTENNSTRÖM', 'OMKOPPLARE'): ('ANTENNA CURRENT', 'SWITCH'), ('NYCKEL',): ('KEY',), ('RELÄER',): ('RELAYS',),
    ('TECKEN',): ('SIGNAL',), ('AUTOMAT',): ('AUTOMATIC',),
}
SAME = {('125 VOLT',), ('250 VOLT',), ('500 VOLT',), ('VOLTMETER',), ('SHUNT',), ('REGULATOR',), ('VARIOMETER',)}
SIGN = ('ANVÄND LIVLINA OCH', 'BÄLTE VID GÅNG I STEGEN')          # rosa Warnzettel am Schreiberfeld
SIGN_EN = ('USE LIFELINE AND BELT', 'WHEN ON THE LADDER')

LAMPS = [c['id'] for c in controls if c['kind'] == 'lamp']
SWITCHES = [c['id'] for c in controls if c['kind'] in ('lever', 'knife', 'toggle', 'redbox')]
WHEELS = [c['id'] for c in controls if c['kind'] in ('wheel', 'dial')]
PUSH = [c['id'] for c in controls if c['kind'] == 'push']
NWHEEL, NDIAL = 8, 13                          # Bilder je Handrad (eine Speichenteilung) und je Drehknopf

# Zierknopf der Rundinstrumente: schlichte Rosette aus Ring und Strahlen. Bewusst kein Firmenzeichen.
EXTRA_SVG = {'medal': ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-100 -100 200 200" width="256" height="256"><rect x="-100" y="-100" width="200" height="200" fill="#fff"/>'
  '<circle r="84" fill="none" stroke="#000" stroke-width="7"/><circle r="60" fill="none" stroke="#000" stroke-width="4"/>'
  + ''.join(f'<path d="M0 -22 V-50" transform="rotate({a * 22.5})" stroke="#000" stroke-width="6" stroke-linecap="round"/>' for a in range(16))
  + '<circle r="10" fill="#000"/></svg>')}
