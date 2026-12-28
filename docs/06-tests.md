# Schicht 6: Tests (`tests/`)

`pytest` im Projektordner führt alles aus (`pytest.ini` setzt den Suchpfad auf
den Projektordner). Anzeige- und Anwendungstests laufen ohne Fenster mit
`SDL_VIDEODRIVER=dummy`.

| Datei | Prüft |
|---|---|
| `test_assembler.py` | Kommentare, Leerzeilen, Gross-/Kleinschreibung, Leerzeichen, Zeilennummern, je ein Fehlerfall mit Zeilennummer, Grenzwerte |
| `test_gpu.py` | jeder Befehl einzeln inkl. Grenzfälle (`ADD`-Überlauf, `LT`/`GT`/`EQ` bei Gleichheit, `NOT` von 0 und 255), Lesen über alle Ränder, Startwerte 0, unverändertes Eingabebild, ohne `OUT` alles 0 |
| `test_integration.py` | Shader-Datei -> Assembler -> GPU gegen eine unabhängige Python-Umsetzung von Game of Life: alle 512 Nachbarschaften in Mitte und Ecke, Grenzwerte 127/128, 20 Zufallsbilder x 50 Generationen, Blinker, Glider (64 Generationen), Invert zweimal |
| `test_display.py` | jede der 256 LEDs ist an `led_center` heller als alle anderen (fängt vertauschte Achsen und Spiegelungen), `Fader` |
| `test_main.py` | LED-Test: Reihenfolge und Dauer bei 60 FPS, Pause und Weiterlaufen; Bedienung; Fehlermeldung bei kaputtem Shader |

Die Vergleichsregel in `test_integration.py` benutzt weder `arch/gpu.py` noch
`gol.hnyh27.asm`, sodass ein Fehler in einer der beiden Seiten auffällt.
