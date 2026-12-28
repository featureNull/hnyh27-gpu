# Schicht 3: Shader (`shaders/`)

**Aufgabe:** Das eigentliche Programm für die GPU, geschrieben in der
Assemblersprache. Es läuft einmal pro Pixel und gibt mit `OUT` dessen neuen
Wert aus.

## `gol.hnyh27.asm`: Conways Game of Life

Ein Pixel gilt ab Helligkeit 128 als lebendig. Die Ausgabe ist 255 (lebt) oder 0
(tot). Regel: Eine Zelle lebt, wenn sie genau 3 lebende Nachbarn hat, oder wenn
sie selbst lebt und genau 2 hat. Mit n = Zahl der lebenden Nachbarn und c = eigene
Zelle (0 oder 1) ist das gleichbedeutend mit `(n | c) == 3`.

Warum? Bei n = 3 ist `3 | c = 3` für beide Werte von c. Bei n = 2 ergibt
`2 | c` genau dann 3, wenn c = 1. Für alle anderen n ist `n | c` nicht 3.
(n = 7 ergibt zwar `7 | c = 7`, aber nie 3.)

### Aufbau

Jeder der 8 Nachbarn wird mit demselben Block gezählt:

```
LDA -1,-1     ; A = Nachbarpixel
GT 127,1      ; B = 1, wenn A > 127 (lebendig), sonst 0
LDM 0         ; A = bisherige Summe
ADD           ; B = Summe + B
STB 0         ; M0 = neue Summe
```

Danach wird die eigene Zelle gelesen und die Regel ausgewertet:

```
LDA 0,0
GT 127,1      ; B = c
LDM 0         ; A = n
OR            ; B = n | c
SWP           ; A = n | c
EQ 3,255      ; B = 255, wenn A == 3, sonst 0
OUT
```

Der Nachbar (0,0) wird nicht mitgezählt. Zugriffe über den Rand laufen modulo 16
weiter, das Spielfeld ist also ein Torus. Ein Glider braucht deshalb genau 64
Generationen, um wieder am Ausgangspunkt anzukommen.

### Registerbelegung

| Register | Inhalt |
|---|---|
| A | Nachbarpixel, dann Summe, dann `n \| c` |
| B | Lebend-Bit, dann Summe, am Ende das Ergebnis |
| M0 | laufende Zahl der lebenden Nachbarn |

## `invert.hnyh27.asm`

```
LDB 0,0       ; B = Pixel
NOT           ; B = 255 - B
OUT
```

Zweimal angewendet ergibt sich wieder das Ausgangsbild. Der Shader zeigt, dass
dieselbe GPU ohne Änderung ein ganz anderes Programm ausführen kann.
