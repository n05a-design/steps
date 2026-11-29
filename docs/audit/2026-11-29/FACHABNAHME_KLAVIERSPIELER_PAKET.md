# STEPS – Verständliche Fachprüfpakete für Klavierspieler & Fachprüfer (2026-11-29)

**Hinweis:** Dieses Dokument übersetzt die offenen musikalischen Entscheidungen in eine klare, am Klavier nachvollziehbare Sprache. **Keine dieser Fragen wurde von einer KI vorab entschieden.** Wo eine unabhängige Expertenabnahme (Musiker/Musiklehrer/Musikwissenschaftler) zwingend ist, ist dies ausdrücklich markiert.

---

## 1. Sus2 vs. Sus4 – Welcher Ton ist der „Chef“ (Grundton)?
- **Hintergrund (`AST-inversion-85-13-INTEGER`):** Spiele auf dem Klavier die drei Töne **C – D – G**.
- **Warum es zwei gültige Antworten gibt:**
  - Von **C** aus gedacht ist das **Csus2** (C, große Sekunde D, Quinte G).
  - Von **G** aus gedacht (umgestellt als G – C – D) ist das **Gsus4** (G, Quarte C, Quinte D).
- **Entscheidungsfrage:**
  1. Soll STEPS bei `C – D – G` (mit C im Bass) **Csus2** als Hauptvorschlag zeigen und **Gsus4/C** als Alternative?
  2. Muss STEPS immer **beide** gültigen Deutungen sichtbar halten?
- **Erforderliche Abnahme:** Unabhängiger Musiker / Musiklehrer (Fachfreigabe).

## 2. Musikalische Mehrdeutigkeit (Beispiel `C6` vs. `Am7/C`)
- **Am Klavier:** Spiele **C3 – E3 – G3 – A3** (MIDI 48, 52, 55, 57).
- **Was STEPS ausgibt:** Beide exakten Kandidaten `C6` und `Am7/C`.
- **Warum das wichtig ist:** Ohne Kontext (z. B. vorherige/nächste Akkorde) sind beide Namen musikalisch richtig.
- **Prüfkriterium:** Sind beide Namen inkl. Basston am Klavier verständlich erklärt?
- **Erforderliche Abnahme:** Unabhängiger Musiker (`MVVE21-J03`).

## 3. Sechs vorläufige Akkordkonventionen
- **Was geprüft wird:** Wie STEPS bestimmte Akkordsymbole, Auslassungen (z. B. fehlende Quinte bei `C7#11/F#`) und Erweiterungen benennt und von externen Bibliotheken (`music21`, `Tonal`) abgrenzt.
- **Prüfkriterium:** Stimmen die sechs dokumentierten Konventionen mit der gewünschten Praxis-Notation für Klavierspieler überein?
- **Erforderliche Abnahme:** Fachreview Musiktheorie / Produkt-Owner.

## 4. Spielbarkeit von Voicings (`KB-M12-PLAYABILITY`)
- **Am Klavier:** Spiele zwei notierte Akkordfolgen (u. a. `Dm7 – G7 – Cmaj7` als `D–F–A–C`, `G–F–H–D`, `C–G–H–E`) im vorgegebenen Tempo, auch mit kleinerer Handspanne.
- **Warum ein Computer allein nicht reicht:** Ein kleiner mathematischer Tonabstand (niedrige L1-Distanz) kann trotzdem unbequem zu greifen sein (z. B. unangenehme Daumen-/Fingerlage).
- **Prüfkriterium:** Handspanne, Fingersatz, Tempo und mindestens ein Fall mit niedriger L1-Distanz aber unbequemer Lage dokumentieren.
- **Erforderliche Abnahme:** Unabhängiger Klavierspieler / Klavierlehrer.

## 5. Wahrnehmung tonaler Zentren (`KB-M09-LOOP-HEAR`)
- **Am Klavier / Hörprobe:** Dieselbe viertaktige Akkordschleife (Axis-Progression `C – G – Am – F`) kann je nach Melodie und Phrasierung eher nach **C-Dur** oder eher nach **a-Moll** klingen.
- **Prüfkriterium:** Zwei Aufnahmen derselben Akkordfolge mit unterschiedlicher Melodie/Phrasierung verblindet vorspielen und den Höreindruck protokollieren (abweichende Urteile ausdrücklich erhalten).
- **Erforderliche Abnahme:** Unabhängiger Musiker / Hörer.

## 6. Metrum und rhythmische Gruppierung (`KB-M08-METER`)
- **Am Klavier / Hörprobe:** Zwölf gleichmäßige Pulse können als **ein 12/8-Takt** oder als **zwei 6/8-Takte** gehört werden – allein die Anzahl „12“ legt die Taktgrenze nicht fest.
- **Prüfkriterium:** Vorhandene Hörproben vergleichen, wahrgenommene Taktanfänge und Akzente protokollieren.
- **Erforderliche Abnahme:** Unabhängiger Musiker / Musiklehrer.

## 7. Übersicht der 10 weiterhin gesperrten Release-Bereiche
`theory-core` und `midi-export` sind technisch `READY`. Die folgenden 10 Bereiche bleiben **`BLOCKED`**, bis die jeweiligen Fach-, Praxis-, DAW- oder Rechteabnahmen vorliegen (Details in `docs/audit/2026-11-28/MVVE_FACHABNAHME.md`):
1. `desktop-voicing` (Spielprobe inkl. `KB-M12-PLAYABILITY`)
2. `keyboard` (Rollen-/Generalbassanzeige, `MVVE21-J02`)
3. `recognition` (Mehrdeutige Kandidaten, `MVVE21-J03`)
4. `keyboard-practice` (Pädagogische Einzelprüfung der 6 Übungen, `MVVE21-J04`)
5. `musical-integration` (Projekt-Workflow + MIDI-Export-Vertrag, `MVVE21-J05` / `J05b`)
6. `recommendations` (Modellregel vs. Literaturreferenz vs. Vorschlag, `MVVE21-J06`)
7. `learning-pilot` (Pilot-Claims inkl. `KB-M09-LOOP-HEAR`, `MVVE21-J07`)
8. `knowledge-adapter` (13 offene Abdeckungsfälle + Fachprüfung, `MVVE21-J08`)
9. `harmony-coach` (Echte Modellläufe `COACH-01`..`12` + blinde Bewertung, `MVVE21-J09`)
10. `research-library` (10 historische Original-/Rechtefälle, `KB-SRC-033`, `KB-GRAPH-NODES`, `MVVE21-J10`)
