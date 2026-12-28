# Schicht 1: Assembler (`assembler/`)

**Aufgabe:** Text in eine Liste von `Instruction`-Objekten übersetzen.
Der Assembler kennt weder GPU noch Anzeige.

```
Quelltext (str)  ->  assemble()  ->  list[Instruction]
```

## Datentypen

| Name | Bedeutung |
|---|---|
| `Op` | Enum in `arch/instruction.py`, ein Eintrag pro Befehl (`SEA`, `LDA`, ..., `OUT`) |
| `Instruction` | unveränderlich in `arch/instruction.py`: `op`, `a1`, `a2`, `line` (Zeile im Quelltext, ab 1) |
| `AssemblerError` | Fehler mit Zeilennummer in der Meldung |

Nicht benutzte Argumente sind 0. `LDA 1,-1` wird zu `Instruction(Op.LDA, 1, -1, line)`,
`GT 127,1` zu `a1=127` (Schwelle) und `a2=1` (Ergebniswert).

## Ablauf von `assemble`

1. Quelltext mit `splitlines()` in Zeilen teilen und ab 1 nummerieren.
2. Pro Zeile alles ab `;` abschneiden, Leerraum entfernen, leere Zeilen
   überspringen. Weil zuerst nummeriert wird, stimmt `line` immer mit dem
   Quelltext überein.
3. Befehlsname gross schreiben und als `Op` nachschlagen.
4. Argumente an `,` trennen und gegen die Tabelle `_ARGUMENTS` prüfen.

## Argumenttabelle

Pro Befehl steht in `_ARGUMENTS` ein Tupel mit dem erlaubten Bereich jedes
Arguments. Die Länge des Tupels ist zugleich die Argumentanzahl.

| Argument | Bereich |
|---|---|
| Byte (`w`, `v`) | 0 bis 255 |
| Koordinate (`x`, `y`) | -15 bis 15 |
| Hilfsbyte (`i`) | 0 bis 3 |

## Fehler

Alle Meldungen sind deutsch und beginnen mit `Zeile N:`:

| Fall | Beispiel |
|---|---|
| unbekannter Befehl | `Zeile 2: unbekannter Befehl 'FOO'` |
| falsche Anzahl | `Zeile 3: SEA erwartet 1 Argument(e), gefunden 2` |
| keine Zahl | `Zeile 2: 'abc' ist keine Zahl` |
| ausserhalb | `Zeile 2: Wert 256 ausserhalb des Bereichs 0 bis 255` |

## Entwurfsentscheidungen

- Eine Tabelle statt vieler `if`-Zweige: ein neuer Befehl braucht einen
  `Op`-Eintrag und eine Tabellenzeile.
- Es gibt keine Labels, Makros oder Konstanten, weil die Sprache keine Sprünge
  kennt.
- `assembler` exportiert `assemble`, `AssemblerError`, `Op` und `Instruction`;
  das Instruktionsmodell gehört zur Zielarchitektur und wird auch von der
  GPU-Ausführung verwendet.
