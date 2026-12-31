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

## Anzeige in Luanti (optional)

Die Mini-GPU kann ihre Frames statt im Pygame-Fenster als 16x16-Blockwand in
einer lokalen **Minetest Game**-Welt anzeigen. Miney ist in der Installation
oben enthalten und wird nur für diese Ausgabe verwendet:

```powershell
miney start --game minetest_game --world gpu-display
```

Führe den Befehl aus dem Projektordner mit der aktivierten Projektumgebung
aus. `miney start` richtet beim ersten Start Luanti, den im Python-Paket
mitgelieferten Miney-Mod und eine lokale Testwelt ein. Lass das
Luanti-Fenster geöffnet. Ohne `--luanti-origin` baut die Anzeige beim Start
eine Szene um deine aktuelle Position: eine Graslandschaft, links hinten
schneebedeckte Berge, rechts das Meer und in der Mitte der Bildschirm mit
Stahlrahmen. Du wirst davor auf das Gras gestellt und schaust nach Norden
(größeres Z) direkt auf den Bildschirm; die Tageszeit springt auf Mittag.

```powershell
python main.py --display luanti --debug-display  # Eckmuster, Laufpunkt, Vollbild
python main.py --display luanti                  # Game of Life mit Glider
python main.py --display luanti --waves          # Wellen in sechs Farbstufen
```

Alternativ unter **Ausführen und Debuggen** in VS Code **Luanti: Display-Debug**
oder **Luanti: Game of Life** auswählen und F5 drücken. Der Display-Debug lädt
keinen Shader und beendet sich selbst. Die Simulation läuft bis `Strg+C`;
die Pygame-Tasten gelten hier nicht. Die Wand bleibt nach dem Beenden stehen.
Starte nur eine Python-Anzeige gleichzeitig. Beende vor einem Wechsel zum
Debugger die laufende Anzeige, nicht das Luanti-Fenster.

Die Szene ersetzt bei jedem Start alle Blöcke im Gebiet von etwa 110 Blöcken
westlich bis 190 östlich und 30 südlich bis 150 nördlich von dir, vom
Untergrund bis zur Höhe y=300. Ein verschneiter Bergkamm am hinteren Rand und
das Meer bis zur Sichtweite verdecken das Gelände der Welt dahinter; verwende
deshalb eine Testwelt. Für einen eigenen
Standort ohne Szene gib `--luanti-origin X Y Z` an (linke obere Ecke, von der
Seite mit kleinerem Z aus gesehen). Die Konsole gibt beide Ecken aus. Die
Fläche muss aus Luft oder den Anzeigeblöcken bestehen; die Ausgabe ersetzt die
Blöcke auf der Wandfläche. Bei Verbindungsproblemen hilft
`miney check`; nach der Sitzung stoppt `miney stop` den lokalen Server.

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
