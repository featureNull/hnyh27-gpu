# Zielarchitektur (`arch/`)

Das Paket `arch` beschreibt die Mini-GPU, auf der Assemblerprogramme laufen:

- `instruction.py` definiert `Op` und das unveränderliche `Instruction`.
- `gpu.py` definiert Bildtyp und -größe und führt Instruktionslisten mit
  `run_pixel()` beziehungsweise `render()` aus.

Der Assembler erzeugt `Instruction`-Objekte, die GPU-Ausführung verarbeitet
diese Objekte. Die Architektur hängt nicht vom Assembler oder Compiler ab.
