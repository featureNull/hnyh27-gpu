# Schicht 2: GPU-Kern (`arch/gpu.py`)

**Aufgabe:** Ein assembliertes Programm pro Pixel ausführen und daraus das
nächste Bild berechnen. Kein pygame, kein NumPy.

```
list[Instruction] + Image  ->  render()  ->  neues Image
```

## Speicher

| Teil | Beschreibung |
|---|---|
| Bild | `Image = list[list[int]]`, 16x16, Zugriff `image[y][x]`, Werte 0 bis 255 |
| Zwischenspeicher | gleich gross, wird bei jedem `render` neu mit 0 angelegt |
| Pro Pixel | Akkumulatoren `a`, `b` und Hilfsbytes `m[0..3]`, alle starten bei 0 |

x läuft nach rechts, y nach unten.

## `run_pixel(program, image, x, y)`

Eine einfache Schleife über die Befehle mit `if`/`elif` auf `instruction.op`.
Rückgabewert ist der Wert des letzten `OUT` (ohne `OUT`: 0).

- **Relative Zugriffe:** `image[(y + dy) % 16][(x + dx) % 16]`. Der Rand läuft
  also auf der gegenüberliegenden Seite weiter (Torus).
- **Wertebereich:** `ADD` rechnet `mod 256`, `NOT` ist `255 - B`. Die
  Vergleiche `LT`, `GT`, `EQ` setzen B auf `w` oder 0 und lassen A unverändert.
- **Zustand:** `a`, `b` und `m` sind lokale Variablen und starten daher für
  jedes Pixel neu.

## `render(program, image)`

1. Zwischenspeicher mit 0 anlegen.
2. `run_pixel` für jedes Pixel aufrufen. Gelesen wird nur aus `image`,
   geschrieben nur in den Zwischenspeicher. Die Reihenfolge der Pixel spielt
   deshalb keine Rolle (wie bei einer echten GPU parallel möglich).
3. Zwischenspeicher als neues Bild zurückgeben. Das Eingabebild bleibt
   unverändert.

## Kosten

`render` führt 256 Pixel x Programmlänge Befehle aus. Das Game-of-Life-Programm
hat 47 Befehle, also etwa 12 000 Befehle pro Generation (gemessen: rund 3 ms).
Das reicht in Python locker für 60 Generationen pro Sekunde.
