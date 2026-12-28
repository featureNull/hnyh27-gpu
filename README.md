# Mini-GPU: Game of Life auf einer LED-Matrix

Ein kleiner GPU-Simulator in reinem Python. Ein Shader-Programm in einer eigenen
Assemblersprache läuft einmal pro Pixel und berechnet das nächste Bild. Als
Anwendung läuft Conways Game of Life auf einer simulierten 16x16-LED-Matrix.

![Game of Life](docs/img/gol_random.png)

## Projektstruktur

- `arch/`: Instruktionsmodell und Ausführung der Zielmaschine
- `assembler/`: Assemblertext in Instruktionen übersetzen
- `compiler/`: Frontend, AST und Assembler-Backend für die Shader-Sprache
- `shaders/`: Shader-Quelltexte (`.scipt`) und Assemblerprogramme (`.hnyh27.asm`)

## Installation

Python 3.10 oder neuer.

```
pip install -r requirements.txt
```

## Start

```
python main.py             # Game of Life mit Glider
python main.py --waves     # Wellen mit mehreren Funken
python main.py --led-test  # startet direkt mit dem LED-Test
python shaderc.py shaders/gol.hnyh27.scipt  # Quellshader in Assembler übersetzen
python shaderc.py --ast shaders/gol.hnyh27.scipt  # AST anzeigen
pytest                     # Tests
python tools_screenshots.py  # Screenshots für docs/img neu erzeugen (headless)
```

In VS Code startet die Debug-Konfiguration **Wellen** direkt den Wellen-Shader.

## Tasten

| Eingabe | Wirkung |
|---|---|
| Leertaste | Pause / weiter |
| N | eine Generation weiter (nur bei Pause) |
| Pfeil hoch / runter | schneller / langsamer (1 bis 60 pro Sekunde) |
| R | Zufallsbild aus 0 und 255 |
| C | Bild löschen |
| G | Glider laden |
| Mausklick | Pixel zwischen 0 und 255 umschalten |
| 1 / 2 / 3 / 4 | Shader `gol.hnyh27.asm` / `invert.hnyh27.asm` / `gol.hnyh27.scipt` / `waves.hnyh27.scipt` |
| T | LED-Test |
| Esc | beenden |

## Befehlssatz

Pro Pixel gibt es die Akkumulatoren A und B sowie die Hilfsbytes M0 bis M3
(alle starten bei 0). Pixelzugriffe sind relativ zum aktuellen Pixel und laufen
am Rand modulo 16 um. Es gibt keine Sprünge, Schleifen oder Bedingungen.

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

Wertebereiche: `v`, `w` 0 bis 255, `x`, `y` -15 bis 15, `i` 0 bis 3.
Kommentare beginnen mit `;`. Bei mehreren `OUT` gilt das letzte, ohne `OUT`
bleibt das Pixel 0.

## Shader-Sprache

`shaders/gol.hnyh27.scipt` zeigt die Hochsprache. Ein Programm hat optional
einen `vars:`-Block mit höchstens vier Byte-Variablen und einen `code:`-Block
mit Zuweisungen, die jeweils mit `;` enden. Kommentare beginnen mit `//`.
Verfügbar sind Byte-Konstanten, Variablen, `pixel(dx,dy)`, `~`, `+`, `-`, `&`,
`|`, Vergleiche und der bedingte Ausdruck `bedingung ? a : b`. Rechnen mit
`+` und `-` läuft modulo 256; Vergleiche ergeben 0 oder 1. `result` muss
zugewiesen werden und kann nicht gelesen werden.

Assembler-Dateien enden auf `.hnyh27.asm`, Shader-Quelltext auf `.scipt`
(zusätzlich wird `.shader` als Quell-Endung unterstützt). `shaderc.py` gibt
Assembler aus; `--ast` zeigt den Syntaxbaum. Die Sprache hat keine Schleifen,
Sprünge oder Funktionen. Speicherbedarf wird beim Übersetzen geprüft; die vier
Zellen M0-M3 teilen sich Variablen und temporäre Zwischenwerte. `<`, `>`, `<=`
und `>=` benötigen auf einer Seite eine Konstante; `==` und `!=` können zwei
Ausdrücke vergleichen.

Der Wellen-Shader zündet ruhende Pixel neben einem Pixel mit Helligkeit 255.
Andere Pixel verlieren pro Generation 51; wie in der Shader-Sprache üblich
erfolgt die Subtraktion modulo 256.

## Dokumentation der Schichten

1. [Assembler](docs/01-assembler.md)
2. [GPU-Kern](docs/02-gpu.md)
3. [Shader](docs/03-shader.md)
4. [Anzeige](docs/04-display.md)
5. [Anwendung](docs/05-main.md)
6. [Tests](docs/06-tests.md)
7. [Architektur](docs/07-architecture.md)
8. [Compiler](docs/08-compiler.md)
