# Terminologie und Notationskonventionen

Hier ist Platz für ein DE/EN-Glossar. Der aktuelle verbindliche Notationsvertrag liegt bei der API.

| Einstieg | Inhalt |
| --- | --- |
| [Notationsvertrag](../../docs/theory/API_VERTRAEGE.md) | Deutsch H/B, international B/B♭ und AUTO. |
| [Fachkonzepte](../concepts/README.md) | Begriffe in ihrem jeweiligen musikalischen Kontext. |

Neue Einträge mit Begriff, Sprachvariante, Definition, Beispiel und Fundstelle führen.

[Zur Bereichsübersicht](../README.md)

## Didaktische Entwürfe für die Headless-Musikfunktionen

Status: DRAFT_UNAPPROVED. Die Beispiele stammen aus STEPS-Berechnungen und synthetischen Demonstrationen. Quellenbezug und Herleitung sind jeweils angegeben. Der KnowledgeAdapter führt weiterhin seine bestehende, separat freigegebene Auswahl.

| DE / EN | Definition, Beispiel und Gegenprobe | Herleitung und Übung |
| --- | --- | --- |
| Tonhöhe, Tonklasse / pitch, pitch class | C4 und C5 haben verschiedene Höhen (MIDI 60 und 72) und dieselbe Tonklasse 0. Cis4 und Des4 klingen bei gleicher Stimmung gleich und können unterschiedlich geschrieben werden. | STEPS-Pitch-Arithmetik. Die Aufgaben notes und intervals üben Oktave und Schreibweise. |
| Grundton, Bass / root, bass | Der Grundton bestimmt die Akkordstruktur. Der Bass ist die tiefste realisierte Stimme. Cmaj7/E hat Grundton C und Bass E. Ein C im oberen Register bleibt Grundton. | STEPS-Rollenanalyse mit inspect_chord. Übung inversions. |
| Akkordton, Nichtakkordton / chord tone, non-chord tone | D4 zwischen C4 und E4 über C-Dur kann ein Durchgangston sein. Beim Wechsel auf Dm zählt das gehaltene D4 von der Wechselposition an zum neuen Akkord. | STEPS-Klassen und Zeitüberlappung mit analyze_melody. Die Stimmführung im genehmigten Beispiel verwendet einen jeweils konkret gewählten Ton und ein Register. [PROG-003](../concepts/progressions/REVIEWED_PROGRESSIONS.md) |
| Voicing, Umkehrung / voicing, inversion | C–E–G und C–G–E können mit gleichem C-Bass unterschiedliche Lagen bilden. Ein E-Bass kann dieselbe Akkordidentität in erster Umkehrung realisieren. | STEPS-Voicing- und Bassrollen. Aufgaben triads, inversions und voice_leading. |
| Skala, tonales Zentrum / scale, tonal center | C-Ionisch und D-Dorisch teilen einen Tonvorrat. Ein D-Pedal oder eine Phrase mit Ziel D kann eine andere Lesart unterstützen. | STEPS-ScaleDefinition und TonalCandidate. Aufgabe scales und öffentliche Schleifenprobe. |
| Puls, Metrum / beat, meter | 3/4 und 6/8 ergeben bei 480 PPQ je 1440 Ticks. Drei Viertelpulse liegen bei 0, 480, 960. Zwei zusammengesetzte Pulse eines üblichen 6/8 liegen bei 0 und 720. Eine Taktlänge allein trägt beide Deutungen. | STEPS-Zeitmodell, rationale Gruppierung und Aufgabe rhythm. |
| Rhythmus, Groove / rhythm, groove | Ein Onset bei 320 innerhalb eines Viertels mit 480 Ticks teilt das Viertel in 320 und 160 Ticks. Die Messung betrifft die konkrete Realisierung. Wahrnehmung, Dynamik und Stil benötigen weitere Nachweise. | STEPS-Rhythmusanalyse und synthetische Drum-Metrik. |
| Tonikalisierung, Modulation / tonicization, modulation | In etabliertem C-Dur kann E7→Am die Stufe vi vorübergehend hervorheben. Für eine stabile Verschiebung nach a-Moll braucht die Phrase zusätzliche Bestätigung. | STEPS-Funktionsheuristik und das im Kandidatenregister dokumentierte Beispiel EVAL-ALT-03. Aufgabe application als Kadenzmodell. |

[API und Notation](../../docs/theory/API.md) · [Ausführbare Beispiele und Grenzen](../../docs/audit/2026-11-30/ADVANCED_MUSIC_DEVELOPMENT.md)
