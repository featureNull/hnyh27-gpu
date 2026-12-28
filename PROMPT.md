# Aufgabe: Mini-GPU in Python mit Game of Life

Baue einen kleinen GPU-Simulator in Python. Ein Shader-Programm in einer eigenen
Assemblersprache läuft einmal pro Pixel und berechnet das nächste Bild. Als
Anwendung läuft Conways Game of Life auf einer simulierten LED-Matrix.

Halte die Umsetzung minimal und gut lesbar. Setze genau diese Spezifikation um
und erfinde keine weiteren Befehle oder Funktionen.

## Rahmen

- Python 3.10 oder neuer, mit Type Hints
- Abhängigkeiten: nur `pygame-ce` (Anzeige) und `pytest` (Tests)
- Assembler und GPU in reinem Python, ohne NumPy und ohne pygame-Import
- Bezeichner im Code auf Englisch, Kommentare und Fehlermeldungen auf Deutsch

## Dateien

```
assembler.py        Text -> Liste von Befehlen
gpu.py              Kern und Bildspeicher
display.py          LED-Matrix zeichnen
main.py             Fenster, Bedienung, LED-Test
shaders/gol.hnyh27.asm     Game of Life
shaders/invert.hnyh27.asm  Bild invertieren
tests/test_assembler.py
tests/test_gpu.py
tests/test_integration.py
tests/test_display.py
requirements.txt
README.md           kurz: Installation, Start, Tasten, Befehlssatz
```

Falls `assembler.py` schon existiert, verwende die Datei unverändert.

## Architektur

- Bild: 16x16 Pixel, je ein Byte (0-255, ohne Vorzeichen)
- Zwischenspeicher: gleich gross
- Zustand pro Pixel: Akkumulatoren A und B, Hilfsbytes M0 bis M3
- A, B und M0-M3 starten für jedes Pixel neu bei 0
- Koordinaten: x nach rechts, y nach unten
- Pixelzugriffe sind relativ zum aktuellen Pixel. Am Rand geht es auf der
  gegenüberliegenden Seite weiter (modulo 16).

Ablauf eines Durchlaufs:

1. Zwischenspeicher auf 0 setzen.
2. Programm für jedes Pixel einmal vollständig ausführen. Gelesen wird nur aus
   dem Bild, geschrieben nur in den Zwischenspeicher.
3. Zwischenspeicher ins Bild übernehmen.

Es gibt keine Sprünge, Schleifen oder Bedingungen in der Assemblersprache.

## Befehlssatz

| Befehl | Wirkung |
|---|---|
| `SEA w` | A = w |
| `SEB w` | B = w |
| `LDA x,y` | A = Pixel an relativer Position (x, y) |
| `LDB x,y` | B = Pixel an relativer Position (x, y) |
| `STB i` | Mi = B |
| `LDM i` | A = Mi |
| `SWP` | A und B tauschen |
| `ADD` | B = (A + B) mod 256 |
| `AND` | B = A & B (bitweise) |
| `OR` | B = A \| B (bitweise) |
| `NOT` | B = 255 - B |
| `LT v,w` | B = w, wenn A < v, sonst 0 |
| `GT v,w` | B = w, wenn A > v, sonst 0 |
| `EQ v,w` | B = w, wenn A == v, sonst 0 |
| `OUT` | aktuelles Pixel im Zwischenspeicher = B |

Erlaubte Argumente: `v` und `w` 0 bis 255, `x` und `y` -15 bis 15, `i` 0 bis 3.
Nur die in der Tabelle genannten Ziele ändern sich. Bei mehreren `OUT` gilt das
letzte, ohne `OUT` bleibt das Pixel 0.

## assembler.py

```python
class Op(Enum): ...            # ein Eintrag pro Befehl

@dataclass(frozen=True)
class Instruction:
    op: Op
    a1: int = 0
    a2: int = 0
    line: int = 0              # Zeile im Quelltext, ab 1

class AssemblerError(Exception): ...

def assemble(source: str) -> list[Instruction]: ...
```

- Ein Befehl pro Zeile. Alles ab `;` ist Kommentar.
- Erst in Zeilen aufteilen und nummerieren, dann Kommentare entfernen und
  leere Zeilen überspringen. `line` muss zur Zeile im Quelltext passen.
- Gross- und Kleinschreibung der Befehle ist egal, Leerzeichen um Argumente auch.
- Anzahl und Wertebereich der Argumente über eine Tabelle pro Befehl prüfen.
- Fehler als `AssemblerError` mit Zeilennummer melden, zum Beispiel:
  `Zeile 2: unbekannter Befehl 'FOO'`

## gpu.py

```python
SIZE = 16
Image = list[list[int]]        # Zugriff: image[y][x]

def run_pixel(program: list[Instruction], image: Image, x: int, y: int) -> int:
    """Führt das Programm für ein Pixel aus und gibt dessen neuen Wert zurück."""

def render(program: list[Instruction], image: Image) -> Image:
    """Berechnet das ganze Bild neu. Das Eingabebild bleibt unverändert."""
```

`run_pixel` ist eine einfache Schleife über die Befehle mit `if`/`elif` auf
`instruction.op`. Alle Werte bleiben im Bereich 0 bis 255.

## shaders/gol.hnyh27.asm

Ein Pixel gilt ab Helligkeit 128 als lebendig. Die Ausgabe ist 255 (lebt) oder
0 (tot). Regel: Eine Zelle lebt, wenn sie genau 3 lebende Nachbarn hat, oder
wenn sie selbst lebt und genau 2 hat. Mit n = Zahl der lebenden Nachbarn und
c = eigene Zelle (0 oder 1) ist das gleichbedeutend mit `(n | c) == 3`.

Übernimm dieses Programm genau so:

```
; Conways Game of Life
; M0 = Zahl der lebenden Nachbarn

LDA -1,-1
GT 127,1
LDM 0
ADD
STB 0

LDA 0,-1
GT 127,1
LDM 0
ADD
STB 0

LDA 1,-1
GT 127,1
LDM 0
ADD
STB 0

LDA -1,0
GT 127,1
LDM 0
ADD
STB 0

LDA 1,0
GT 127,1
LDM 0
ADD
STB 0

LDA -1,1
GT 127,1
LDM 0
ADD
STB 0

LDA 0,1
GT 127,1
LDM 0
ADD
STB 0

LDA 1,1
GT 127,1
LDM 0
ADD
STB 0

LDA 0,0
GT 127,1      ; B = c
LDM 0         ; A = n
OR            ; B = n | c
SWP
EQ 3,255      ; lebt = 255, sonst 0
OUT
```

## shaders/invert.hnyh27.asm

```
LDB 0,0
NOT
OUT
```

## display.py

```python
def led_center(x: int, y: int) -> tuple[int, int]:
    """Mittelpunkt der LED in Fensterkoordinaten."""

def draw_matrix(surface: pygame.Surface, levels: Image) -> None:
    """Zeichnet die ganze Matrix mit Helligkeiten von 0 bis 255."""
```

Die Anzeige soll wie eine echte, hochwertige LED-Matrix im Dunkeln aussehen:

- fast schwarze Platine mit feiner Struktur und abgerundetem Rahmen
- runde LEDs mit hellem Kern und kräftiger, warmer Farbe (Bernstein)
- weicher Leuchthof, der sich mit dem der Nachbarn additiv überlagert
- ausgeschaltete LEDs als dunkle Linsen mit kleinem Glanzpunkt sichtbar
- weiches Ein- und Ausblenden beim Wechsel (etwa 120 ms). Das ist nur ein
  Effekt der Anzeige und verändert das Bild der GPU nicht.
- schlichte Statuszeile unter der Matrix

LED-Bilder und Leuchthöfe beim Start einmal vorberechnen, damit 60 Bilder pro
Sekunde flüssig laufen.

## main.py

Die Statuszeile zeigt Shader, Generation, Geschwindigkeit und ob pausiert ist.

Beim Start läuft `gol.hnyh27.asm` mit einem Glider und 8 Generationen pro Sekunde.
Die Anzeige läuft mit 60 Bildern pro Sekunde, unabhängig von den Generationen.

| Eingabe | Wirkung |
|---|---|
| Leertaste | Pause / weiter |
| N | eine Generation weiter (nur bei Pause) |
| Pfeil hoch / runter | schneller / langsamer (1 bis 60 pro Sekunde) |
| R | Zufallsbild aus 0 und 255 |
| C | Bild löschen |
| G | Glider laden |
| Mausklick | Pixel zwischen 0 und 255 umschalten |
| 1 / 2 | Shader `gol.hnyh27.asm` / `invert.hnyh27.asm` |
| T | LED-Test |
| Esc | beenden |

LED-Test: Alle 256 LEDs leuchten einzeln nacheinander auf, zeilenweise von links
oben nach rechts unten, je etwa 20 ms und ohne Überblenden. Danach leuchten kurz
alle gemeinsam. Game of Life pausiert so lange und läuft dann unverändert
weiter. `python main.py --led-test` startet direkt mit dem Test.

Shader-Pfade relativ zu `main.py` auflösen. Einen `AssemblerError` mit
Dateiname verständlich im Terminal ausgeben und das Programm beenden.

## Tests

### Unittests: test_assembler.py

- Kommentare, Leerzeilen, Kleinschreibung und Leerzeichen
- richtige Zeilennummern trotz Kommentaren und Leerzeilen
- je ein Fehlerfall: unbekannter Befehl, falsche Anzahl Argumente, keine Zahl,
  Wert ausserhalb des Bereichs. Die Meldung enthält die Zeilennummer.

### Unittests: test_gpu.py

Kleine Programme direkt im Test, ohne `gol.hnyh27.asm`.

- jeder Befehl einzeln, mit den Grenzfällen: Überlauf bei `ADD`, Gleichheit bei
  `LT` und `GT`, `NOT` von 0 und 255
- Lesen über alle vier Ränder
- A, B und M0-M3 starten für jedes Pixel bei 0
- `render` verändert das Eingabebild nicht
- ohne `OUT` ist das Ergebnis komplett 0

### Integrationstests: test_integration.py

Ganze Kette: Shader-Datei lesen, assemblieren, auf der GPU ausführen, Ergebnis
vergleichen. Die Vergleichsregel ist eine unabhängige, direkte Umsetzung von
Game of Life in Python und benutzt weder `gpu.py` noch `gol.hnyh27.asm`.

- alle 512 Belegungen einer 3x3-Nachbarschaft, einmal mit Pixel in der
  Bildmitte und einmal in der Ecke (0, 0). Lebende Zellen mit zufälligen Werten
  128 bis 255, tote mit 0 bis 127, mit festem Zufalls-Startwert. Zusätzlich die
  Grenzwerte 127 und 128.
- 20 Zufallsbilder über je 50 Generationen: Nach jeder Generation stimmt das
  ganze Bild mit der Vergleichsregel überein.
- ein Blinker ist nach 2 Generationen wieder gleich, nach 1 nicht
- ein Glider ist nach 64 Generationen wieder am Ausgangspunkt
- `invert.hnyh27.asm` zweimal angewendet ergibt das Ausgangsbild

### Anzeigetest: test_display.py

Ohne Fenster mit `SDL_VIDEODRIVER=dummy`. Das Aussehen wird nicht geprüft, nur
die Zuordnung: Für jede der 256 Positionen genau diese LED auf 255 setzen und
zeichnen. An `led_center(x, y)` muss es dann heller sein als an den Mittelpunkten
aller anderen LEDs. So fallen vertauschte Achsen und gespiegelte Bilder auf.

## Nicht Teil der Aufgabe

Kein Compiler für eine Hochsprache, kein Debugger, kein RGB. Diese Teile kommen
später.

## Fertig ist es, wenn

1. `pytest` aus dem Projektordner ohne Fehler durchläuft,
2. `python main.py` startet und der Glider über die Matrix wandert,
3. `python main.py --led-test` jede LED einmal in der richtigen Reihenfolge zeigt,
4. die README die Bedienung und den Befehlssatz erklärt.

Führe die Tests selbst aus und behebe Fehler im Code. Ändere dafür weder die
Spezifikation noch die erwarteten Ergebnisse der Tests.
