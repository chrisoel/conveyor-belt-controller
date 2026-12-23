# Steuerung für das Förderband

[English](README.md) · **Deutsch**

MicroPython-Code für das 3D-gedruckte **Förderband V1.0**, ein Trainingsmodell für
Techniker. Ein Raspberry Pi Pico 2 W treibt zwei Schrittmotoren 28BYJ-48 im Gleichtakt an.

**🖨️ Druckdateien und Aufbauanleitung: [Förderband auf Printables](https://www.printables.com/model/1953231-conveyor-belt-v10-screwless-3d-printed-training-mo)**

[![Video: das Förderband in Bewegung](docs/video.jpg)](https://youtu.be/ZipeTHm-qhY)

**[▶️ Das Förderband auf YouTube ansehen (Einblendungen auf Englisch)](https://youtu.be/ZipeTHm-qhY)**

Der Code gehört zu Version **V1.0** des Modells, nicht zur früheren V0.7.

- Vorwärts oder rückwärts, im Dauerlauf oder für Sekunden, Minuten oder Stunden
- Drei feste Geschwindigkeitsstufen: langsam, normal, schnell
- Beide Motoren werden über die PIO des Pico im selben Takt geschaltet
- Alle Spulen stromlos nach Ende, Stopp, Strg+C oder Fehler
- Objektorientiert, damit später Sensoren, Ampel oder Greifer dazukommen können

## ⚠️ Was erprobt ist

| | Echtes Band | Simulation |
| --- | --- | --- |
| `SLOW`, `NORMAL` und `FAST` mit PIO-Treiber, je 6 s vorwärts und 6 s rückwärts | ja, Version 1.0 | ja |
| `NORMAL` mit Softwaretreiber, 6 s vorwärts und 6 s rückwärts | ja, Version 1.0 | ja |
| Anhalten mit `mpremote soft-reset` | ja, Version 1.0 | nein |
| 15 U/min mit Last | nur mit dem **früheren Programm**, auf dem dieser Code beruht | nein |
| `NORMAL` mit PIO-Treiber, 5 min vorwärts und 5 min rückwärts | ja, Version 1.0 | ja |
| `NORMAL` mit PIO-Treiber, 1 Stunde vorwärts und 1 Stunde rückwärts | ja, Version 1.0; Motoren nur leicht warm | eine Stunde je Treiber |

Verwendete MicroPython-Version: **1.29.0**, auf dem Pico 2 W und für die Tests am Rechner.

Bleib bei den ersten Läufen am Band. Es ist ein Trainingsmodell; der Stopp in der
Software ist **kein Not-Halt**. Sicher steht das Band erst, wenn die
5-V-Versorgung abgeschaltet ist.

## Verdrahtung

| Pico 2 W | ULN2003-Platine | Motor |
| --- | --- | --- |
| GP0, GP1, GP2, GP3 | IN1, IN2, IN3, IN4 | Motor 1 |
| GP4, GP5, GP6, GP7 | IN1, IN2, IN3, IN4 | Motor 2 |
| GND | − beider Platinen und des 5-V-Netzteils | |

- Die Motoren bekommen ihre 5 V aus einem **eigenen Netzteil** (5 V, 2 A), nicht vom Pico.
- Der Pico wird über USB versorgt. Alle GND müssen verbunden sein.
- Nimm die **5-V-Ausführung** des 28BYJ-48.
- Die Motoren sitzen diagonal gegenüber, darum muss Motor 2 andersherum drehen.
  Das erledigt der Code; keine Leitungen tauschen.

## Aufspielen

1. [MicroPython für den Pico 2 W](https://micropython.org/download/RPI_PICO2_W/) installieren.
   Getestet mit Version **1.29.0**; andere Versionen sind nicht erprobt.
2. Das Übertragungsprogramm auf dem Rechner installieren: `pip install mpremote`
3. Dieses Repository herunterladen, ein Terminal in seinem Ordner öffnen und das Paket kopieren:

   ```bash
   mpremote cp -r conveyor :
   ```

Es gibt kein `main.py`: Nichts bewegt sich, bevor du es startest.

## Erster Lauf

Vorwärts und rückwärts, je 10 Sekunden:

```bash
mpremote run examples/commissioning.py
```

Ein Befehl je Lauf:

```bash
mpremote exec "from conveyor import Conveyor; Conveyor().run_forward(seconds=30)"
mpremote exec "from conveyor import Conveyor; Conveyor().run_backward(minutes=5)"
```

> **Strg+C beendet bei `mpremote exec` und `mpremote run` nur das Programm auf dem
> Rechner. Das Band läuft weiter.** Anhalten mit `mpremote soft-reset`.

Für den Dauerlauf nimm die Eingabezeile des Pico, dort hält Strg+C das Band an.
`mpremote` starten und eingeben:

```python
from conveyor import BACKWARD, FORWARD, Conveyor

belt = Conveyor()
belt.run_forward()  # vorwärts bis Strg+C
belt.run_backward()  # rückwärts bis Strg+C
belt.run(FORWARD, seconds=30)
belt.run(BACKWARD, minutes=5)
belt.run(FORWARD, hours=1, minutes=30)  # die Angaben werden addiert
```

Mit Strg+X verlässt du die Eingabezeile.

## Tempo

| Stufe | `speed` | `step_ms` | Tempo | Ergebnis am echten Band |
| --- | --- | --- | --- | --- |
| langsam | `SLOW` | 2.4 | 6 U/min, rund 6 mm/s | läuft in beide Richtungen |
| normal (Standard) | `NORMAL` | 1.2 | 12 U/min, rund 12 mm/s | läuft in beide Richtungen |
| schnell | `FAST` | 1.0 | 15 U/min, rund 15 mm/s | läuft in beide Richtungen, mit Last im früheren Programm: **die Grenze** |
| – | – | 0.85 | 17 U/min | nur vorwärts (früheres Programm) |
| – | – | 0.77 | 19 U/min | das Band bleibt mit Last stehen (früheres Programm) |

```python
from conveyor import FAST, SLOW, Conveyor

belt = Conveyor(speed=SLOW)  # für alle Läufe
belt.run_forward(speed=FAST, seconds=30)  # nur für diesen Lauf
belt.run_backward(seconds=30)  # wieder langsam
```

Alle drei nacheinander: `mpremote run examples/speeds.py`

Andere Tempi gehen an denselben Stellen mit `step_ms` (Millisekunden je Halbschritt),
zum Beispiel `Conveyor(step_ms=2.0)`. Gib entweder `speed` oder `step_ms` an, nicht
beides. Werte unter 1.0 werden abgelehnt; `Conveyor(step_ms=0.9, allow_untested_speed=True)`
gibt stattdessen nur eine Warnung aus.

## Im eigenen Programm

`run…()` wartet, bis der Lauf zu Ende ist. `start()` kehrt sofort zurück; danach
muss `update()` mindestens alle 5 ms aufgerufen werden:

```python
with Conveyor() as belt:  # am Ende stromlos, auch nach einem Fehler
    belt.start(FORWARD, minutes=2)
    while belt.update():
        pass  # eigene kurze Aufgaben
```

Spätere Bauteile wie Lichtschranke, Ampel, RFID-Leser, Laufsensor oder Greifer werden von
`Component` abgeleitet. Enthalten ist davon noch keines. Als Beispiel eine
Lichtschranke, die das Band anhält:

```python
from machine import Pin
from conveyor import Component, Conveyor


class LightBarrier(Component):
    def __init__(self, pin):
        self.input = Pin(pin, Pin.IN, Pin.PULL_UP)

    def update(self, belt):
        if self.input.value() == 0:
            belt.stop()


belt = Conveyor()
belt.add(LightBarrier(15))
belt.run_forward()
```

`belt.motors.position` zählt die Halbschritte (4096 je Umdrehung). Gezählt werden die
ausgegebenen Schritte; ob die Motoren wirklich gefolgt sind, melden sie nicht.

## PIO oder Software?

Normalerweise erzeugt ein PIO-Zustandsautomat die Schritte. Hängt das Programm, schaltet
er die Spulen von selbst ab. Dasselbe in reinem Python, zum Vergleich oder für andere Pins:

```python
from conveyor.drivers import SoftwareDriver

belt = Conveyor(driver_class=SoftwareDriver)
```

Die Gründe stehen (auf Englisch) in [docs/pio-decision.md](docs/pio-decision.md).

## Entwicklung

Die Tests brauchen keine Hardware; Uhr, Pins und PIO werden nachgebildet.

```bash
pip install -r requirements-dev.txt
pytest
```

Mehr in [CONTRIBUTING.md](CONTRIBUTING.md), Änderungen in [CHANGELOG.md](CHANGELOG.md),
Sicherheit in [SECURITY.md](SECURITY.md) (alle auf Englisch).
[`sbom/`](sbom/conveyor-belt-controller.cdx.json) enthält eine Stückliste der Software in
CycloneDX 1.7 mit einer Prüfsumme je Datei für den Pico.

## Autoren

chrisoel, mit Claude Code (Anthropic) als Co-Autor.

## ☕ Unterstützen

Der Code ist kostenlos und bleibt es. Wenn er dir geholfen hat und du meine Arbeit
wertschätzen möchtest: **[buymeacoffee.com/choebs](https://buymeacoffee.com/choebs)**

<a href="https://buymeacoffee.com/choebs"><img src="docs/qr-buymeacoffee.png"
alt="QR-Code zu buymeacoffee.com/choebs" width="160"></a>

## Lizenz

Der Code steht unter der [MIT-Lizenz](LICENSE). Das 3D-Modell wird getrennt auf
[Printables](https://www.printables.com/model/1953231-conveyor-belt-v10-screwless-3d-printed-training-mo)
unter CC BY-NC-SA 4.0 veröffentlicht.
