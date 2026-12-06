# STEPS – Entwicklungspaket „Tulip-Chords“

**Produktkonzept · Funktionsarchitektur · Integration in die Chord Progression · Entwicklungsroadmap**  
**Stand:** 06.12.2026  
**Status:** Konzeptvorschlag / PROPOSED – keine Implementierungs- oder Architekturfreigabe  
**Modul-ID (Vorschlag):** `tulip_chords`

> Dieses Dokument ist die Markdown-Fassung des im Chat erstellten Entwicklungsgutachtens. Interaktive Ansichten sind als Tabellen, Beispiele und textuelle Architekturskizzen dargestellt. Es ist keine erneute Orchid-Recherche und kein Audit des aktuellen GitHub-Stands.

## Zusammenfassung

Tulip-Chords soll als eigenständiges, natives Funktionspaket und permanenter Reiter innerhalb von Steps ein interaktives harmonisches Instrument bereitstellen. Ziel ist nicht die vollständige Kopie von Orchid V oder Orchid ORC–1, sondern die Verbindung ihrer kreativen Interaktionsprinzipien mit der bestehenden Musiktheorie, Akkordlogik, Stimmführung, Harmonic Map, dem Instrument Dock und dem Chord-Progression-Editor von Steps.

**Tulip-Chords wird zum Instrument. Chord Progression bleibt die Kompositionsumgebung. Die Theory Engine bleibt die gemeinsame musikalische Grundlage.**

Produktleitbild: **Play. Explore. Understand. Compose.**

Ein spielbares harmonisches Instrument, das musikalische Ideen unmittelbar in bearbeitbare Akkordfolgen überführt.

## 1. Strategische Einordnung

Ein großer Teil der allgemeinen musikalischen Funktionalitäten von Orchid lässt sich grundsätzlich mit den vorhandenen und geplanten Architekturbausteinen von Steps realisieren. Steps verfügt über Verträge für Akkorddefinitionen, Voicings, harmonische Deutungen, MIDI-Export und eine vorgeschlagene zentrale Keyboard-Domäne. Der tatsächliche Implementierungsstand ist vor Entwicklungsbeginn zu verifizieren.

Relevante Interaktionsprinzipien sind die Kombination von Akkordtypen und Grundtönen, die Bedienung über Maus, Computertastatur und MIDI-Controller, tonartbezogene Akkordgenerierung sowie registerabhängige Eingabefunktionen. Diese sollen eigenständig auf Basis der Steps-Engine realisiert werden.

| Produktebene | Orchid | Tulip-Chords – Zielbild |
|---|---|---|
| Akkorderzeugung | Interaktives Instrument | Interaktives Instrument mit Theoriebezug |
| Harmonik | Kreative Exploration | Exploration und kontextuelle Analyse |
| Voicing | Performance-orientiert | Performance und Stimmführungsoptimierung |
| Akkordfolgen | Spielen und Aufzeichnen | Spielen, Aufzeichnen, Analysieren und Editieren |
| Wissensvermittlung | Untergeordnet | Integraler Bestandteil |
| Klangerzeugung | Eigene Synthese | Gemeinsames Steps-Audio-/MIDI-System |
| Erweiterbarkeit | Proprietär | Open Source |
| Benutzeroberfläche | Eigenständiges Instrument | Integration in Glide Shell und Bento |

Der Mehrwert entsteht nicht durch einen zusätzlichen Akkordgenerator, sondern durch die Verbindung der vorhandenen Steps-Funktionalitäten in einem musikalisch unmittelbar benutzbaren Workspace.

## 2. Definition des Entwicklungspakets

| Eigenschaft | Spezifikation |
|---|---|
| Paket-Titel | Tulip-Chords |
| Modul-ID | `tulip_chords` |
| Produktzugehörigkeit | Steps |
| Modultyp | Nativer, permanenter Workspace-Reiter |
| Kategorie | Composition & Harmony |
| Primärfunktion | Interaktive Akkordgenerierung |
| Sekundärfunktion | Harmonische Exploration und Performance |
| Integration | Chord Progression, Instrument Dock, Theory Engine, Harmonic Map |
| Eingabemethoden | Maus, Computertastatur, später MIDI-Keyboard |
| Ausgabe | MIDI-Datei, später Live-MIDI und Audio |
| Lizenz | MPL-2.0 für Code, CC BY 4.0 für eigene Wissensdaten gemäß ADR-004 |
| Entwicklungsstatus | Konzeptvorschlag |

### 2.1 Architekturprinzip

Tulip-Chords ist eine alternative interaktive Arbeitsoberfläche für dieselben musikalischen Domänenobjekte, die Steps ohnehin verwendet. Ein erzeugter Akkord muss auch im Progression-Editor, in der Harmonic Map, im Instrument Dock und in der Stimmführungsanalyse als dasselbe musikalische Objekt verarbeitet werden. Keine zweite Akkordbibliothek, kein zweiter Projektzustand.

```text
STEPS – Glide Shell Framework
  Navigation · Workspace · Theme · Commands · Einstellungen
    ├── Dashboard
    ├── Chord Progression
    ├── Tulip-Chords
    ├── Harmonic Map
    ├── Voice Leading
    └── Weitere Module
                 ↕
Gemeinsamer Progression Session Controller
  Projektzustand · Undo/Redo · Selektion · Timeline
                 ↕
  Theory Engine     | Keyboard Domain
  Voicing Engine    | Performance Engine (geplant)
                 ↓
  MIDI-Export | Live-MIDI* | Audio Preview*
```

\* Echtzeitfunktionen unterliegen einer gesonderten Architekturfreigabe. Die Trennung von Glide-Infrastruktur und musikalischer Fachlogik folgt ADR-003; die gemeinsame Keyboard-Domäne orientiert sich an ADR-018 (im bereitgestellten Stand vorgeschlagen).

## 3. Integrationspotenzial der Orchid-Funktionalitäten

Qualitative Architektur- und Produktbewertung, keine gemessenen Fertigstellungsgrade oder Aufwandsschätzungen.

| Funktionsbereich | Integrationspotenzial (qualitativ) |
|---|---|
| Akkordgenerierung | Sehr hoch |
| Musiktheorie und harmonische Logik | Sehr hoch |
| Chord Progression und Arrangement | Sehr hoch |
| Voicing und Stimmführung | Sehr hoch |
| Tonarten und Modi | Sehr hoch |
| Virtuelles Instrument | Hoch |
| Performance und Arpeggios | Hoch |
| MIDI-Controller und DAW-Anbindung | Hoch, mit Freigabe |
| Loop Recording und Overdub | Mittel |
| Eigene Synthese und Sounddesign | Geringe Priorität |
| VST3- und AU-Plugin | Separates Vorhaben |

### 3.1 Funktionale Übernahmematrix

| Funktion | Integration in Tulip-Chords | Priorität |
|---|---|---|
| Root Note Selection | Grundtonauswahl und Akkord-Pads | P1 |
| Chord Quality | Akkordqualitäten aus dem Steps-Katalog | P1 |
| Chord Modifiers | Erweiterungen und Alterationen | P1 |
| Key Mode | Tonart- und modusbezogene Akkordauswahl | P1 |
| Voicing | Umkehrungen, Lagen, Register, konkrete Noten | P1 |
| Bass Control | Grundton, Slash-Bass, Pedalton | P1 |
| Geek Out Mode | Kontextbezogener Theory Inspector | P1 |
| Chord Capture | Übernahme in die Chord Progression | P1 |
| Computer Keyboard | QWERTZ, QWERTY und frei definierbare Eingaben | P1 |
| Chord Latching | Gehaltene Akkorde | P2 |
| Play Styles | Eigene Eingabe- und Interaktionsmodi | P2 |
| Chord Octave | Konfigurierbare Eingabezonen nach IP-Prüfung | P2 |
| Strum | Zeitversetzter Akkordanschlag | P2 |
| Arpeggiator | Zeitliche Auflösung in Einzelnoten | P2 |
| Slop / Humanize | Kontrollierte Timing- und Velocity-Variation | P2 |
| Harp | Individuell gestaltete melodische Akkordmuster | P2 |
| Pattern Mode | Rhythmische Performance-Patterns | P2 |
| Physical MIDI Input | MIDI-Keyboard und Controller | P2 |
| MIDI Learn | Individuelles Controller-Mapping | P2 |
| Virtual MIDI Output | Live-Anbindung an eine DAW | P2 |
| Loop Recording | Aufnahme harmonischer Ideen | P3 |
| Overdub | Ergänzung weiterer musikalischer Ebenen | P3 |
| Presets | Eigene Voicing- und Performance-Presets | P3 |
| Drum Mode | Spätere Integration der Steps-Drum-Domäne | P3 |
| Pistil Synthese | Kein direkter Nachbau | Ausgeschlossen |
| Orchid V Plugin | Kein Bestandteil des ersten Pakets | Separat |

P1 = harmonischer Kern; P2 = interaktive Performance-Erweiterung; P3 = langfristiger Ausbau. Echtzeit- und IP-relevante Funktionen bleiben unabhängig von der Priorisierung freigabepflichtig.

## 4. Aufbau des Tulip-Chords-Reiters

Tulip-Chords ist als Instrumenten-Workspace, nicht als weitere klassische Verwaltungs- oder Analyseansicht zu gestalten. Die Oberfläche nutzt die vorhandene Glide-Shell-Navigation und das Bento-Box-System. Zusammengehörige Instrumentenfunktionen bilden einen gemeinsamen visuellen und funktionalen Arbeitsbereich; nicht jede Funktion benötigt eine eigene Kachel.

### 4.1 UI-Konzept (statische Fassung)

```text
Tulip-Chords · Harmony Performance Studio
Projekt | Tempo | Tonart/Modus | Transport

Aktueller Akkord: Cmaj7
Noten: C3 · E3 · G3 · B3       Bass: C2

Grundton:   C  C♯  D  E♭  E  F  F♯  G  A♭  A  B♭  B
Qualität:   Dur | Moll | Dim | Aug | Sus2 | Sus4
Erweiterung: keine | 6 | 7 | maj7 | 9 | add9 | …
Voicing:    Grundstellung / Rotation / Register / Lage
Bass:       Grundton / Slash-Bass / Pedalton

Performance: Direct | Strum | Arp | Pattern
Gemeinsames Instrument Dock (Notenvorschau)

Progression: [Cmaj7] [Am7] [Dm7] [G7]
Aktionen: Vorschau | Zur Progression | Undo | Redo

Theory Inspector: Intervalle, Stufe, Funktion, Alternativen
```

Die ursprüngliche Chat-Demonstration verwendete vereinfachte Akkordlogik und eine lokale Ideenablage ohne Audio oder tatsächliche Performance-Verarbeitung. Sie war kein produktiver Steps-Code und kein musikalischer Prüfnachweis. Die statische Fassung zeigt die beabsichtigte Bedienstruktur, nicht die genaue Darstellung des Prototyps.

### 4.2 Funktionsbereiche

| Bento-Bereich | Inhalt | Position |
|---|---|---|
| Session Header | Projekt, Tempo, Tonart, Modus, Transport | Oben |
| Chord Designer | Grundton, Qualität, Erweiterungen, Alterationen | Zentral |
| Chord Display | Akkordname, Noten, Stufe und Funktion | Zentral |
| Voicing Controls | Umkehrung, Register, Spannweite, Voicing-Typ | Neben Akkordsteuerung |
| Bass Controls | Bassnote, Register, Bassverhalten | Neben Voicing |
| Performance Controls | Anschlag, Arpeggios, Patterns | Unterhalb |
| Instrument Dock | Gemeinsames interaktives Keyboard | Unten |
| Progression Capture | Akkordfolge, Dauer und Reihenfolge | Unterhalb des Designers |
| Theory Inspector | Intervalle, Stimmführung, harmonische Analyse | Rechts |
| Harmonic Explorer | Verwandte Akkorde und Folgemöglichkeiten | Einklappbar |

Das Instrument Dock wird wiederverwendet. Keine unabhängige Keyboard-Instanz mit eigenem musikalischem Zustand pro Reiter.

### 4.3 Drei Komplexitätsebenen

| Ebene | Inhalt |
|---|---|
| Play | Grundton, Akkordqualität, Tonart, Voicing und Übernahme in die Progression. |
| Advanced | Erweiterungen, Alterationen, Bassführung, konkrete Voicings, Arpeggios, Patterns und MIDI-Mapping. |
| Theory | Intervallstruktur, harmonische Funktionen, alternative Deutungen, Skalenbezüge, Substitutionen und Stimmführungsanalyse. |

Die Ebenen sind Darstellungs- und Interaktionsprofile desselben Instruments. Ein Wechsel darf keinen Akkord zurücksetzen oder eine laufende Komposition verändern.

## 5. Tulip-Chords – Chord Engine

### 5.1 Akkordqualitäten und Erweiterungen

| Kategorie | Zielumfang |
|---|---|
| Dreiklänge | Maj, Min, Dim, Aug |
| Suspended | Sus2, Sus4 |
| Power Chords | 5 |
| Sextakkorde | 6, m6 |
| Septakkorde | maj7, 7, m7, mMaj7, dim7, m7♭5 |
| Erweiterte Akkorde | 9, 11, 13, maj9, m9, maj13 und weitere unterstützte Formen |
| Added Notes | add2, add4, add9, add11 |
| Alterationen | ♭5, ♯5, ♭9, ♯9, ♯11, ♭13 |
| Auslassungen | no3, no5, omit |
| Slash Chords | Frei definierbare Bassnote |
| Altered Dominants | 7alt mit expliziter Voicing-Auswahl |
| Weitere Strukturen | Quartale Harmonik, Cluster, Polychords als spätere Erweiterung |

Nur tatsächlich unterstützte und fachlich geprüfte Akkordformen dürfen in der produktiven Oberfläche angeboten werden. Der Katalog ist ein Zielumfang, keine Bestätigung bereits vorhandener Templates.

### 5.2 Semantische Kombinationslogik

| Eingabe | Ergebnis |
|---|---|
| C + Dur | C |
| C + Dur + kleine Septime | C7 |
| C + Dur + große Septime | Cmaj7 |
| C + Moll + kleine Septime | Cm7 |
| C + Moll + große Septime | Cm(maj7) |
| C + Dur + None ohne Septime | Cadd9 |
| C + Dur + kleine Septime + None | C9 |
| C + Dur + große Septime + None | Cmaj9 |
| C + Sus4 + kleine Septime | C7sus4 |
| C + Dim + kleine Septime | Cm7♭5 |

Regeln aus der kanonischen Akkorddefinition ableiten. Unzulässige oder mehrdeutige Kombinationen dürfen nicht stillschweigend in andere Akkorde umgewandelt werden. ADR-015 (Intervalle, add2/add9, Voicing, Notation) und ADR-016 (alterierte Dominanten) sind verbindlich, auch wenn ihre Umsetzung im bereitgestellten Stand noch offen ist.

### 5.3 Akkord- und Intervallmodell

Beispiel Cmaj9:

| Ebene | Wert |
|---|---|
| Harmonische Intervalle | 0, 4, 7, 11, 14 |
| Abgeleitete Tonklassen | 0, 4, 7, 11, 2 |
| Konkretes Voicing | C3 – E3 – G3 – B3 – D4 |
| Separater Bass | C2 |

Harmonische Struktur, konkrete Lage, Schreibweise und Performance sind getrennte Ebenen. Ein Cmaj9 kann als Blockakkord, Arpeggio oder Pattern ausgegeben werden, ohne seine harmonische Identität zu verändern.

## 6. Key Mode – tonartbasierte Komposition

Das Harmonic Context System soll neben zur Skala passenden Akkorden auch Funktionen, Stufen und Beziehungen sichtbar und bearbeitbar machen.

### 6.1 Harmonic Context Modes

| Modus | Verhalten |
|---|---|
| Chromatic | Alle Grundtöne und unterstützten Akkorde |
| Diatonic | Automatisch aus der Skala gebildete Akkorde |
| Scale Lock | Nur Akkorde, deren Töne in der Skala liegen |
| Guided | Empfehlungen, aber freie Abweichungen |
| Modal | Komposition innerhalb eines gewählten Modus |
| Borrowed | Akkorde aus parallelen Tonarten und Modi |
| Functional | Vorschläge anhand harmonischer Funktionen |
| Custom | Benutzerdefinierte Tonvorräte |

Diatonic erzeugt zur jeweiligen Stufe passende Akkorde; Scale Lock überprüft auch bei manuellen Erweiterungen sämtliche Akkordtöne.

### 6.2 Diatonisches Instrument

Der Scale Explorer soll Tonika, Skala/Modus und Drei- bzw. Septakkorde auswählen lassen. Zielumfang: Ionisch, Dorisch, Phrygisch, Lydisch, Mixolydisch, Äolisch, Lokrisch, Harmonisch Moll und Melodisch Moll (aufwärts). Kontextgerechte Notenschreibweise aus der gemeinsamen Theory Engine verwenden.

Beispiel C-Dur:

| Stufe | Dreiklang | Septakkord | Noten des Septakkords |
|---|---|---|---|
| I | C | Cmaj7 | C E G B |
| ii | Dm | Dm7 | D F A C |
| iii | Em | Em7 | E G B D |
| IV | F | Fmaj7 | F A C E |
| V | G | G7 | G B D F |
| vi | Am | Am7 | A C E G |
| vii° | Bdim | Bm7♭5 | B D F A |

Notation im Beispiel international (B = H im Deutschen). Die interaktive Chat-Demonstration wird hier durch ein statisches Beispiel ersetzt.

### 6.3 Harmonic Map und Next Chord Explorer

Nach jedem ausgewählten Akkord sollen alternative Folgeakkorde angeboten werden. Priorisierung anhand gemeinsamer Töne, harmonischer Funktionen, Stimmführungsdistanzen oder modaler Beziehungen.

Beispielhafte Beziehungen zu Cmaj7 im Kontext C-Dur (keine berechnete Rangfolge):

| Kandidat | Kontext |
|---|---|
| Am7 | vi7 |
| Dm7 | ii7 |
| Fmaj7 | IVmaj7 |
| G7 | V7 |
| Fm | Modal Interchange (iv) |
| A7 | Sekundärdominante V7/ii |

Gemäß ADR-014 sind alternative Theorieperspektiven parallel zu erhalten und durch den gewählten StyleContext zu priorisieren. Empfehlungen sind keine allgemeingültigen musikalischen Regeln.

## 7. Tulip Voicing Engine

### 7.1 Vorgesehene Voicing-Verfahren

| Verfahren | Funktion |
|---|---|
| Close | Enge Lage |
| Open | Weite Lage |
| Inversion | Umkehrungen |
| Drop 2 | Absenkung der zweitobersten Stimme |
| Drop 3 | Absenkung der drittobersten Stimme |
| Rootless | Voicing ohne Grundton |
| Spread | Kontrollierte Verteilung über mehrere Oktaven |
| Shell | Reduktion auf charakteristische Akkordtöne |
| Voice Leading | Optimierung gegenüber dem vorhergehenden Akkord |
| Fixed Top Note | Festgelegte Oberstimme, soweit harmonisch möglich |
| Fixed Bass | Festgelegte Bassstimme |
| Custom | Manuell definiertes Voicing |

Vorhandene Verfahren inventarisieren; fehlende Verfahren im zentralen Voicing-Kern ergänzen, nicht ausschließlich in Tulip-Chords. Kein direkter Nachbau des proprietären Orchid-Voicing-Algorithmus.

### 7.2 Voice Leading

Beispiel einer stimmführungsorientierten Progression (kein Nachweis eines optimalen Voicings):

| Akkord | Konkrete Stimmen |
|---|---|
| Cmaj7 | C3 · E3 · G3 · B3 |
| Am7 | C3 · E3 · G3 · A3 |
| Dm7 | C3 · D3 · F3 · A3 |
| G7 | G2 · D3 · F3 · B3 |

Separat erzeugte Grundtonbässe sind nicht berücksichtigt.

Optimierungsziele:

- Minimale Bewegung zwischen Stimmen und Erhaltung gemeinsamer Töne.
- Begrenzung großer Intervallsprünge und unerwünschter Stimmkreuzungen.
- Berücksichtigung des Registers und Erhalt charakteristischer Akkordtöne und Alterationen.
- Stilabhängige Gewichtung theoretischer Regeln.
- Deterministische Reihenfolge gleichwertiger Kandidaten und nachvollziehbare Begründung.

Vorgeschlagener Algorithmus: Generierung zulässiger Voicing-Kandidaten, anschließend Bewertung anhand einer transparenten Kostenfunktion. ADR-018 beschreibt zunächst den Vergleich konkreter Voicings gleicher Stimmenanzahl. Vollständige Optimierung, insbesondere bei wechselnder Stimmenanzahl, ist zusätzliche Kernentwicklung.

## 8. Performance Engine

Akkordstruktur und zeitliche Interpretation werden getrennt. Eigenständig definierte Performance-Profile, keine Kopie werkseitiger Orchid-Patterns.

| Profil | Beispiel Cmaj7 über einen Takt |
|---|---|
| Direct | C, E, G, B gleichzeitig |
| Strum | C → E → G → B mit kurzem Zeitversatz |
| Arpeggio | C → E → G → B, rhythmisch wiederholt |
| Pattern | Rhythmisch organisierte Akkordanschläge |

### 8.1 Parameter

| Parameter | Funktion |
|---|---|
| Mode | Block, Strum, Arp, Pattern |
| Direction | Aufwärts, abwärts, alternierend, zufällig |
| Rate | Notenwertbezogene Geschwindigkeit |
| Gate | Verhältnis von Notendauer zu Raster |
| Swing | Rhythmische Verschiebung |
| Spread | Zeitabstand der Akkordtöne |
| Velocity | Anschlagstärke und Dynamik |
| Accent | Rhythmische Betonung |
| Humanize | Begrenzte Variation |
| Octave Range | Oktaverweiterung |
| Retrigger | Neustart oder Fortsetzung des Patterns |
| Sync | Synchronisation zum gemeinsamen Transport |
| Seed | Reproduzierbare Zufallsvariationen |

### 8.2 Architektur

```text
Harmonischer Akkord
        ↓
Konkretes Voicing
        ↓
Performance-Transformation
        ↓
Zeitlich organisierte Notenereignisse
        ↓
MIDI-Datei / Live-MIDI / Audio
```

Ein Profilwechsel verändert nicht die harmonische Akkorddefinition. Der bestehende deterministische MIDI-Standardexport gemäß ADR-017 bleibt unverändert. Performance-MIDI erhält einen explizit auswählbaren und separat geprüften Exportvertrag; keine ungefragten Humanize-, Velocity- oder Timing-Änderungen.

## 9. Integration in die Chord Progression

Tulip-Chords greift auf die aktive Chord Progression zu und stellt eine alternative Kompositionsmethode dar.

### 9.1 Interaktionsablauf

1. **Play:** Akkord mit Maus, Tastatur oder freigegebenem MIDI erzeugen.
2. **Preview:** Voicing, Bass und Theorie überprüfen.
3. **Explore:** Varianten und Folgeakkorde ausprobieren.
4. **Capture:** Akkord in die aktive Progression übernehmen.
5. **Arrange:** Position, Dauer und Reihenfolge bearbeiten.
6. **Perform:** Performance-Profil und Stimmführung anwenden.
7. **Export:** Akkordfolge oder freigegebene Performance als MIDI ausgeben.

### 9.2 Capture-Modi

| Modus | Verhalten |
|---|---|
| Preview Only | Spielen ohne Veränderung des Projekts (Standard) |
| Append | Akkord ans Ende setzen |
| Insert | Akkord an gewählter Timeline-Position einfügen |
| Replace | Ausgewählten Akkord ersetzen |
| Step Recording | Akkorde mit voreingestellter Länge erfassen |
| Live Recording | Akkorde inklusive gespielter Dauer erfassen |
| Loop Recording | Aufnahme innerhalb definierten Taktbereichs |
| Variation | Alternative Version der Progression erzeugen |

Live-/Loop-Recording benötigen eigene Echtzeit- und Transportverträge. Jede schreibende Aktion verwendet den bestehenden Progression Session Controller und ist rückgängig machbar.

### 9.3 Gemeinsamer Zustand

| Aktion in Tulip-Chords | Erwartetes Verhalten in Steps |
|---|---|
| Akkord übernehmen | Erscheint im Progression-Editor |
| Akkord im Editor auswählen | Tulip-Chords kann ihn zur Bearbeitung laden |
| Projekttonart ändern | Harmonic Context aktualisiert sich |
| Voicing ändern | Instrument Dock zeigt Vorschau |
| Akkord ersetzen | Timeline, Inspector und Analyse werden aktualisiert |
| Undo ausführen | Alle betroffenen Ansichten übernehmen vorherigen Zustand |
| Reiter wechseln | Projekt und Selektion bleiben erhalten |
| Projekt speichern | Progression und bestätigte Einstellungen werden gespeichert |

Reine Vorschaudaten werden nicht ungefragt in den Projektzustand übernommen. ADR-018 sieht bisher nur das undo-fähige Hinzufügen eines erkannten Akkords als schreibende Keyboard-Aktion vor; weitere Capture-Verträge sind zu beschließen.

## 10. Eingabesystem, Live-Audio und MIDI

### 10.1 Eingabegeräte

Alle Eingaben sollen dieselben musikalischen Commands über eine zentrale Abstraktion auslösen.

| Eingabe | Funktion |
|---|---|
| Maus | Auswahl und Triggern von Akkorden |
| QWERTZ | Standardbelegung für deutsche Tastaturen |
| QWERTY | Internationale Belegung |
| Custom Mapping | Benutzerdefinierte Tastenbelegung |
| MIDI Keyboard | Einzelnoten und freigegebene Akkord-Trigger |
| MIDI Pads | Akkord-Presets und Progression Steps |
| MIDI CC | Voicing, Velocity, Performance-Parameter |
| Sustain Pedal | Gehaltene Noten |
| MIDI Learn | Zuordnung externer Steuerelemente |

### 10.2 Eingabemodi

| Modus | Beschreibung |
|---|---|
| Note Mode | Einzelne Noten spielen |
| Chord Pad Mode | Vorbereitete Akkorde direkt auslösen |
| Scale Degree Mode | Diatonische Stufen auslösen |
| Progression Mode | Akkorde der aktiven Progression spielen |
| Latch Mode | Akkorde halten und gezielt ablösen |
| Explore Mode | Akkordvarianten vorhören und auswählen |

Ein konfigurierbarer Split zwischen Melodie- und Akkordbereichen bleibt eine spätere Erweiterung unter gesonderter IP-Prüfung.

### 10.3 Audio-Strategie

| Ausbaustufe | Ausgabe |
|---|---|
| A | Grafische Notenvorschau und MIDI-Dateiexport |
| B | Live-MIDI an externe Instrumente und DAWs |
| C | Einfache integrierte Klangvorschau |
| D | Lizenzgeprüfte Instrumente und Sound-Presets |
| E | Optionales eigenständiges Plugin-Produkt |

Kein eigener umfangreicher Synthesizer als Startvoraussetzung. Bevorzugte spätere Erweiterung: Live-MIDI, damit die Steps-Engine mit vorhandenen Instrumenten nutzbar wird. ADR-007 beschränkt v0.1 auf Dateiexport; ADR-019 ist im bereitgestellten Stand lediglich `proposed`. Produktive Treiberintegration erfordert Freigabe, Lizenzprüfung und native Plattformtests.

### 10.4 MIDI-Ausgabeebenen

| Ebene | Aufgabe |
|---|---|
| Chords | Unveränderte Akkordblöcke |
| Bass | Separate Bassführung |
| Performance | Strum, Arp, Pattern |
| Melody | Gespielte Einzelnoten |

Langfristiges Ziel: getrenntes Routing in Logic Pro, Ableton Live, Bitwig, Reaper oder FL Studio. Der bestehende SMF-Typ-1-Export mit 480 PPQ, Chords auf Kanal 1 und Bass auf Kanal 2 bleibt nach ADR-017 zunächst unverändert. Zusätzliche Ebenen sind eine zukünftige Erweiterung, keine bereits freigegebene Exportänderung.

## 11. Technische Modularchitektur

### 11.1 Vorgeschlagene Repository-Struktur

```text
src/steps/
  theory/                 # bestehender Harmoniekern
  keyboard/               # gemeinsame Instrumenten-Domäne
  progression/            # Session und Commands
  tulip_chords/           # ausschließlich Tulip-spezifische Workspace-Logik
  performance/            # neue gemeinsame Performance-Domäne
  ports/                  # Audio- und MIDI-Schnittstellen
  midi/                   # gemeinsamer MIDI-Export
app/ui/
  workspaces/tulip_chords/ # Reiter, Bento-Views, UI-Adapter
tests/
  tulip_chords/           # Modul- und Integrationsprüfungen
  performance/            # Timing- und Ereignisprüfungen
docs/
  product/tulip-chords/   # Produktdefinition und Roadmap
  architecture/           # Domänenverträge
  adr/                    # vorgeschlagene Entscheidungen (Bestandspfad prüfen)
```

Pfade und Namen sind Vorschläge; bestehende Repository-Konventionen haben Vorrang. Reine Musiklogik bleibt UI-unabhängig.

### 11.2 Domänenobjekte (Zielverträge)

| Objekt | Verantwortlichkeit |
|---|---|
| `TulipWorkspaceState` | Lokaler Zustand des Reiters |
| `ChordIntent` | Musikalische Eingabeabsicht |
| `HarmonicContext` | Tonika, Modus, Kontext, Einschränkungen |
| `ChordModifierState` | Gewählte Akkordmodifikationen |
| `TulipInputProfile` | Zuordnung von Eingaben zu Commands |
| `VoicingPolicy` | Lage und Auswahlstrategie |
| `BassPolicy` | Regeln für Bassführung |
| `PerformanceProfile` | Zeitliche Interpretation |
| `CapturePolicy` | Übernahme in die Progression |
| `TulipPreset` | Wiederverwendbare Konfiguration |

Gleichwertige vorhandene Strukturen wiederverwenden oder erweitern; keine Parallelmodelle.

### 11.3 Beispiel für ein Tulip-Preset

```json
{
  "schema_version": 1,
  "id": "tulip-jazz-001",
  "name": "Smooth Jazz",
  "harmonic_context": {
    "tonic": "C",
    "mode": "ionian",
    "constraint": "guided"
  },
  "chord_defaults": {"extension": "seventh"},
  "voicing": {
    "strategy": "voice_leading",
    "min_midi_note": 48,
    "max_midi_note": 72
  },
  "bass": {"mode": "root", "octave": 2},
  "performance": {
    "mode": "strum",
    "spread_ticks": 24,
    "velocity": 90,
    "humanize": false
  },
  "capture": {"mode": "append", "duration_ticks": 1920}
}
```

Konzeptionelles Beispiel, kein bestehendes freigegebenes Schema. Ein Preset speichert Konfiguration, keine zweite Projektprogression. ADR-006: ganzzahlige Schemaversionen, Testfixtures, atomare Speicherung und gegebenenfalls Migrationspfade.

## 12. Entwicklungspakete und Roadmap

Neun Pakete in drei Produktstufen. Der nachfolgende strategische Bericht ergänzt diese Roadmap um TC-PRE als vorbereitendes Paket.

| Stufe | ID | Titel |
|---|---|---|
| I – Foundation | TC-00 | Architecture & Integration Audit |
| I – Foundation | TC-01 | Workspace & Bento Integration |
| I – Foundation | TC-02 | Interactive Chord Engine |
| I – Foundation | TC-03 | Harmonic Context & Voicing |
| I – Foundation | TC-04 | Progression Capture |
| II – Performance | TC-05 | Performance Transformation Engine |
| II – Performance | TC-06 | Keyboard, Audio & Live-MIDI |
| III – Creative Studio | TC-07 | Recording, Presets & Advanced Exploration |
| III – Creative Studio | TC-08 | Product Integration & Release Qualification |

### TC-00 – Architecture & Integration Audit

Vor produktiver Entwicklung lokalen Entwicklungsstand vollständig mit GitHub abgleichen.

| Aufgabe | Ergebnis |
|---|---|
| Repository-Abgleich | Verifizierter Ausgangscommit |
| Roadmap-Abgleich | Keine konkurrierenden Entwicklungspakete |
| Theory Audit | Inventar vorhandener Akkordfunktionen |
| Keyboard Audit | Nutzbare Eingabe-, Preview- und ViewModel-Verträge |
| Progression Audit | Wiederverwendbare Commands und Transaktionen |
| Glide Audit | Aktuelle Shell-, Bento- und Design-Verträge |
| IP Audit | Dokumentierte Abgrenzung zu Orchid |
| ADR Review | Prüfung bestehender Entscheidungen |
| Test-Baseline | Reproduzierbarer Ausgangszustand |

Abschluss: Integrationsbericht, Feature-Gap-Matrix und Zuordnung zwischen Anforderungen und Implementierungen.

### TC-01 – Workspace & Bento Integration

Nativer Reiter mit Navigation, responsiven Layouts, Instrument Dock, Inspector, Lokalisierung, Theme-Wechsel, globalen Commands und Tastaturfokus. Glide Shell/Bento nicht mit produktspezifischer Akkordlogik belasten. Fehlende universelle Komponenten über die vorhandenen Framework-Entwicklungs- und Prüfprozesse ergänzen.

### TC-02 – Interactive Chord Engine

Chord Designer mit Grundtönen, Qualitäten, Erweiterungen, Alterationen, Notation, grafischer Keyboard-Vorschau und Validierung. Die bestehende Theory Engine ist die einzige fachliche Quelle für Akkorddefinitionen.

### TC-03 – Harmonic Context & Voicing

Skalen, Modi, diatonische Akkorde, Scale Lock, Harmonic Map, Bassführung und Voicing-Verfahren integrieren. Stimmführungsoptimierung und Theory Inspector ergänzen.

### TC-04 – Progression Capture

Aktive Progression mit Append, Insert, Replace, Step Recording, Auswahlzustand, Undo/Redo, Persistenz und bestehendem MIDI-Export verbinden. Nach Abschluss steht die erste vollständig integrierte Tulip-Chords-Produktstufe zur Verfügung, gegebenenfalls zunächst ohne Live-Audio.

### TC-05 – Performance Transformation Engine

Zentrale UI-unabhängige zeitliche Transformation von Akkorden in Notenereignisse. Direct, Strum und Arpeggio zuerst; danach Patterns und reproduzierbares Humanize.

### TC-06 – Keyboard, Audio & Live-MIDI

Eingabeprofile, frei konfigurierbare Tastenbelegung, MIDI-Learn, physische MIDI-Geräte, virtuelle Ausgänge und Live-Preview. Vor produktiver Treiberintegration Entscheidung zu ADR-019 und gegebenenfalls Nachfolgeentscheidung zu ADR-007.

### TC-07 – Recording, Presets & Advanced Exploration

Loop Recording, Overdub, Preset-Verwaltung, musikalische Variationsgenerierung und fortgeschrittene Interaktionsmodi. Drums bleiben ein separates Steps-Entwicklungsvorhaben gemäß ADR-013.

### TC-08 – Product Integration & Release Qualification

Ganzheitliche funktionale, musikalische, visuelle und technische Abnahme einschließlich nativer Plattformtests, Dokumentationsintegrität, Lizenzprüfung und Regressionen.

## 13. Funktions- und Abnahmekatalog

Checkliste zur späteren Abnahme. Unmarkiert bedeutet nicht, dass die Funktion im bestehenden Steps-Kern fehlt; kein Status wurde live überprüft.

- [ ] TC-REQ-001 – Gemeinsame Akkord-Engine ohne Duplikate
- [ ] TC-REQ-002 – Vollständige Unterstützung aller freigegebenen Chord Templates
- [ ] TC-REQ-003 – Korrekte Intervalle und Enharmonik
- [ ] TC-REQ-004 – Diatonische und chromatische Komposition
- [ ] TC-REQ-005 – Scale Lock und Kontextwechsel
- [ ] TC-REQ-006 – Konkrete Voicings und getrennte Bassführung
- [ ] TC-REQ-007 – Nachvollziehbare Stimmführungsvarianten
- [ ] TC-REQ-008 – Integration in die aktive Progression
- [ ] TC-REQ-009 – Gemeinsame Keyboard-Domäne und Instrument Dock
- [ ] TC-REQ-010 – Undo/Redo für sämtliche Projektänderungen
- [ ] TC-REQ-011 – Unveränderter Projektzustand bei Preview
- [ ] TC-REQ-012 – Deterministischer Standard-MIDI-Export
- [ ] TC-REQ-013 – Performance-Transformationen mit Tick-Tests
- [ ] TC-REQ-014 – Sichere Eingabe- und Note-off-Verarbeitung
- [ ] TC-REQ-015 – QWERTZ/QWERTY und Shortcut-Konfliktprüfung
- [ ] TC-REQ-016 – Glide Shell- und Bento-Konformität
- [ ] TC-REQ-017 – Responsive Ansichten und DPI-Prüfung
- [ ] TC-REQ-018 – Dark/Light Mode und Accessibility
- [ ] TC-REQ-019 – Persistenz, Migration und Rückfallstrategie
- [ ] TC-REQ-020 – IP-, Lizenz- und Markenfreigabe
- [ ] TC-REQ-021 – DAW-Abnahme und native Plattformtests
- [ ] TC-REQ-022 – Aktualisierte Roadmap, ADRs und Entwicklungsdokumentation

### 13.1 Musikalische Regressionstests

| Prüfgruppe | Referenzfälle |
|---|---|
| Akkordgenerierung | Alle zwölf Grundtöne und freigegebenen Templates |
| Notation | Cis, Es, Fis, H, B sowie internationale Schreibweisen |
| Intervalle | add2/add9, 9/11/13, alterierte Intervalle |
| Symmetrische Akkorde | dim7, aug und mehrdeutige Grundtöne |
| Bass | Slash Chords, Pedalton, Rootless |
| Voicing | Umkehrungen, DROP2, 13-Akkorde |
| Harmonic Context | Dur, Moll, Modi, Skalenwechsel |
| Stimmführung | Gemeinsame Töne und wechselnde Stimmenanzahlen |
| Performance | Note-on/off, Strum, Arp, Patterns |
| Recording | Aufnahmegrenzen, Quantisierung und Überlappungen |
| Zustandsintegrität | Preview, Capture, Undo/Redo, Reiterwechsel |
| MIDI-Sicherheit | Sustain, Fokusverlust, Geräteverlust, Panic |

Sämtliche Erweiterungen gegen die bestehende Repository-Testsuite prüfen. Bestehende Tests dürfen nicht lediglich angepasst oder entfernt werden, um eine fehlerhafte neue Implementierung zu akzeptieren.

## 14. Auswirkungen auf bestehende ADRs

Status gemäß bereitgestelltem Entscheidungsregister, nicht live gegen GitHub geprüft.

| ADR | Status | Auswirkung |
|---|---|---|
| ADR-001 | Accepted | Reiter innerhalb des bestehenden Hauptfensters |
| ADR-003 | Accepted | Fachlogik unabhängig von Glide |
| ADR-004 | Accepted | MPL-2.0, Rechteinventar und Markenprüfung |
| ADR-006 | Accepted | Versionierte JSON-Verträge |
| ADR-007 | Accepted | Live-Audio nicht automatisch freigegeben |
| ADR-013 | Accepted | Akkorde priorisieren, Drums zurückstellen (v2) |
| ADR-014 | Accepted | Kontextabhängige harmonische Deutungen |
| ADR-015 | Accepted, Umsetzung offen | Voicing- und Intervallregeln |
| ADR-016 | Accepted, Umsetzung offen | Alterierte Dominanten korrekt behandeln |
| ADR-017 | Accepted; technisch umgesetzt, DAW-Abnahme offen | Bestehenden MIDI-Export schützen |
| ADR-018 | Proposed | Gemeinsame Keyboard-Domäne verifizieren und freigeben |
| ADR-019 | Proposed | Audio- und MIDI-Entscheidung erforderlich |

### Neue vorgeschlagene Entscheidungen

- Tulip Workspace Integration: permanenter nativer Reiter.
- Shared Chord Interaction: gemeinsame Eingabe- und Akkord-Commands.
- Performance Domain Contract: Harmonik von zeitlicher Performance trennen.
- Progression Capture Contract: Vorschau und Projektänderungen strikt trennen.
- Real-time Music Architecture: gemeinsame Echtzeit- und Backend-Verträge.
- Intellectual Property: Eigenentwicklung und dokumentierte Schutzrechtsprüfung.

ADR-Nummern erst nach Repository-Abgleich vergeben. Alle neuen Entscheidungen bleiben bis zur Freigabe `proposed`.

## 15. Schutzrechte und Abgrenzung

Kein direkter Nachbau der proprietären OrChord-Engine. Im vorangegangenen Gutachten wurde EP4749613A1 als veröffentlichte europäische Patentanmeldung (27.05.2026) eingeordnet. Eine vollständige Schutzbereichs- und Rechtsstandsprüfung wurde nicht durchgeführt. Auch Eigenentwicklung und Open Source schließen mögliche Patentverletzungen nicht aus.

| Kategorie | Inhalt |
|---|---|
| Allgemeine musikalische Funktionen | Eigene Akkorddefinitionen, Skalen, Umkehrungen, klassische Voicing-Verfahren, Stufenharmonik, Progression-Editor, allgemeine Arpeggios und MIDI-Dateiexport. Keine pauschale rechtliche Freigabe. |
| Vor funktionsnaher Umsetzung gesondert prüfen | Kombination aus Grundton-Triggern, Akkordmodifikatoren und spezifischen Registeralgorithmen; Orchid-ähnliche Voicing-Steuerung und Akkordoktaven. |
| Ausgeschlossen | Proprietärer Quellcode, originale Firmware und Soundpresets, fremde Grafiken, Markenbestandteile und identische Nachbildung des Orchid-Interfaces. |

Paketname Tulip-Chords vor öffentlicher Veröffentlichung markenrechtlich überprüfen. Rechteinventar gemäß ADR-004 führen.

Prüfgrundlagen (Links aus dem bisherigen Gutachten, nicht erneut abgerufen):

- [EP4749613A1 – Europäische Patentanmeldung](https://patents.google.com/patent/EP4749613A1/en)
- [US20260155125A1 – US-Patentanmeldung](https://patents.google.com/patent/US20260155125A1/en)
- [Europäisches Patentregister](https://register.epo.org/)
- [DPMAregister](https://register.dpma.de/)

## 16. Dokumentation im Repository

Vorhandene Orchid-Recherche als externe Produktreferenz nutzen, nicht wiederholen. Vorgeschlagene Zielstruktur für den vollständigen Dokumentationsausbau:

| Dokument | Inhalt |
|---|---|
| `TULIP_CHORDS_OVERVIEW.md` | Produktdefinition und Abgrenzung |
| `TULIP_CHORDS_REQUIREMENTS.md` | Funktionskatalog |
| `TULIP_CHORDS_ARCHITECTURE.md` | Schnittstellen und Verantwortlichkeiten |
| `TULIP_CHORDS_UX_SPEC.md` | Workspace, Bento und Bedienlogik |
| `TULIP_CHORDS_ROADMAP.md` | TC-00 bis TC-08, später ergänzt um TC-PRE |
| `TULIP_CHORDS_TEST_PLAN.md` | Fachliche und technische Abnahme |
| `TULIP_CHORDS_TRACEABILITY.json` | Anforderungen, Implementierungen und Testnachweise |
| `TULIP_CHORDS_IP_REVIEW.md` | Schutzrechte und Eigenentwicklung |
| `TULIP_CHORDS_MANIFEST.json` | Modul-ID, Version, Fähigkeiten, Abhängigkeiten |

Die kleinere Einstiegsstruktur im zweiten Bericht ist als Vorstufe gedacht; keine parallelen Dokumentationsbäume erzeugen.

## 17. Langfristige Produktvision

**Tulip-Chords – An instrument for harmonic imagination.**  
Part of the STEPS ecosystem.

| Leitmotiv | Aufgabe |
|---|---|
| Play | Akkorde unmittelbar erleben |
| Explore | Neue Harmonien entdecken |
| Understand | Musikalische Beziehungen verstehen |
| Create | Eigene musikalische Werke entwickeln |

| Modul | Produktrolle |
|---|---|
| Dashboard | Orientierung und Einstieg |
| Tulip-Chords | Spielen und kreative Ideenfindung |
| Chord Progression | Komponieren und Arrangieren |
| Harmonic Map | Harmonische Zusammenhänge erkunden |
| Voice Leading Lab | Stimmführung analysieren und optimieren |
| Instrument Dock | Zentrale musikalische Interaktion |
| Theory & Learning | Musiktheorie verstehen |
| Drum Progression | Rhythmische Komposition |
| Export | Weiterverarbeitung in Musiksoftware |

## 18. Empfehlung, Quellenbasis und Einschränkungen

Tulip-Chords als strategisch wichtiges Produktpaket aufnehmen, nicht als Ersatz der Chord Progression. TC-00 bis TC-04 bilden die erste integrierte Produktstufe; TC-05 bis TC-08 ergänzen Performance, Live-MIDI, Audio, Recording und Presets. Eigener Synthesizer und VST3-/AU-Plugin sind keine Voraussetzung.

Der ergänzende Bericht zum strategischen Entwicklungsstart konkretisiert die vorgeschaltete Pre-Production TC-PRE sowie den Foundation-/Readiness-Gate.

### Quellenbasis

- Bereitgestellte Recherche: *Deep Research – Telepathic Instruments & Orchid*, 06.12.2026 (Anhang `Eingefügter Text(9).txt`), insbesondere Abschnitte 3–6, 9 und 11.
- [Orchid V – Produktseite](https://telepathicinstruments.com/products/orchid-v-plugin)
- [Orchid ORC–1 – Produktseite](https://telepathicinstruments.com/products/orchid-orc-1)
- [Telepathic Instruments – Support](https://support.telepathicinstruments.com/)
- [Voicing Engine and Inversions](https://support.telepathicinstruments.com/hc/en-us/articles/15292199149839-Voicing-Engine-and-Inversions) (Referenz aus der bereitgestellten Recherche)
- Steps-Projektunterlagen: `DECISION_REGISTER.md`, ADR-001, ADR-003, ADR-004, ADR-006, ADR-007, ADR-013 bis ADR-019, jeweils im bereitgestellten Stand.
- Patentverweise siehe Abschnitt 15.

### Transparenz

Der aktuelle GitHub- und lokale Repository-Stand wurde für das ursprüngliche Gutachten nicht neu geprüft. Die Orchid-Recherche und die bereitgestellten ADRs bilden die fachliche Grundlage. Das ursprüngliche Gutachten berichtete von ergänzender Verifikation ausgewählter Herstellerfunktionen; der direkte Abruf der Orchid-V-Produktseite und des vollständigen europäischen Patenttexts war dort nicht erfolgreich. Die Markdown-Fassung nimmt keine neue Quellenprüfung vor; flüchtige Chat-Zitationsmarker sind durch Quellenbasis und ADR-Kennungen ersetzt. Paketstruktur, UI-Konzeption, TC-Kennungen, Priorisierung und Ausbaustufen sind Vorschläge, keine beschlossenen Änderungen. Keine produktive Implementierung, keine neue Schutzrechtsfreigabe, keine Änderungen an Repository-Dateien oder ADRs.
