# Compiler (`compiler/`)

Der Compiler übersetzt Shader-Quelltext in zwei Stufen. Das Lark-Frontend
parst die Eingabe mit LALR und baut einen AST; das Backend prüft Namen,
Wertebereiche und Speicherbedarf und gibt Assemblertext aus.

```text
Quelltext -> compiler.parse -> AST -> compiler.generate -> Assemblertext
          -> assembler.assemble -> Instruktionsliste -> arch.gpu
```

`compile_source(source)` führt beide Compilerstufen aus. Compilerfehler sind
`CompileError` und enthalten bei Fehlern in einer Zuweisung deren Startzeile.

## Sprache

```text
vars:
n

code:
n = (pixel(-1,0) > 127) + (pixel(1,0) > 127);
result = n == 1 ? 255 : 0;
```

Der `vars:`-Block darf fehlen; `code:` und mindestens eine Zuweisung an
`result` sind erforderlich. Variablennamen werden deklariert, bevor sie
verwendet werden. `result` kann nicht als Variable deklariert oder gelesen
werden. Jede Zuweisung endet mit `;`; Kommentare beginnen mit `//`.

Alle Werte sind Bytes (0-255). Addition und Subtraktion laufen modulo 256.
`pixel(dx,dy)` verwendet feste Koordinaten von -15 bis 15. Vergleiche ergeben
0 oder 1. Der bedingte Ausdruck wertet logisch aus: ein Wert ungleich 0 wählt
den ersten Zweig. Operatorrangfolge, von schwach nach stark:

1. `? :`
2. `== != < > <= >=`
3. `|`
4. `&`
5. `+ -`
6. `~`

`<`, `>`, `<=` und `>=` benötigen eine Konstante auf einer Seite, weil die
GPU-Befehle nur gegen Konstanten vergleichen. `==` und `!=` akzeptieren zwei
Ausdrücke.

## Speicher und Grenzen

Variablen belegen je eine der vier Speicherzellen M0-M3 dauerhaft. Das Backend
plant temporäre Zwischenwerte mit einer Sethi-Ullman-Bedarfsfunktion und gibt
bei Platzmangel einen Compilerfehler aus. Variablenzellen werden nicht
wiederverwendet. Die Sprache hat keine Schleifen, Sprünge oder Funktionen.

## Kommandozeile

```powershell
python shaderc.py shaders/gol.hnyh27.scipt
python shaderc.py --ast shaders/gol.hnyh27.scipt
```

Der Shader-Lader in `main.py` kompiliert `.scipt` und `.shader` vor dem
Assemblieren; `.asm` wird direkt assembliert. Taste `3` lädt das
Game-of-Life-Quellprogramm und Taste `4` das Wellen-Quellprogramm.
