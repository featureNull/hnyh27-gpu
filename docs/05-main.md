# Schicht 5: Anwendung (`main.py`)

**Aufgabe:** Fenster, Eingaben, Zeitsteuerung und LED-Test. Verbindet die
Schichten: Shader laden -> GPU rechnet -> Anzeige zeichnet.

## Ablauf

```
main()
  App()                      Shader laden, Glider setzen
  Schleife mit 60 FPS:
      Ereignisse (Tasten, Maus)   -> App.handle_key / handle_click
      App.update(dt)              -> anzuzeigende Helligkeiten
      display.draw_matrix + draw_status
```

Die Pygame-Anzeige läuft mit 60 Bildern pro Sekunde. Generationen laufen davon
unabhängig mit 1 bis 60 pro Sekunde: `App.update` sammelt die vergangene Zeit
und ruft `step()` auf, sobald `1000 / Tempo` ms erreicht sind (höchstens 4
Schritte pro Bild, damit nach einem Hänger nichts aufholt).

## `App`

| Teil | Bedeutung |
|---|---|
| `image` | aktuelles GPU-Bild, Zustand der Simulation |
| `fader` | Anzeigewerte, blenden zum `image` hin |
| `shader`, `programs` | alle Shader werden beim Start assembliert |
| `generation`, `speed`, `paused` | Statuszeile |
| `led_test` | `None` oder laufender `LedTest` |

`step()` ruft `arch.gpu.render` mit dem Programm des gewählten Shaders auf und setzt
das Ziel des Faders. Neues Bild (R, C, G) setzt die Generation auf 0.
Ein Mausklick wird mit `(Pixel - MARGIN) // PITCH` auf eine LED abgebildet und
schaltet sie zwischen 0 und 255 um.

## Shader laden

`load_shader` löst Pfade relativ zu `main.py` auf. Bei einem `AssemblerError` oder `CompileError`
erscheint im Terminal `Fehler in <datei>: Zeile N: ...` und das Programm
beendet sich mit Code 1.

Dateien mit `.scipt` oder `.shader` werden zuerst kompiliert und danach
assembliert; `.asm` wird direkt assembliert. Die Taste `3` lädt den
Game-of-Life-Quellshader, Taste `4` den Wellen-Quellshader. Mit
`python main.py --waves` oder der VS-Code-Debug-Konfiguration **Wellen**
startet die Simulation mit mehreren verteilten Funken direkt im Wellen-Modus.

## LED-Test

![LED-Test](img/led_test.png)

`LedTest` liefert pro Bild die Helligkeiten:

1. Jede der 256 LEDs leuchtet einzeln, zeilenweise von links oben nach rechts
   unten, etwa 20 ms lang. Bei 60 FPS geht es pro Bild höchstens eine LED
   weiter, sodass jede LED mindestens ein Bild lang zu sehen ist.
2. Danach leuchten alle LEDs 600 ms gemeinsam.
3. Dann endet der Test.

Der Test umgeht den `Fader` (kein Überblenden). Solange er läuft, ist
Game of Life pausiert und Tasten ausser Esc sowie Mausklicks werden ignoriert. Danach springt die
Anzeige ohne Blende zum unveränderten Bild, und die Simulation läuft weiter.
`python main.py --led-test` startet direkt damit.

## Luanti-Ausgabe

`--display luanti` verwendet dieselben Frames aus `App.update`, ohne ein
Pygame-Fenster zu öffnen. Es fragt bis zu 20 Frames pro Sekunde ab und sendet
nach dem ersten Vollbild nur geänderte Blöcke in einem Miney-Aufruf. Für Game
of Life gilt Schwarz unter 128 und Weiß ab 128; `--waves` rundet auf sechs
Farbstufen. `--debug-display` überspringt `App` und zeigt stattdessen das
asymmetrische Eckmuster, den Laufpunkt und kurz eine komplett helle Wand.
Ohne `--luanti-origin` baut `build_scene` vorher per Lua-VoxelManip eine
Landschaft mit Bildschirmrahmen und stellt den Spieler davor.
Einrichtung und Startbefehle stehen in der [README](../README.md#anzeige-in-luanti-optional).

## Tasten

Siehe [README](../README.md#tasten).
