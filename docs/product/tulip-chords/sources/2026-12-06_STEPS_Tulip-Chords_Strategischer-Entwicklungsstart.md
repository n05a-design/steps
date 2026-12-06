# STEPS – Strategischer Entwicklungsstart von Tulip-Chords

**Teilprojektplanung · Pre-Production · Entwicklungsabhängigkeiten · Readiness Gate · Copilot-/Codex-Auftrag**  
**Stand:** 06.12.2026  
**Status:** Planungsvorschlag / PROPOSED  
**Begleitdokument:** `2026-12-06_STEPS_Tulip-Chords_Entwicklungskonzept.md`

> Markdown-Fassung des zweiten Chat-Berichts. Interaktive Diagramme und Checklisten wurden in statische Markdown-Strukturen übertragen. Die Einschätzung zu E10/E11 basiert auf den im ursprünglichen Bericht herangezogenen Entwicklungsständen und ist nicht als live verifizierter GitHub-Status zu verstehen.

## Zusammenfassung

**Tulip-Chords bereits jetzt als offizielles Teilprojekt vorbereiten, aber mit der produktiven Implementierung erst auf einer stabilen gemeinsamen Steps-Grundlage beginnen.**

Der ursprüngliche Bericht ging von einem Entwicklungsstand E11, einem abgeschlossenen E10 und mehreren E11-Pull-Requests im Draft-Status aus. Eine kombinierte Integration war dort als nicht vollständig getestet beschrieben; Guided Composition, Tonartwahl, Folgeakkorde und fachliche Abnahmen galten als offene Punkte. Diese Aussagen sind vor Arbeitsbeginn anhand des tatsächlichen lokalen und entfernten Repository-Stands zu verifizieren; sie sind keine hier geprüften Tatsachen.

Gerade diese Funktionalitäten bilden später wesentliche Grundlagen von Tulip-Chords. Es ist kontraproduktiv, parallel eine neue zentrale Benutzeroberfläche zu entwickeln, wenn ihre gemeinsam genutzten Domänen, Zustände und Schnittstellen noch grundlegenden Veränderungen unterliegen.

Nicht das gesamte Produkt Steps muss fertig sein. Entscheidend ist die Stabilität der gemeinsam genutzten musikalischen Infrastruktur.

## 1. Empfohlene Entwicklungsreihenfolge

| Phase | Arbeitsschwerpunkt | Ergebnis |
|---|---|---|
| 1 – aktuell bzw. zu verifizieren | E11 und relevante bestehende Entwicklungspakete abschließen | Integration der offenen Pakete, Stabilisierung und gemeinsame Abnahme; parallel Tulip-Chords konzeptionell vorbereiten. |
| 2 | STEPS – Foundation Gate | Musikalische Domänen, Projektzustand, Schnittstellen und Framework-Integration absichern. |
| 3 | TC-00 – Tulip-Chords Integration Audit | Vorhandene Funktionen inventarisieren, Lücken identifizieren und technische Verträge festlegen. |
| 4 | TC-01 bis TC-04 – Tulip-Chords Foundation | Erste integrierte Version mit Akkordgenerierung, Voicing und Progression Capture. |
| 5 | TC-05 bis TC-08 – Performance & Creative Studio | Performance Engine, Live-MIDI, Audio, Recording, Presets und vollständige Produktintegration. |

```text
STEPS Core / E11 (tatsächlichen Stand prüfen)
   ├── Integration und Stabilisierung ──→ Foundation Gate
   │                                        ↓
   └── parallel: TC-PRE ─────────────────→ TC-00
                                            ↓
                                       TC-01–TC-04
                                            ↓
                                       TC-05–TC-08
```

Diese Reihenfolge ist eine Empfehlung, keine eigenmächtige Umpriorisierung der bestehenden Steps-Roadmap.

## 2. Welche Bestandteile von Steps sollten vorher fertiggestellt werden?

### 2.1 Zwingende Voraussetzungen für den integrierten Kern

| Bestandteil | Voraussetzung |
|---|---|
| Chord Engine | Einheitliche Akkorddefinitionen und Modifikatoren |
| Progression Engine | Stabiler Projektzustand und gemeinsame Commands |
| Voicing Engine | Umkehrungen, Register, Bass und konkrete Noten |
| Instrument Dock | Gemeinsame Keyboard-Domäne |
| Guided Composition | Tonart, Tonika, Modi und Folgeakkorde |
| Undo / Redo | Reproduzierbare Projektänderungen |
| Glide Shell | Stabile Reiter- und Workspace-Integration |
| Glide Bento | Verbindliche Komponenten- und Layoutverträge |
| MIDI-Export | Funktionsfähiger, getesteter Standardexport |

Mit „fertiggestellt“ ist nicht der vollständige Ausbau jeder Engine gemeint. Schnittstellen, Verantwortlichkeiten und die für den ersten Tulip-Arbeitsablauf benötigten Funktionen müssen zuverlässig sein.

### 2.2 Parallel entwickelbar

| Bestandteil | Arbeitsschwerpunkt |
|---|---|
| Harmonic Map | Erweiterung harmonischer Beziehungen |
| Voice Leading Lab | Fortgeschrittene Optimierungsverfahren |
| Audio-System | Evaluation und Freigabe geeigneter Backends |
| MIDI-System | Treiber, Geräteerkennung und Routing |
| Design-System | Erweiterung allgemeiner Instrumentenkomponenten |
| Theory Library | Vertiefung und fachliche Validierung |

### 2.3 Keine Voraussetzung für die erste Tulip-Version

| Bestandteil | Einordnung |
|---|---|
| Drum Progression | Separates Produktpaket |
| Drum Engine | Spätere rhythmische Erweiterung |
| Learning Academy | Vollständiges Lern- und Übungssystem |
| Dark Harmony | Vollständiger Ausbau spezieller Harmonik |
| Synthesizer | Eigene professionelle Klangerzeugung |
| VST3 / AU | Eigenständiges Plugin-Entwicklungsprojekt |
| Loop Recording | Spätere Performance-Erweiterung |

## 3. Warum die Reihenfolge wichtig ist

Tulip-Chords greift auf nahezu alle zentralen musikalischen Komponenten von Steps zurück:

```text
Chord Engine ────────┐
Theory Engine ───────┤
Voicing Engine ──────┤
Instrument Dock ─────┤
Harmonic Map ────────┼──→ Tulip-Chords / Integration Workspace
Progression Session ─┤
Voice Leading ───────┤
Glide Shell ─────────┤
Glide Bento ─────────┤
Audio / MIDI* ───────┘
```

\* Audio- und MIDI-Echtzeitfunktionen sind gesondert freizugeben.

Wenn während der Tulip-Entwicklung gleichzeitig das Akkordmodell verändert, das Instrument Dock umgebaut und der Progression Session Controller erweitert wird, müsste Tulip-Chords fortlaufend an neue Schnittstellen angepasst werden. Mögliche Folgen: doppelte Implementierungen, provisorische Adapter und unterschiedliche musikalische Ergebnisse zwischen den Reitern.

Tulip-Chords ist daher als **Integrationsprodukt der bestehenden Steps-Technologien** zu verstehen, nicht als isolierte Neuentwicklung.

## 4. Tulip-Chords jetzt vorbereiten

Zwei Entwicklungsstränge werden vorgeschlagen:

| STEPS Core – aktive Entwicklung | Tulip-Chords – Pre-Production |
|---|---|
| E11-Integration (aktuellen Stand prüfen) | Produktdefinition |
| Core-Stabilisierung | Research-Verknüpfung |
| Domain Contracts | Feature-Gap-Matrix |
| Guided Composition | Architekturplanung |
| Instrument Dock | UX-Konzeption |
| Release Qualification | IP-Prüfung |

Sobald der Core-Strang den erforderlichen Stabilitätsstand erreicht hat, kann der Tulip-Strang in die produktive Entwicklung übergehen. Die laufende Steps-Entwicklung berücksichtigt bereits später benötigte Schnittstellen, ohne die Tulip-Implementierung vorzuziehen.

## 5. Vorbereitendes Paket: TC-PRE

**TC-PRE – Tulip-Chords Pre-Production & Readiness**

Das Paket kann sofort begonnen werden und verändert zunächst ausschließlich Planung und Dokumentation.

| Paket-ID | Aufgabe |
|---|---|
| TC-PRE-01 | Offizielles Teilprojekt in der Roadmap registrieren |
| TC-PRE-02 | Vorhandenes Gutachten referenzieren |
| TC-PRE-03 | Abhängigkeiten zu bestehenden Steps-Modulen dokumentieren |
| TC-PRE-04 | Überschneidungen mit E11 identifizieren |
| TC-PRE-05 | Vorhandene und benötigte Schnittstellen katalogisieren |
| TC-PRE-06 | Funktionsumfang und Produktgrenzen festlegen |
| TC-PRE-07 | Architekturentscheidungen vorbereiten |
| TC-PRE-08 | Patent-, Lizenz- und Markenprüfung vorbereiten |
| TC-PRE-09 | UX- und Workspace-Konzept dokumentieren |
| TC-PRE-10 | Eintrittskriterien für die produktive Entwicklung festlegen |

In TC-PRE werden keine neuen Akkordalgorithmen, Audio-Backends oder produktiven UI-Reiter entwickelt. Der ausführliche technische TC-00-Audit erfolgt anschließend gegen den stabilisierten Repository-Stand.

### 5.1 Dokumentationsstruktur für den Einstieg

```text
docs/product/tulip-chords/
  README.md                 # Einstieg und Projektstatus
  PRODUCT_DEFINITION.md     # Produktumfang und Zielsetzung
  DEPENDENCY_REGISTER.md    # Abhängigkeiten zu STEPS Core
  FEATURE_GAP_MATRIX.md     # Bestandsfunktionen und Lücken
  ROADMAP.md                # TC-PRE und TC-00 bis TC-08
  DECISIONS.md              # Offene Architekturentscheidungen
  READINESS_GATE.md         # Voraussetzungen für Implementierung
  RESEARCH_REFERENCES.md    # Verweise auf die Orchid-Recherche
```

Vorgeschlagene Struktur. Die tatsächlichen Repository-Konventionen haben Vorrang. Bestehende Dokumentationshierarchien nutzen; die ausführlichere Zielstruktur im ersten Bericht ist ein späterer Ausbau, kein zweiter paralleler Dokumentationsbaum.

## 6. Tulip-Chords Readiness Gate

Der Meilenstein richtet sich nach überprüfbaren Voraussetzungen, nicht nach einer bestimmten Versionsnummer. Die folgenden 19 Kriterien stammen aus der ursprünglichen interaktiven Checkliste. Alle sind hier unmarkiert; dies ist keine Aussage über den tatsächlichen Erfüllungsgrad.

### Repository & Entwicklung (4)

- [ ] E11-Integrationsentscheidung abgeschlossen (bzw. relevanten aktuellen Meilenstein ermittelt)
- [ ] Relevante Pull Requests integriert
- [ ] Kombinierte Regressionstests bestanden
- [ ] Roadmap und Entwicklungsstand synchronisiert

### Musikalischer Kern (6)

- [ ] Kanonische Akkorddefinitionen verifiziert
- [ ] Voicing-Schnittstellen stabil
- [ ] Tonika- und Modus-System funktionsfähig
- [ ] Guided Composition integriert
- [ ] Progression Session Controller stabil
- [ ] Undo / Redo verifiziert

### Benutzeroberfläche (4)

- [ ] Glide Shell und Bento geprüft
- [ ] Instrument Dock workspaceübergreifend nutzbar
- [ ] Reiterwechsel und Selektion stabil
- [ ] Globale Commands und Fokusregeln definiert

### Governance (5)

- [ ] Tulip-Chords-Abgrenzung dokumentiert
- [ ] ADR-018-Status und Integrationsvertrag geklärt
- [ ] ADR-019-Status und Audio-Strategie geklärt
- [ ] IP-Prüfung für den ersten Funktionsumfang abgeschlossen
- [ ] TC-00-Entwicklungsfreigabe erteilt

**Bewertungslogik für den späteren Audit:** PASS / PARTIAL / FAIL / NOT VERIFIED / NOT APPLICABLE. Jedes Ergebnis benötigt konkrete Evidenz, zum Beispiel Commit, Dateipfad, Testprotokoll oder Owner-Entscheidung. Die Liste ist ein Vorschlag, kein automatisches Freigabesystem. Einzelne Kriterien können bereits erfüllt sein.

Eine Freigabe von Live-Audio ist nicht zwingend für den ersten visuellen Tulip-Workspace; die Audio-Strategie muss aber geklärt sein, damit später keine zweite Architektur aufgebaut wird. Auch die IP-Prüfung richtet sich nach dem jeweils tatsächlich vorgesehenen Funktionsumfang.

## 7. Erste Tulip-Chords-Version (MVP)

**Tulip-Chords 0.1 – Foundation**

Ein kleiner, durchgängiger musikalischer Arbeitsablauf hat Vorrang vor einem vollständigen Synthesizer oder zahlreichen Performance-Modi.

```text
Tulip-Chords
Harmonic Context: C-Dur
Aktueller Akkord: Cmaj7
Noten: C · E · G · B
Instrument Dock: gemeinsame Notenvorschau

Chord Progression:
[I: Cmaj7] [vi: Am7] [ii: Dm7] [V: G7]
jeweils 1 Takt (Beispiel)
```

Zielumfang:

- Akkord auswählen und generieren.
- Tonart und Modus berücksichtigen.
- Voicing und Bass verändern.
- Noten im Instrument Dock anzeigen.
- Akkorde in die aktive Progression übernehmen.
- Progression bearbeiten und rückgängig machen.
- Bestehenden MIDI-Export verwenden.

Das Zielbild ist eine konzeptionelle Darstellung, keine implementierte Oberfläche oder bestätigte Funktionsabnahme.

Live-MIDI frühzeitig evaluieren: Ohne akustische Rückmeldung kann Tulip-Chords ein guter Akkordeditor werden, aber noch kein überzeugendes spielbares Instrument. Die tatsächliche Live-Integration bleibt an eine Architekturfreigabe gebunden (ADR-007 / ADR-019).

## 8. Was ausdrücklich vermieden werden sollte

| Fehlentwicklung | Konsequenz |
|---|---|
| Tulip-Chords als separates Repository | Zusätzlicher Integrations- und Synchronisationsaufwand |
| Eigene Akkordbibliothek | Widersprüchliche musikalische Ergebnisse |
| Eigenes Keyboard-System | Doppelte Eingabe- und Zustandslogik |
| Eigene Progression Engine | Inkonsistente Projekte |
| Eigener Theme Manager | Abweichung vom Glide-System |
| Eigene Bento-Implementierung | Fragmentierung des Design-Systems |
| Unmittelbarer Orchid-Nachbau | Schutzrechtsrisiken und fehlende Eigenständigkeit |
| Vollständiger Synthesizer als Startpunkt | Unverhältnismäßiger Entwicklungsumfang |
| Gleichzeitige Umbauten aller Kernmodule | Hohe Regressions- und Integrationsrisiken |

Tulip-Chords darf ein eigenes Produktprofil, eigene Bedienlogik und visuelle Identität erhalten. Technisch bleibt es Bestandteil derselben Steps-Architektur.

## 9. Erster Entwicklungsauftrag für Codex oder GitHub Copilot

Der folgende Auftrag ist zur direkten Verwendung vorgesehen. Er ist absichtlich noch kein Implementierungsauftrag. Der im Chat formulierte Auftrag ist vollständig enthalten; die tatsächliche Priorität von E11 ist beim Repository-Abgleich zu bestätigen.

---

# STEPS – TC-PRE: Tulip-Chords Pre-Production & Readiness

## 1. Entwicklungsauftrag

Bereite das zukünftige zentrale STEPS-Teilprojekt **Tulip-Chords – Interactive Harmony & Chord Performance Studio** organisatorisch, konzeptionell und architektonisch vor.

Tulip-Chords soll langfristig als nativer, permanenter Workspace-Reiter innerhalb von STEPS integriert werden. Das Teilprojekt orientiert sich funktional an allgemeinen musikalischen Interaktionsprinzipien von Orchid ORC–1 und Orchid V, stellt jedoch eine eigenständige Entwicklung auf Grundlage der bestehenden STEPS-Technologien dar.

Die produktive Implementierung ist ausdrücklich noch nicht Bestandteil dieses Auftrags.

## 2. Repository-Abgleich

Führe vor Beginn der Arbeiten einen vollständigen Abgleich des lokalen Entwicklungsstands mit GitHub durch.

Untersuche insbesondere:

- Aktuellen Branch und Worktree.
- Lokale und entfernte Commits.
- Offene Pull Requests und Entwicklungszweige.
- Status der E10- und E11-Entwicklungspakete.
- Bestehende Roadmap und offene Entwicklungsaufträge.
- AGENTS.md und projektspezifische Entwicklungsverträge.
- Architekturentscheidungen und Entscheidungsregister.
- Glide Shell, Glide Bento und Integrationsmanifeste.
- Vorhandene Tests und dokumentierte Abnahmeergebnisse.

Keine bestehenden Änderungen überschreiben. Keine eigenmächtigen Merges, Branchlöschungen oder Release-Aktionen durchführen.

## 3. Bestandsaufnahme

Identifiziere sämtliche vorhandenen Komponenten, die für Tulip-Chords wiederverwendet werden können:

- Chord Engine und Akkorddefinitionen.
- Theory Engine.
- Skalen-, Tonart- und Modus-System.
- Guided Composition.
- Progression Session Controller.
- Harmonic Map und Next Chord Explorer.
- Voice Leading und Voicing Engine.
- Instrument Dock und Keyboard-Domäne.
- MIDI-Export.
- Audio- und MIDI-Port-Abstraktionen.
- Glide Shell und Bento-Komponenten.

Dokumentiere die tatsächlichen Implementierungen mit konkreten Dateipfaden, Schnittstellen, Testnachweisen und offenen Einschränkungen.

Unterscheide verbindlich zwischen implementierten, getesteten, vorgeschlagenen, unvollständigen und fehlenden Funktionen.

## 4. Teilprojekt registrieren

Registriere Tulip-Chords als zukünftiges eigenständiges Produktpaket innerhalb der STEPS-Roadmap.

Vorgeschlagene Modul-ID: `tulip_chords`

Projektstatus: `PRE_PRODUCTION`

Lege eine geeignete Dokumentationsstruktur entsprechend den bestehenden Repository-Konventionen an.

Die vorhandene Orchid-Recherche ist ausschließlich zu referenzieren. Keine Wiederholung der Wettbewerbsanalyse und keine ungeprüfte Übernahme fremder Inhalte.

## 5. Entwicklungsabhängigkeiten untersuchen

Erstelle eine Feature-Gap-Matrix und ein Dependency Register.

Identifiziere:

- Welche bestehenden STEPS-Funktionen zwingende Voraussetzungen sind.
- Welche Bestandteile zuerst stabilisiert werden müssen.
- Welche Entwicklungen parallel stattfinden können.
- Welche Funktionalitäten erst innerhalb von Tulip-Chords ergänzt werden sollen.
- Welche bestehenden Entwicklungsaufträge durch Tulip-Chords beeinflusst werden.
- Welche Architekturentscheidungen und Schnittstellenverträge noch fehlen.

Vermeide konkurrierende Implementierungen und redundante musikalische Domänen.

## 6. Roadmap vorbereiten

Strukturiere das Teilprojekt in folgende Pakete:

- TC-PRE – Pre-Production & Readiness
- TC-00 – Architecture & Integration Audit
- TC-01 – Workspace & Bento Integration
- TC-02 – Interactive Chord Engine
- TC-03 – Harmonic Context & Voicing
- TC-04 – Progression Capture
- TC-05 – Performance Transformation Engine
- TC-06 – Keyboard, Audio & Live-MIDI
- TC-07 – Recording, Presets & Advanced Exploration
- TC-08 – Product Integration & Release Qualification

Die bestehende STEPS-Roadmap darf nicht eigenmächtig ersetzt oder umpriorisiert werden.

## 7. Governance und Architektur

Berücksichtige insbesondere ADR-001, ADR-003, ADR-004, ADR-006, ADR-007 sowie ADR-013 bis ADR-019.

Prüfe den aktuellen Status sämtlicher Entscheidungen.

Neue Entscheidungen sind ausschließlich als Vorschläge zu dokumentieren. Bestehende akzeptierte ADRs dürfen nicht stillschweigend aufgehoben werden.

Berücksichtige Schutzrechte, Lizenzkompatibilität, Markenabgrenzung und eigenständige Implementierung.

## 8. Readiness Gate

Erstelle verbindliche, überprüfbare Eintrittskriterien für den späteren Beginn der produktiven Tulip-Chords-Entwicklung.

Bewerte jedes Kriterium anhand nachprüfbarer Evidenz als:

- PASS
- PARTIAL
- FAIL
- NOT VERIFIED
- NOT APPLICABLE

Leite daraus eine abschließende Empfehlung ab, welche bestehenden STEPS-Entwicklungspakete vor dem Start von TC-01 abgeschlossen oder stabilisiert werden müssen.

## 9. Prüfungen und Abschlussbericht

Führe die relevanten Dokumentations-, Referenzintegritäts-, Roadmap-, Manifest- und Policy-Prüfungen durch.

Dokumentiere abschließend:

- Verifizierten Repository-Ausgangsstand.
- Aktuellen STEPS-Entwicklungsstand.
- Wiederverwendbare musikalische Komponenten.
- Identifizierte Funktionslücken.
- Entwicklungsabhängigkeiten.
- Architektur- und Schutzrechtsrisiken.
- Empfohlene Reihenfolge der weiteren STEPS-Entwicklung.
- Readiness-Bewertung für Tulip-Chords.
- Sämtliche angelegten und veränderten Dateien.
- Durchgeführte Prüfungen und offene Blocker.

## 10. Explizite Entwicklungsgrenzen

In diesem Paket werden keine produktiven Tulip-Chords-Funktionalitäten implementiert.

Insbesondere werden keine neuen UI-Reiter, Akkordalgorithmen, Synthesizer, MIDI-Treiber oder Performance Engines entwickelt.

Die laufende E11-Entwicklung besitzt weiterhin Vorrang.

Das Ergebnis dieses Pakets ist eine belastbare Entscheidungsgrundlage für den späteren produktiven Entwicklungsstart von Tulip-Chords.

---

**Ende des Entwicklungsauftrags.**

## 10. Langfristige Steps-Produktstrategie

Vorgeschlagene Organisation in fünf übergeordnete Produktbereiche:

| Produktbereich | Verantwortung |
|---|---|
| STEPS Core | Musiktheorie, Domänen, Projektzustand und Infrastruktur |
| Tulip-Chords | Interaktives Instrument und harmonische Ideenfindung |
| Composition Studio | Chord Progression, Arrangement und Stimmführung |
| Rhythm Studio | Drum Progression und rhythmische Komposition |
| Knowledge & Learning | Musiktheorie, Harmonic Map und Lernsystem |

**Gemeinsame Basis:** Glide Shell · Glide Bento · Shared Design System.

Diese Kategorien sind organisatorische Vorschläge, keine Aufforderung, bestehende Reiter, Module oder Repository-Strukturen umzubenennen. Tulip-Chords könnte langfristig das Aushängeschild von Steps werden. Die anderen Funktionsbereiche ermöglichen die theoretische Tiefe und professionelle Weiterverarbeitung der dort entwickelten musikalischen Ideen.

## 11. Fazit

| Zeitpunkt | Maßnahme |
|---|---|
| Jetzt beginnen | Tulip-Chords als Teilprojekt registrieren und TC-PRE bearbeiten. |
| Zuerst abschließen | Relevante E11-Integration und Stabilisierung der gemeinsamen musikalischen Infrastruktur nach aktuellem Repository-Abgleich. |
| Anschließend entwickeln | TC-00 (Audit) und TC-01 bis TC-04 (erste produktive Entwicklungsphase). |
| Später ergänzen | Live-MIDI, Audio, Performance, Recording und Presets. |

Steps muss nicht vollständig fertiggestellt sein, bevor Tulip-Chords begonnen wird. Die weitere Steps-Entwicklung soll bereits auf die zukünftige Integration vorbereitet werden.

**Unmittelbar nächster Schritt: TC-PRE beauftragen und parallel die tatsächlich noch offenen Core-Integrationsarbeiten abschließen.**

## Quellenbasis und Transparenz

- Begleitgutachten: `2026-12-06_STEPS_Tulip-Chords_Entwicklungskonzept.md`.
- Bereitgestellte Recherche: *Deep Research – Telepathic Instruments & Orchid*, 06.12.2026.
- Steps-Projektunterlagen: `DECISION_REGISTER.md`, ADR-001, ADR-003, ADR-004, ADR-006, ADR-007, ADR-013 bis ADR-019 (bereitgestellter Stand).
- Im ursprünglichen Chat-Bericht erwähnter E11-Entwicklungsstand: nicht in diesem Dokument unabhängig verifiziert. Der aktuelle Stand und die tatsächlichen Blocker sind in TC-PRE anhand von GitHub, lokalem Worktree und Tests zu ermitteln.

TC-PRE, das Readiness Gate, die MVP-Abgrenzung und die fünf übergeordneten Produktbereiche sind Planungsvorschläge. Die vorliegende Markdown-Fassung hat keine produktiven Dateien, Roadmaps oder ADRs im Repository verändert. Interaktive Grafiken und Checkbox-Status wurden durch statische Darstellungen ersetzt; keine neue Recherche oder fachliche bzw. rechtliche Abnahme durchgeführt.
