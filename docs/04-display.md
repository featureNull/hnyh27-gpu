# Schicht 4: Anzeige (`display.py`)

**Aufgabe:** Ein `Image` (16x16 Helligkeiten) als hochwertige LED-Matrix im
Dunkeln zeichnen. Die Anzeige kennt die GPU nur über den Typ `Image`.

![LED-Matrix mit Glider](img/gol_glider.png)

## Öffentliche Funktionen

| Name | Zweck |
|---|---|
| `led_center(x, y)` | Mittelpunkt der LED in Fensterkoordinaten |
| `draw_matrix(surface, levels)` | zeichnet die Matrix (0 bis 255 pro LED) |
| `draw_status(surface, text)` | schlichte Statuszeile unter der Matrix |
| `prepare()` | berechnet alles Vorberechnete einmal (wird bei Bedarf automatisch aufgerufen) |
| `Fader` | weiches Ein- und Ausblenden der Helligkeiten |

## Geometrie

`PITCH = 34` Pixel Abstand, `MARGIN = 30` Pixel Plattenrand. Die Platine ist
604x604 Pixel, darunter folgt die Statuszeile (32 Pixel). Fenster:
`WIDTH x HEIGHT` = 604x636. x läuft nach rechts, y nach unten, genau wie im Bild
der GPU. Das prüft `tests/test_display.py` für alle 256 Positionen.

## Aussehen

- **Platine:** fast schwarz, abgerundeter Rahmen, feine Leiterbahnen zwischen
  den LED-Reihen, Lötpunkte an den Kreuzungen, Befestigungslöcher in den Ecken.
- **Ausgeschaltete LED:** dunkle, braune Linse mit Rand und kleinem Glanzpunkt.
  Sie ist in den Hintergrund eingebacken.
- **Eingeschaltete LED:** runder Kern, innen hell (gelblich-weiss), aussen kräftiges
  Bernstein.
- **Leuchthof:** weicher, warmer Verlauf (Gauss) über mehrere Nachbarn. Er wird
  additiv gezeichnet (`BLEND_RGB_ADD`), die Höfe benachbarter LEDs addieren sich also.

## Vorberechnung für 60 FPS

`prepare()` erzeugt einmal:

1. den Hintergrund samt aller ausgeschalteten Linsen (ein Bild),
2. den LED-Kern und den Leuchthof bei voller Helligkeit, per Pixelschleife,
3. daraus 256 Helligkeitsstufen von beiden, jeweils mit einer einzigen
   `BLEND_RGB_MULT`-Füllung.

Pro Bild blittet `draw_matrix` dann nur noch den Hintergrund und für jede
leuchtende LED zwei fertige Bilder. Zuerst kommen alle Kerne, dann alle Höfe.

## `Fader`

Reiner Anzeige-Effekt, das Bild der GPU ändert sich dadurch nicht.
`set_target(levels)` setzt das Ziel, `update(dt_ms)` bewegt jedes Pixel linear
darauf zu, mit `FADE_MS = 120` für den vollen Weg von 0 nach 255.
`set_target(levels, instant=True)` springt ohne Überblenden (genutzt nach dem
LED-Test).
