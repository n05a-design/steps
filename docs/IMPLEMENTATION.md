# Implementierungsstand von STEPS

**Glide-Integrationskandidat am 01.01.2027.** Dieser Checkout nutzt Glide Shell `0.27.3` und Bento `0.16.2` (Checkpoint `9d4ee02b`, System V1.141.56). Native Abnahme und Freigabe sind offen. Bindungen und Prüfungen beschreibt der [Designvertrag](design/GLIDE_DESIGN_CONTRACT.md#5-bindung-an-den-glide-designvertrag-v2).

**Desktop-Stand am 27.12.2026.** Auf `main` [`0dd763d9`](https://github.com/n05a-design/steps/commit/0dd763d97123469c81aa56a3c23134cac6ec9aff) sind PR [#340](https://github.com/n05a-design/steps/pull/340) (`34a56ad8`), PR [#342](https://github.com/n05a-design/steps/pull/342) (`f7149490`, Übernahme von Glide Shell `0.24.1` / Bento `0.12.0`, Checkpoint `9ee8482e9dc6c52c`, Catalog `2026.12.25`) und PR [#341](https://github.com/n05a-design/steps/pull/341) (`0dd763d9`, ADR-006 Option A gemäß `OWNER-02`) bereits integriert; der Post-Merge-CI-Lauf [`52116427716`](https://github.com/n05a-design/steps/actions/runs/52116427716) bestand (`16/17 PASS`, 1 bedingter Skip `Continuous music validation`). Hinweis zur Governance-Rekonstruktion: PR #341 und PR #342 wurden ohne formelle GitHub-PR-Reviews gemergt; die 6-stufige Governance-Einordnung steht im [Feature-Freeze-Dossier](audit/2026-12-27/FEATURE_FREEZE_DOSSIER.md). Gemäß `OWNER-12` wird `0.10.0-dev` (`0.10.0.dev0`) als interner Entwicklungskandidat geführt (ersetzt `0.2.0`). Der allgemeine Rollback-Fix des Übernahmewerkzeugs (`shell_uebernehmen.py` Case B/C, P1-A/B/C, §5.4, L1/L2 und R1–R4) liegt im getrennten Glide-Upstream-PR [`glide-to-do#322`](https://github.com/n05a-design/glide-to-do/pull/322) (Head `f0c0b711`, CI & `@codex review` ausstehend, kein automatischer Merge). Der [Stabilisierungs- und Qualifikationsbericht vom 27.12.2026](audit/2026-12-27/STABILIZATION_AND_QUALIFICATION_REPORT.md) sowie der [ADR-006-Prüfbericht](audit/2026-12-27/ADR_006_SCHEMA_VERSION_CONFLICT.md) bleiben als datierte Nachweise erhalten.

**Desktop-Stand am 13.12.2026.** E12 bis E13-D sind über PRs #324–#330 integriert. Main `4cd4518` enthält den [E13-D-Stand](audit/2026-12-12/E13D_DESKTOP_QUALIFICATION.md) mit sichtbarer Tastaturnavigation, korrigierbarer Akkordeingabe und konsistenten leeren Projektzuständen. [E13-E](audit/2026-12-13/E13E_INTEGRATED_QUALIFICATION.md) qualifiziert den kombinierten Desktop-Workflow und korrigiert Projektidentität und redundante Tastatur-Renderaufrufe über [PR #331](https://github.com/n05a-design/steps/pull/331), integriert in main `df11e5a`. Der [Independent Pre-Release Deep Audit](audit/pre-release/00_AUDIT_CHARTER.md) ist als separates Gate vorgeschlagen. Persönliche und externe Abnahmen bleiben offen.

**Integrierte E11-Basis am 10.12.2026:** [`f3191b4`](https://github.com/n05a-design/steps/commit/f3191b4eff816f6de715ec924040b45db096e7df), `0.10.0-dev` / `0.10.0.dev0`, Glide Shell `0.13.3`, Bento `0.5.6`. Der Guided-Harmony-Follow-up in diesem Checkout gehört zu E10-E.2.
Der [MVVE-Auditstand vom 27.–28.11.2026](audit/2026-11-27/MVVE_V2.md) (integriert über PR #272 auf `main` `c00c7aaea3ec72ad908d24b30338d84d39105413`) sowie der [System-Readiness- und KI-Evaluationsstand vom 29.11.2026](audit/2026-11-29/FINAL_SYSTEM_READINESS_REPORT.md) (Draft-PR #273) dokumentieren die fortlaufende Prüf- und Evaluationsinfrastruktur. Bassrolle und Generalbass aus deklarierten und erkannten Akkorden folgen demselben Keyboard-Vertrag. Ungültige Skalen- und Übungsobjekte werden frühzeitig abgewiesen. Technische Verifikation, empirische KI-Bewertung und musikalische Fachfreigabe bleiben strikt getrennt.

Die E10-A-/E10-B-PRs [#282](https://github.com/n05a-design/steps/pull/282) und [#283](https://github.com/n05a-design/steps/pull/283), E10-B.1 [#284](https://github.com/n05a-design/steps/pull/284) sowie E10-C/D [#285](https://github.com/n05a-design/steps/pull/285) sind gemergt. E10-B.1 wurde auf `74f37dc660ec0b23194bd628e614475eb014d993`, E10-C/D auf `111a3ee78fc4610e35d936c3e69561737e78d3d3` integriert. Der [aktuelle E10-Status- und OneDrive-Bericht](audit/2026-12-04/E10_PROJECT_STATUS_AND_ONEDRIVE_HANDOFF.md) hält Merge-, CI- und Worktree-Evidenz sowie offene menschliche Abnahmen fest. Keine dieser technischen Integrationen ersetzt Produkt-, Musik-, Übersetzungs- oder Accessibility-Abnahme und begründet eine Releasefreigabe.

E10-F [#287](https://github.com/n05a-design/steps/pull/287) und E10-G [#288](https://github.com/n05a-design/steps/pull/288) sind ebenfalls in `main` integriert. PR [#289](https://github.com/n05a-design/steps/pull/289) wurde als `20bc0ad8393e3d044d866ef6894e6620eab57f41` gemergt; PR [#290](https://github.com/n05a-design/steps/pull/290) integrierte am 04.12.2026 die owner-directed STEPS-About-/Portfolio-Richtung und wurde als aktueller `main`-Stand `2c40db7b3c528f22675fb2216daf498d59086a2d` gemergt. Der native Entwicklungsbuild auf diesem Commit bestand auf macOS, Windows und Ubuntu ([Workflow 47417850500](https://github.com/n05a-design/steps/actions/runs/47417850500)); bedingte Continuous-Music-Validation wurde übersprungen. Zum Zeitpunkt der Main-Statusprüfung vor Erstellung dieses Dokumentations-Follow-ups waren keine PRs offen. Der [E10-G-Abschlussbericht](audit/2026-12-04/E10_G_FINAL_INTEGRATION_STATUS.md) führt PR-/Post-Merge-CI sowie die weiterhin offenen OA-0037 bis OA-0039, E10-E.2-Evidenzlücken und menschlichen Abnahmen auf. Keine Wissens-, Musik-, Produkt-, Übersetzungs- oder Accessibility-Freigabe wird aus den erfolgreichen technischen Läufen abgeleitet.

PR [#279](https://github.com/n05a-design/steps/pull/279) ist in `main` (`f9d15c8ec0f3285d2b891025ce7a8838bcff6866`) integriert; PR [#280](https://github.com/n05a-design/steps/pull/280) synchronisierte daraufhin die aktive Dokumentation über Merge-Commit `2be2f7fff1fea8a636dee9e06a76108f4bd57647`. Der native Entwicklungsbuild-Lauf [46901872275](https://github.com/n05a-design/steps/actions/runs/46901872275) baute und smoke-testete macOS arm64, Windows x64 und Ubuntu 24.04 x86_64. Diese Runner-Nachweise belegen keine menschliche Plattformabnahme oder öffentliche Supportfreigabe. Der erste Post-Merge-Aufruf des Workflows [46919862929](https://github.com/n05a-design/steps/actions/runs/46919862929) konnte zwei macOS-Jobs mangels zugewiesenem Hosted Runner nicht starten; der gezielte zweite Laufversuch wurde erfolgreich abgeschlossen und alle 17 Jobs bestanden. Der nachfolgende Workflow am Merge-Commit `46934938973` bestand ebenfalls vollständig; Continuous Music Validation wurde planmäßig übersprungen. `MAIN_CI_GREEN` ist damit nachgewiesen. Rechteprüfung, Signierung/Notarisierung und menschliche Produkt-, Accessibility-, Musik- und DAW-Abnahmen bleiben offen.

Dieser Leitfaden beschreibt den Code im selben Checkout. Der Einstieg für
Entwicklung ist die [Root-README](../README.md). Die [API-Referenz](theory/API.md)
wird aus den exportierten Python-Objekten erzeugt.
Aktueller integrierter `main`-Stand (28.11.2026): Commit
[`c00c7aaea3ec72ad908d24b30338d84d39105413`](https://github.com/n05a-design/steps/commit/c00c7aaea3ec72ad908d24b30338d84d39105413) (PR #272; verifizierter GitHub-Schedule-Lauf [#46260905902](https://github.com/n05a-design/steps/actions/runs/46260905902) am 29.11.2026 12:10 UTC mit `Continuous music validation` inkl. Weekly-Mutationsbeobachtung und `External music validation` bestanden, `check_music_audit_freshness.py` = `PASS`).
Historischer `main`-Snapshot vom 21.11.2026: Commit
[`3a5db64b6131806c432b7b38dca60680c5a57d9b`](https://github.com/n05a-design/steps/commit/3a5db64b6131806c432b7b38dca60680c5a57d9b),
PR [#265](https://github.com/n05a-design/steps/pull/265).
Die historische Produkt-Baseline bleibt [`b67294a5161b42d281be4afdea5bb74b7385a786`](https://github.com/n05a-design/steps/commit/b67294a5161b42d281be4afdea5bb74b7385a786).
PRs #158–#163 ergänzen Save/Open, Lokalisierung,
Akkordbearbeitung, Neuordnung, Undo/Redo sowie Tonart-/Dur-Moll-/Tempo-Kontext.
PR #164 ergänzt editierbare Taktart sowie Start-Ticks und Dauern pro
Akkordereignis; PR #165 ergänzt die bar:beat:tick-Projektion, PR #166 die
Backup-Recovery-Meldung, PR #167/#168 den Migrationsstatus samt Desktop-Hinweis
PR #169 die editierbare Projektbezeichnung, PR #170 „Neu“ mit
Dirty-State-Rückfrage und sauberem Session-Reset sowie PR #176–#179 native UI-
und Packaging-Gates einschließlich Wheel-Bau/-Installation. PR #180/#181
halten den kanonischen Dokumentations- und Baseline-Stand konsistent.
Nach dieser unveränderlichen Baseline ergänzt PR #190 die Validierung und
Normalisierung ungültiger Projekt-Zeiteinstellungen unter der dokumentierten
Migration `MIG-006 normalize-time-settings`. PR #191 synchronisiert diesen
Merge-Stand mit dem kanonischen Dokumentationsbestand. PR #197 ergänzt den
Next-Chord-Explorer, PR #198 das Laden freigegebener Reviewed-Progressionen,
PR #199 die Stimmführungsstil-Auswahl und PR #200 die dokumentierte
Wheel-/Laufzeit-Ressourcenprüfung. PR #201 synchronisierte den damaligen
Dokumentationsstand. PR #203 richtet den Desktop-Sessionexport an ADR-017 aus,
PR #204 erzwingt die vier Akkordstimmen, PR #205 ergänzt optionale DROP2- und
ROOTLESS-Voicings, 95%-Notenlänge und SMF Format 0. PR #206 prüft zehn
SHA-256-Goldenexporte zusätzlich mit dem unabhängigen `SMFParser`. PR #220
vollendet den Desktop-Export- und Reviewpfad, einschließlich lokalisiertem
Exportstudio, Fehlerbehandlung und Controller-/Session-Anbindung.
Bei Commit `e2faf276adf6d65caf81fe28f38521a176e0c283` bestanden 791
automatisierte Tests. PRs #222–#265 erweitern Bedienung, Stimmführungslabor,
Explorer, Bibliothek, MIDI-Export, Kuration und Release-Gates; die
[Roadmap](roadmap/ROADMAP_AND_RESOURCE_PLAN.md#0-aktueller-stand-und-nächste-etappen-21112026)
fasst sie nach Bereich zusammen. Bei Commit
`3a5db64b6131806c432b7b38dca60680c5a57d9b` bestehen 875 automatisierte Tests.
Diese Zahlen sind Testnachweise, keine Freigabe für native Plattformen,
Übersetzung, Accessibility oder DAW-Abnahme.
Gespeichert und exportiert
werden weiterhin absolute Tickwerte. Implementierung, Test, fachliche Abnahme
und Veröffentlichung sind getrennte Statusangaben.

## Versionen und Freigabestatus

| Wert | Fundstelle und Bedeutung |
|---|---|
| `0.10.0-dev` | [VERSION](../VERSION) und `CURRENT_APP_VERSION` in [project_io.py](../src/steps/storage/project_io.py), aktueller Entwicklungsstand mit vollständigem Glide-Designsystem, durchgehenden `RoundedSurfaceCard`-Flächen und `RoundedButton`-Bedienelementen, 10 Themes, UI-Akzentfarben, 10 Hintergrund-Farbtönen, Eckenrundung, Schriftgrößenskalierung, Einstellungen-Persistenz, ThemedAutoScrollbar, AppearanceDialog und STEPS-About-/Portfolioansicht |
| `0.10.0.dev0` | [`src.steps.__version__`](../src/steps/__init__.py) und [pyproject.toml](../pyproject.toml), PEP-440-Schreibweise des Entwicklungspakets |
| v0.1.0 | Vorhandenes GitHub-Release/Tag; keine Aussage über den heutigen 1.0-Reifegrad |
| 1.0.0 | Noch nicht durch ein angenommenes ADR definiert oder terminiert; siehe [Zielbild und Readiness](product/V1.0.0_PRODUCT_CONTRACT.md) |
| Phase 5.1 | Historischer Entwicklungsstand des Headless-Kerns |
| V6.6/V6.7 | Stände der Forschungsbibliothek |
| 3.53.0 | Historischer Glide-Referenzstand (vor Übernahme von `glide_shell` `0.12.0` and `glide_bento` `0.5.0`) |
| `v1.0.2` / `0.6.2` | Produktiv übernommenes Glide-Release (`7dcd8dc04366f88943fa17827882cef4d81421b8`) mit [`glide_shell/`](../glide_shell/__init__.py) `0.6.2` (System `V1.86`, MPL-2.0) |
| `schema_version 1.0.0` | Projektdatei-Schema (`CURRENT_SCHEMA_VERSION` in [project_io.py](../src/steps/storage/project_io.py)) |
| `cohort schema 1` / `run_manifest 4` | MVVE-Mutationsreferenz [`mutation_cohort_v21.json`](../tests/fixtures/mvve/mutation_cohort_v21.json) (`schema_version: 1`) und KI-Benchmark-Manifest [`run_skill_benchmark_pilot.py`](../scripts/run_skill_benchmark_pilot.py) (`schema_version: 4`) |
| `traceability 1` | Kanonisches Komponenten- und Schnittstellenregister [`COMPONENT_TRACEABILITY_REGISTRY.json`](engineering/COMPONENT_TRACEABILITY_REGISTRY.json) (automatisch geprüft durch `check_documentation_consistency.py --check`) |

Am 24.11.2026 baut die produktive Desktop-Schicht (ausgehend von `main`-Basis `5b5708de6b5572f727a26d94c544158baa731794`) auf `glide_shell` `0.12.0` and `glide_bento` `0.5.0` (`AppHost`, `modal_session`, `window_lifetime`, `window_geometry`, `system_appearance`, `custom_controls`, `desktop_adapter`, `text_fit`, portabler Designvertrag [`docs/design/GLIDE_DESIGN_CONTRACT.md`](design/GLIDE_DESIGN_CONTRACT.md)) auf; integriert sind 6 barrierefreie Themes (WCAG 2.2 AA $\ge 4{,}5:1$), responsive Dichte-Breakpoints, eine einklappbare Seitenleiste (Wide / 64px-Rail / Hidden) und ein Kompaktmodus. Auf macOS bestehen alle 900+ automatisierten Tests sowie alle 13/13 `glide_shell.selftest`-Checks.

Der Checkout enthält einen nutzbaren Python-Kern sowie eine Tkinter-Desktop-
Vorschau, eigenständige Desktop-Starter (`python3 -m app`, `STEPS.pyw`,
`STEPS.command`) und einen CLI-Einstieg. `pyproject.toml` definiert ein setuptools-
Build-System sowie `steps` und `steps-desktop` als Entry-Points. Native
Entwicklungsarchive werden für macOS arm64, Windows x64 und Ubuntu 24.04 x86_64
in CI gebaut und smoke-getestet; ein unterstütztes, öffentlich freigegebenes
Desktop-Installationspaket ist damit nicht belegt.
[Offene Punkte](../research/gaps/OPEN_GAPS.md) ·
[Entscheidungsregister](../decisions/DECISION_REGISTER.md)

## Laufzeit und Grenzen

| Bereich | Implementierung | Verhalten und Grenze |
|---|---|---|
| Tonhöhe und Schreibweise | [pitch.py](../src/steps/theory/pitch.py) | Tonklasse und diatonische Schreibweise sind eigene Typen. Frequenzberechnung nutzt gleichstufige Stimmung mit standardmäßig 440 Hz. `INT` verwendet B/B♭, `DE` H/B. Für mehrdeutige Eingaben die Konvention explizit setzen. Chromatische Transposition kann auch bei Verschiebung um null die enharmonische Schreibweise normalisieren. Diatonische Transposition legt Buchstabe und Oktave über die Stufenzahl fest und weist unpassende Halbtonwerte ab (seit 17.11.2026). |
| Intervalle, Dreiklänge, Septakkorde | [interval.py](../src/steps/theory/interval.py), [triad.py](../src/steps/theory/triad.py), [seventh.py](../src/steps/theory/seventh.py) | Berechnungen für klingenden Abstand und diatonische Intervalle, Akkordkonstruktion, Umkehrungen, Drop-2 und Shell-Voicings. |
| Akkordsymbole | [chord.py](../src/steps/theory/chord.py) | Explizit registrierte Qualitäten und Aliasse. `CM7` ist Dur, `Cm7` Moll. Slash-Bass ändert die tiefste Note, die Rezeptur bleibt vom Grundton abgeleitet. Theoretische und für ein Voicing ausgewählte Tonklassen können sich unterscheiden. `C11` ist aktuell nicht registriert. |
| Stufen und Transposition | [engine.py](../src/steps/progression/engine.py) | Stufenauflösung in vorgegebenem Dur-/Moll-Kontext, ausgewählte Sekundärfunktionen und Generalbassfiguren. Keine Tonarterkennung aus Audio oder Auswahl einer kontextabhängigen Analyse. `V7(alt)` wird abgewiesen. Der Vertrag für Mischformen wie `V7(6)` ist offen. |
| Stimmführung | [voice_leading.py](../src/steps/progression/voice_leading.py), [engine.py](../src/steps/progression/engine.py) | Standardsequenz mit durchgehender Stimmenzahl. Der Solver minimiert die Summe absoluter Halbtonbewegungen je Übergang innerhalb ±12 Halbtönen pro Stimme. Er prüft Tonklassen, Bass, MIDI 0–127 und Stimmenreihenfolge. Der strikte Modus prüft parallele Quinten und Oktaven sowie gleichartige reine Außenstimmenintervalle in Gegenbewegung. Unlösbare Vorgaben lösen `VoiceLeadingError` aus. Das Startlayout akzeptiert `CLOSE`, `DROP2`, `SHELL` und `ROOTLESS`. Folgeakkorde können andere Lagen haben. Das Desktop-Stimmführungslabor zeigt zwei unabhängig wählbare Stile mit denselben Tick- und Tonhöhenachsen. Die Noten stammen aus der tatsächlich ausgewerteten Voicing-Folge. Die Auswahl eines Akkordereignisses markiert dessen Zeitspanne in beiden Piano-Rolls. Sie übernimmt beim Öffnen die Auswahl aus der Progression. Das Ereignis lässt sich im Ausklappfeld oder durch Klick auf eine Note wählen. Links und Rechts wechseln im fokussierten Ausklappfeld das Akkordereignis oder die Zoomstufe. Der gemeinsame Zeitzoom mit 1×, 2×, 4× und 8× zentriert den Ausschnitt auf das gewählte Ereignis, soweit die Projektgrenzen es zulassen. Die Achse zeigt dabei absolute Projekt-Ticks. Die Tonhöhenachse reduziert bei großem Umfang die Anzahl der Beschriftungen, damit MIDI-Notennummern lesbar bleiben. Die Vorschauen nennen den MIDI-Tonumfang und pro Übergang die vorzeichenbehaftete Bewegung je Stimme von tief nach hoch. Bei unterschiedlicher Stimmenzahl weist die Vorschau auf die fehlende Zuordnung hin. Erkannte Parallelen und Gegenbewegungen erscheinen mit Intervall und betroffenen Stimmen in der UI-Sprache. Erst die ausdrückliche Anwendung speichert den Stil als undo-/redo-fähige Aktion. Bewegungswerte sind beschreibende Metriken, keine allgemeingültige Rangfolge. Vollständiger Kontrapunkt und Spielbarkeit bleiben eigene Abnahmen. |
| Progressionskatalog | [Historischer Katalog](../knowledge/concepts/progressions/CHORD_PROGRESSION_REFERENCE_LIBRARY.md), [App-Lernmaterial](../knowledge/concepts/progressions/REVIEWED_PROGRESSIONS.md) | Die allgemeine API bietet 28 Bestandsprogressionen. Für die [App-Schnittstelle](../app/knowledge.py) sind drei Pilotbeispiele fachlich freigegeben. Die Desktop-Bibliothek verknüpft mehrere Suchwörter aus den Beispielen und ihrer Provenienz. Beim Filtern bleiben eine weiterhin sichtbare Auswahl und ihre Leseposition erhalten. Die Akkordvorschau zeigt Referenztonart und ordnet den veröffentlichten Akkordsymbolen ihre Stufen zu. Die Textvorschau zeigt Claim-Texte unverändert zusammen mit Geltungsbereich, Gegenprüfung, Quellenfundstellen, Review-Konto und Freigabebeleg. Das Menü „Quellen und Freigabebelege“ öffnet die registrierten Links des ausgewählten Beispiels im Standardbrowser. Von der Vorschau aus erreicht Tab das Menü und die Leertaste öffnet es. Das Laden erzeugt erst nach ausdrücklicher Auswahl ein unabhängiges Projekt und behält die Dirty-State-Rückfrage bei. UI-Texte sind EN/DE lokalisiert; Claims werden nicht übersetzt oder neu freigegeben. App-Schnittstelle und Lernmaterial verwenden dieselbe [Datenbasis](../src/steps/progression/reviewed_progressions.json). Die [Abnahmeliste](../knowledge/benchmark/PILOT_ABNAHME.md) dokumentiert die Freigaben; die Bibliothek erweitert den freigegebenen Umfang nicht. |
| Recherche und Quellen | [Quellenregister](../knowledge/sources/README.md), [Ingestion](../knowledge/INGESTION_PIPELINE.md) | App-Adapter und Renderer lösen Quellen-IDs im Produktregister auf und prüfen die fassungsgebundenen Freigaben aller Pilot-Aussagen. CI führt denselben Validator aus. Forschungsclaims und Rohmedien werden über den App-Adapter nicht geladen. |
| Desktop, Audio, MIDI und Speicherung | [app](../app/README.md), [Architekturziel](architecture/ARCHITECTURE_OVERVIEW.md), [Projekt-Schema-Migration](architecture/PROJECT_SCHEMA_MIGRATION.md) | `app.main` startet einen CLI-/Headless-Pfad oder ein Tkinter-Fenster. Die Desktop-Kontextleiste zeigt die musikalische `INT`/`DE`-Notationskonvention getrennt von der UI-Sprache. Eine Umstellung wird bestätigt und konvertiert Tonart sowie Akkordsymbole explizit; Event-Ticks, Tempo, Taktart und Projektstruktur bleiben unverändert. `StepsMainWindow` bietet eine neue Standard-Progression mit Dirty-State-Rückfrage, Akkord hinzufügen, ausgewählten Akkord ändern/entfernen/verschieben, Tonart-/Dur-Moll-/Tempo-/Taktart-Kontext setzen, pro Akkordereignis Startposition in `Takt:Zählzeit:Tick` sowie Dauer in Ticks bearbeiten, Transposition, Analyseanzeige inklusive Beginner-Keyboard-Voicings und Stimmführungsübergängen, Undo/Redo, ein lokalisiertes MIDI-Exportstudio mit Voicing-, Notendauer- und SMF-Formatwahl sowie projektbezogene Öffnen-/Speichern-Dialoge mit Dirty-Prompt und Fehlerdialogen. Takt und Zählzeit sind 1-basiert, der Tick ist der nullbasierte Offset innerhalb der Taktart-Zählzeit; die Projektion nutzt PPQ und Taktart. Gespeichert und exportiert werden absolute Start-Ticks und positive Dauern in der aktiven PPQ-Auflösung. Eine Taktartänderung verändert nur die Projektion, nicht gespeicherte Ticks oder Dauern; Lücken und Überlappungen werden nicht aus der Progressionsreihenfolge hergeleitet. Der Kontext wird validiert und als eine Session-Aktion gespeichert. Session-Laden prüft Notation, Tonart, Modus, Taktart, Event-Timing und Akkordsymbole, bevor es den Zustand austauscht. Bei beschädigter Hauptdatei lädt die Storage-Schicht ein gültiges Backup und meldet diesen Zustand in der Desktop-Oberfläche; `load_project()` bleibt rückwärtskompatibel. 0.x- und 1.x-Projektstände werden über dokumentierte Migration-IDs normalisiert, höhere Major-Versionen werden abgewiesen und fehlende Projekttitel bleiben Fehler. Bedienfehler werden sichtbar abgewiesen. Headless-Tests decken die Actions ab; native Plattform-/Accessibility-Abnahme bleibt offen. SMF-Writer und -Parser sowie automatisierte Roundtrips sind vorhanden; unabhängige DAW-Abnahme ist separat zu belegen. Wiedergabe ist nach [ADR-007](../decisions/ADR-007-audio-nur-dateiexport-v01.md) nicht Teil von v0.1. |
| Internationalisierung | [Internationalisierungsvertrag](engineering/INTERNATIONALIZATION.md), [`app.i18n`](../app/i18n.py) und [Kataloge](../app/locales/) | PR #159 ergänzt `system`/`en`/`de`, System-Fallback, persistierte Benutzereinstellung, Laufzeitumschaltung im Hauptfenster sowie `--language` für die CLI. Katalogparität, Platzhalter, Persistenz, UI-Wechsel und Notationsunabhängigkeit sind automatisiert getestet; unabhängige Übersetzungs-, native Plattform- und Accessibility-Abnahme bleibt offen. Die UI-Sprache ändert `INT`/`DE` nicht. Siehe [#154](https://github.com/n05a-design/steps/issues/154). |
| Keyboard, Erkennung, Übung & Live-Ports | [`src/steps/keyboard/`](../src/steps/keyboard/__init__.py), [`src/steps/ports/live.py`](../src/steps/ports/live.py) | 88-Tasten-Modell, mehrdeutigkeitsbewusste Akkorderkennung (`recognize_chord`), Rollen-/Generalbassanzeige, Voicing-Bewegungsanalyse, sechs Pilotübungen (KI-Entwurf, nicht fachlich freigegeben) sowie Testadapter für Live-MIDI-Ports (native Hardware-Anbindung nach ADR-019 offen). |
| Voicing Inspector & Arrangement Timeline | [`src/steps/keyboard/voicing_inspector.py`](../src/steps/keyboard/voicing_inspector.py), [`app/ui/instrument_panel.py`](../app/ui/instrument_panel.py), [`app/ui/piano_roll.py`](../app/ui/piano_roll.py) | Der Inspector beschreibt ausgewählte Projekt- oder Vorschauakkorde mit tatsächlichen MIDI-Noten, Grundton, Basston, Umkehrung, Stimmeanzahl und Register. CLOSE, DROP2 und ROOTLESS werden aus derselben Domain als reversible diagnostische Varianten verglichen; keine Variante wird gespeichert oder in MIDI-Export übernommen. Das wiederverwendbare Instrument Panel verbindet Dialog und eingebettete Harmonie-Arbeitsfläche. Die Progressionsansicht zeichnet Akkordereignisse auf der tatsächlichen 480-PPQ-Timeline und synchronisiert Klickauswahl mit dem Inspector. Individuelle persistente Voicings benötigen einen separaten ADR-, Schema- und Migrationvertrag. |
| Guided Composition | [Chord palettes](../src/steps/progression/guided.py), [desktop workflow](../app/ui/guided_composition.py) | The home action opens a three-step guide. Key, mode and chord type change the palette and C-to-C keyboard preview; the control is named “Key” / “Tonart” and the diagram legend is visible. The project key has an explicit apply action, so preview selection does not mutate the project. Chords and target chords are added explicitly through the existing progression session. The editor, Harmony and Guided Composition share the same 31-template catalogue with a family filter and C-to-C preview. Guided Composition opens the validated library for exact matches to the committed written tonic, mode and full chord sequence. The guide shows next-chord suggestions from the last event and uses the project BPM for its time ruler. The global keyboard marks simultaneous computer-key presses and mouse input visually. Detailed chord editing and MIDI export are available from the same project. Remaining feature coverage and review gates: [E10-C/D report](audit/2026-12-03/E10-C_D_CHORD_FILES_COVERAGE_AND_GUIDED_UX.md). |
| Desktop Detail Editor | [Workspace](../app/ui/main_window.py), [piano roll](../app/ui/piano_roll.py), [chord catalogue](../app/ui/chord_types_dialog.py) | The desktop editor opens with chord entry. Selecting a chord in the list or piano roll reveals its note names and C-to-C keyboard diagram. The root fills the entire key in the theme accent. Project and timing options and the theory panel open on demand. Harmony and the editor can browse all 31 chord templates for the current root and use them explicitly. The four main workspaces use the Bento grid margin, card gap and standard card insets. |
| Universal instrument and musical timeline (E10-B) | [`KeyboardDock`](../app/ui/keyboard_dock.py), [`PianoRoll`](../app/ui/piano_roll.py), [ADR-018](../decisions/ADR-018-music-keyboard-domain.md) | Merged in PRs [#282](https://github.com/n05a-design/steps/pull/282) and [#283](https://github.com/n05a-design/steps/pull/283). One full-width keyboard remains mounted in the lower fifth across workspaces and Settings; the reusable C-to-C diagram marks root/chord/scale membership with non-color cues, while the dock shows selected-chord context and held-key feedback. Progression and comparison timelines show actual MIDI pitches, chord spellings, start ticks and durations, with meter-aware bar/beat rulers and an empty-progression state. E10-B's tempo-map session gap is historical and tracked separately in E10-B.1. |
| Tempo-map integrity and musical timeline (E10-B.1) | [`ProgressionSession`](../src/steps/progression/session.py), [`TempoMap`](../src/steps/models/timeline.py), [`PianoRoll`](../app/ui/piano_roll.py), [ADR-017](../decisions/ADR-017-midi-export-v01.md), [ADR-018](../decisions/ADR-018-music-keyboard-domain.md) | Merged in PR #284 at `74f37dc660ec0b23194bd628e614475eb014d993`. Retains all validated tempo points through session load/save and undo/redo; `tempo_bpm` mirrors tick zero; global BPM edits proportionally scale all points at fixed ticks and reject atomically when any result is outside 20–400 BPM. The shared piano roll uses piecewise tick-to-seconds conversion, while bar/beat and note timing remain in PPQ. Session MIDI export emits all project tempo points under the existing ADR-017 contract. Existing storage fields suffice; no schema migration or second tempo engine. Historical implementation, CI, artifact, and outstanding human-acceptance evidence: [E10-B.1 report](audit/2026-12-03/E10-B1_INTEGRATION_AND_TEMPO_INTEGRITY.md). |
| E10-C/D coverage and guided UX | [Coverage report](audit/2026-12-03/E10-C_D_CHORD_FILES_COVERAGE_AND_GUIDED_UX.md), [current integration status](audit/2026-12-04/E10_PROJECT_STATUS_AND_ONEDRIVE_HANDOFF.md), [research gap](../research/gaps/E10-C_DARK_HARMONY_AND_RELATIONSHIP_REVIEW.md) | Merged in PR #285 at `111a3ee78fc4610e35d936c3e69561737e78d3d3`. The feature matrix distinguishes implemented interaction from incomplete theory coverage and review-blocked teaching claims. This slice fixes the key caption and exposes the existing localized C-to-C diagram legend; it adds no theory rule, data format, MIDI behavior, or release claim. Human product, music, language, accessibility, and platform review remain open. |
| Harmonic Map & Composition Context | [`src/steps/progression/harmonic_map.py`](../src/steps/progression/harmonic_map.py), [`app/ui/harmonic_map_dialog.py`](../app/ui/harmonic_map_dialog.py), [`app/ui/harmony_workspace.py`](../app/ui/harmony_workspace.py) | Deterministische, UI-unabhängige Harmonische Map für die sieben diatonischen Modi Ionisch, Dorisch, Phrygisch, Lydisch, Mixolydisch, Äolisch und Lokrisch. Tonika und Modus bilden einen transienten Preview-Kontext; Dreiklänge und Septakkorde sind explizit wählbar und Graph, Liste, Detail und Keyboard zeigen denselben ausgewählten Akkord. Akkordauswahl ändert die aktive Progression erst durch den ausdrücklichen Übernahme-, Einfüge- oder Ersatzbefehl. Der Moduswechsel löscht oder transponiert keine bestehenden Akkorde. Gemeinsame Tonklassen und konkrete gemeinsame Töne werden deterministisch angezeigt; funktionale Interpretationen bleiben getrennt und nicht kontextlos. Sekundärdominanten, Modal Interchange und Tritonussubstitution werden nicht erfunden. |
| Advanced Harmony | [`src/steps/progression/advanced_harmony.py`](../src/steps/progression/advanced_harmony.py) | Der Harmony Workspace bietet Sekundärdominanten und parallele Modal-Interchange-Kandidaten als getrennte Vorschauperspektiven. Sekundärdominanten verwenden die bestehende Roman-Numeral-Auflösung, behalten mögliche Zielakkorde sichtbar und duplizieren die reguläre Dominante nicht. C-Äolisch liefert z. B. Eb/bIII, Fm/iv, Ab/bVI, Bb/bVII und Dm7b5/iiø7 als Entlehnungen in C-Dur. Kandidaten enthalten Tonvorrat, aktive/aktive-fremde Tonklassen und Herkunft; keine Kandidatenmutation, kein Harmonie-Ranking und keine Modulationsbehauptung. |
| Creative Variations | [`src/steps/progression/composition.py`](../src/steps/progression/composition.py), [`app/ui/harmony_workspace.py`](../app/ui/harmony_workspace.py) | Bestehende immutable `ProgressionVariation`-Funktionen liefern temporäre Transpositions-, Ersatz- und Timing-Vorschauen. Der Harmony Workspace zeigt Original und Alternative in vergleichbaren 480-PPQ-Piano-Rolls, erklärt geänderte Ereignispositionen und bietet ausdrückliches Übernehmen oder Verwerfen. Das Übernehmen verwendet einen vorhandenen atomaren Progressionsbefehl und ist undo-/redo-fähig. Projektmutationen und Workspace-/Projektwechsel invalidieren temporäre Varianten. |
| E08-C Product Quality Closure | [`docs/audit/2026-12-01/E08-C_QUALITY_CLOSURE.md`](audit/2026-12-01/E08-C_QUALITY_CLOSURE.md) | Dashboard-Piano-Roll aus echten Session-Voicings, Harmonic-Map-Listenalternative und 84 Tonika-/Modus-Matrix sind technisch umgesetzt und automatisiert geprüft. Native Screenshots, Screenreader-, DAW- und menschliche Fachabnahmen bleiben separat ausgewiesen. |
| Zeit-, Swing- und Drum-Datenmodelle | [`src/steps/models/`](../src/steps/models/README.md) (`timeline.py`, `swing.py`, `drums.py`) | Typisierte Kernmodelle für Tick-/PPQ-Zeitachsen (`480 PPQ` nach ADR-007), Swing-Parameter und Drum-Patterns; produktive Drum-Bearbeitung in der Desktop-App bleibt nach ADR-013 für v2 zurückgestellt. |
| Verifikation, MVVE & lokale/Cloud-KI-Evaluation | [`scripts/check_music_audit_mutations.py`](../scripts/check_music_audit_mutations.py), [`tests/fixtures/mvve/README.md`](../tests/fixtures/mvve/README.md), [`scripts/run_skill_benchmark_pilot.py`](../scripts/run_skill_benchmark_pilot.py), [`scripts/local_ai_benchmark.ps1`](../scripts/local_ai_benchmark.ps1) | Dauerhafte SHA-256-gebundene 56-Stellen-Mutationsreferenz (`mutation_cohort_v21.json`), getrennte dynamische Weekly-Mutationen, externe Oracles (`music21`, `Tonal`, `Mido`) sowie providerunabhängige A/B/C/D-Evaluations-Engine (primär lokal über LM Studio Loopback für `qwen/qwen3.8-27b`, optional OpenAI mit \$6-Limit; [Leitfaden](audit/2026-11-29/LOCAL_AI_EVALUATION_GUIDE.md) & [Readiness-Bericht](audit/2026-11-29/FINAL_SYSTEM_READINESS_REPORT.md)). Live-Modellläufe bleiben `NOT_RUN`, 10 musikalische Release-Bereiche bleiben `BLOCKED`. |

Der Next-Chord-Explorer zeigt Relationsart, theoretischen Rahmen und Begründung.
Die konkreten Modellbegründungen stehen in der UI-Sprache. Die Akkordsymbole
stammen aus der Projektnotation. Die API behält die bisherige Erklärung und
ergänzt den Begründungsschlüssel und das Ausgangssymbol. Fundstellen und
redaktionell geprüfte Lerntexte behalten ihre Originalsprache.
Bei hinterlegter Fundstelle prüft er das Produktquellenregister und zeigt Titel,
Abschnitt oder Beispiel und URL. Die Fundstelle erklärt das theoretische
Konzept. Rechenregeln und Arrangementideen erscheinen mit ihrem eigenen Status.
Die Übernahme bleibt gesperrt, bis ein gültiger Kandidat ausgewählt ist.
Das Quellenmenü öffnet die hinterlegten Literaturseiten für die Auswahl und
den angehefteten Vergleich. Beim Öffnen werden Projektrevision, Kandidat
und Quellenregister erneut geprüft. Modellregeln und Arrangementideen
haben keine Menüeinträge.


Die Desktop-Transposition verschiebt Tonart, Akkordgrundtöne und Slash-Bässe
um dasselbe geschriebene Intervall. Im C♯-Dur-Kontext wird aus
`C–G–Am–F` nach einem Halbton aufwärts `C♯–G♯–A♯m–F♯` mit den Stufen
`I–V–vi–IV`. Die Aktion übernimmt alle Änderungen gemeinsam und ist
rückgängig zu machen. Wenn keine unterstützte gemeinsame Schreibweise
existiert, meldet der Desktop den Fehler auf Deutsch oder Englisch.

Im Stimmführungslabor verwendet das Power-Profil für Akkorde mit reiner
Quinte Grundton und Quinte sowie den gegebenenfalls notierten Slash-Bass.
Bei Akkorden ohne reine Quinte bleibt die ursprüngliche Tonauswahl erhalten.
Das Quartalprofil bevorzugt möglichst viele reine Quarten zwischen
benachbarten Stimmen und minimiert danach deren Halbtonbewegung. Dabei
bleiben die gewählten Tonklassen und der Bass erhalten. Wenn die Pop-Anordnung
bereits die meisten erreichbaren Quarten enthält, kann das Quartalprofil
dieselben Noten liefern. Beide Profile sind konkrete Anordnungsregeln für
die Vorschau. Die stilistische und praktische
Abnahme wird separat erfasst. [Open Music Theory, Pentatonic Harmony](https://viva.pressbooks.pub/openmusictheory/chapter/pentatonic-harmony/) · [Matthew Clauhs, Voicings in 4ths](https://www.ithaca.edu/sites/default/files/2021-03/2019-book-chapter-school-jazz-arranging.pdf)

Ein konkretes `Voicing` speichert MIDI-Noten als unveränderliche Folge
in Stimmenreihenfolge. `midi_notes` liefert die Noten nach Tonhöhe
sortiert. Transpositionen und Rotationen erwarten Ganzzahlen.
Bei `SHELL` verwenden Septakkorde und ihre Erweiterungen die Terz bzw.
Suspension und die Septime, Sextakkorde die Terz und Sexte. Dreiklänge
und Add-Akkorde verwenden die Terz bzw. Suspension und die Quinte.
Ein angegebener Slash-Bass liegt unten. `DROP2` setzt eine Auswahl von
genau vier Tonklassen inklusive Slash-Bass voraus. Beim fehlenden
Slash-Bass verzichtet `ROOTLESS` auf den Grundton im gesamten Voicing.

`Cmadd9` und die C-Stufe `iadd9` ergeben C–E♭–G–D. Die theoretische
None liegt 14 Halbtöne über dem Grundton. Das Standardvoicing darf
ihre Tonklasse als Sekunde platzieren. `iadd9(6)` setzt E♭ in den Bass.
Eine Septakkordfigur wie `iadd9(65)` wird abgewiesen.
[Kris P. Shaffer, Lead-Sheet Chord Symbols, S. 1](https://openmusictheory.github.io/Graphics/Handouts/LSandFBsymbols.pdf)
· [Music Theory for the 21st-Century Classroom, § 31.1 Jazz Chord Basics](https://musictheory.pugetsound.edu/mt21c/JazzChordBasics.html)

## Ein Beispiel vom Symbol bis zum Voicing

```python
from src.steps.theory import parse_chord
from src.steps.progression import generate_progression_voicings, get_progression, resolve_roman_degree

assert parse_chord("CM7", "INT").theoretical_intervals == (0, 4, 7, 11)
assert resolve_roman_degree("ii7", "C").symbol == "Dm7"
example = get_progression("PROG-003")
voicings = generate_progression_voicings(example)
assert [v.bass_note % 12 for v in voicings] == [2, 7, 0]
```

Die [Pilotfreigabe](../knowledge/concepts/progressions/README.md) beschreibt den zusätzlichen Zugang zu geprüften Lehrtexten.

In der Bibliothek lässt sich eine Übungskopie um bis zu sechs Halbtöne
in beide Richtungen transponieren und in `INT` oder `DE` anzeigen. Karten
und geladenes Projekt nutzen dieselbe Transposition. Der Fachtext und
seine Fundstellen beschreiben weiterhin die freigegebene Originalfassung.
Die Kopie beginnt mit eigener Undo-Historie und unveränderten relativen
Tonstufen und Ereigniszeiten. Erst das Laden nach der Speicherrückfrage
ersetzt das aktive Projekt.

Für `PROG-028` verwenden Bestandskatalog und Inspektor natürliches e-Moll
als gemeinsamen Bezug. `Em9–Am9–D9–Gmaj9` entspricht dadurch
`i9–iv9–VII9–IIImaj9`. Das [Fachdossier](../knowledge/concepts/progressions/PROGRESSION_BATCH_6_DOSSIER.md#27-prog-028--circle-of-fifths-soul-cycle)
hält die mögliche lokale G-Dur-Lesart getrennt fest.

## Desktop-Prototyp und Produktgrenzen

Beim Öffnen und Speichern übersetzt STEPS Fehler des Dateidialogs und
typische Dateifehler. Wiederherstellung gilt auch bei fehlerhafter
UTF-8-Kodierung. Nach erfolgreicher Wiederherstellung nennt der Dialog die
Sicherung und weist auf Speichern und Speichern unter hin. Wird eine neuere
Schemafassung abgewiesen, behält das aktive Projekt seinen Pfad und seine
Undo-Historie.

Bibliothek, Stimmführungslabor und MIDI-Export binden den Fokus an ihren
Dialog und geben ihn beim Schließen an das zuvor fokussierte Feld zurück.
Die Projektkürzel wirken im Hauptfenster. Bibliotheksvorschau und
Stimmführungsdetails sind per Tab erreichbar und mit Bild auf und Bild ab
scrollbar.

Die Progressionsliste zeigt zu jedem Akkord den Start in Takt, Zählzeit und
Tick sowie die Dauer in Ticks. Im Startfeld lässt sich alternativ eine
absolute Tickzahl ab null eingeben. Nach dem Übernehmen erscheint wieder
Takt:Zählzeit:Tick. Startfehler nennen die Grenzen der aktuellen Taktart.
Start- oder Dauerfehler wählen den Inhalt des betroffenen Feldes zur
Korrektur aus. Escape in einem der Timing-Felder stellt beide gespeicherten
Werte wieder her. Eine erneute Eingabe derselben Werte ändert die Historie
und den aktiven Akkordvorschlag nicht. Beim Hinzufügen und Verschieben scrollt die
Liste zur ausgewählten Zeile. In der fokussierten Liste verschieben
Wahltaste+Auf/Ab (macOS) oder Alt+Auf/Ab (Windows/Linux) das Akkordereignis
um eine Zeile. Sein absoluter Start und seine Dauer bleiben am Ereignis.
Ein Sprachwechsel übersetzt die Zeilen und bewahrt Auswahl, Scrollposition
sowie unfertige Eingaben.
Im Menü „Akkord“ erzeugt „Duplizieren“ eine Kopie mit derselben Dauer direkt
nach dem Ende des ausgewählten Ereignisses. Andere Start-Ticks bleiben
erhalten. So kann die Kopie ein benachbartes Ereignis überlappen.
„In der Mitte teilen“ erzeugt zwei direkt aufeinanderfolgende Ereignisse
mit demselben Akkordsymbol. Bei ungerader Dauer erhält der zweite Teil
den zusätzlichen Tick. Ereignisse mit einem Tick können dupliziert werden.
Beide Aktionen wählen die neue Zeile aus und belegen je einen Undo-Schritt.
Mit fokussierter Liste stehen Cmd+D und Cmd+T auf macOS sowie Ctrl+D und
Ctrl+T auf Windows und Linux zur Verfügung. Die
[ProgressionSession](../src/steps/progression/session.py) kapselt beide
Änderungen als Funktionen für den Controller.

„Songabschnitt benennen“ im Menü „Akkord“ (Cmd+E auf macOS, Ctrl+E auf
Windows und Linux bei fokussierter Liste) lässt am ausgewählten Akkord einen
Abschnitt wie „Vers“ oder „Refrain“ beginnen. Der
[Dialog](../app/ui/section_dialog.py) bietet übliche Namen an und nimmt freien
Text. Ein leeres Feld oder „Abschnitt entfernen“ löscht den Abschnitt. Jede
Änderung belegt einen Undo-Schritt. Der Name steht in der Akkordliste und in der
Piano-Roll; ein Sprachwechsel übersetzt ihn nicht, weil er Projektinhalt ist.
Ein Abschnitt folgt seinem Akkord, wenn dieser durch Einfügen, eine neue
Startposition oder eine Variation mit gleicher Akkordzahl verschoben wird. Wird
der erste Akkord entfernt, beginnt der Abschnitt beim nächsten Akkord desselben
Abschnitts. Gibt es keinen, entfällt er.
Gespeichert werden Abschnitte als Textereignisse auf einer Spur vom vorhandenen
Typ `ANNOTATIONS`. Das Projektschema bleibt unverändert. Fremde Ereignisse und
Zusatzfelder dieser Spuren bleiben erhalten. Texte ohne Akkord an ihrem
Start-Tick erscheinen in der Piano-Roll, im Export und in der Abschnittsliste
des Dialogs.
Der Dialog enthält neben dem Namen die Startposition (Takt:Schlag, optional mit
Tick) und alle Abschnitte des Projekts. Ein Abschnitt kann damit auch zwischen
zwei Akkorden beginnen. Solche Abschnitte bleiben stehen, wenn einzelne Akkorde
verschoben werden, und rücken beim Einfügen eines Akkords davor mit. Zwei
Abschnitte an derselben Position lehnt der Dialog mit einem Hinweis ab.

Das Stimmführungslabor stellt den ausgewählten Übergang in beiden
Vorschauen zuerst dar. Es zeigt die tiefste MIDI-Note beider Akkorde,
die Bewegung je Stimme und die bis zum Ende des Übergangs summierte
Bewegung. Die Summe erscheint bei lückenloser Zuordnung ab dem ersten
Akkord. Bei unterschiedlicher Stimmenzahl nennt die Gesamtübersicht,
wie viele Übergänge in die Summe eingehen. Die Piano-Rolls umrahmen den
Folgeakkord gestrichelt, soweit er im sichtbaren Tickbereich liegt.
Die Analyse folgt der Progressionsliste. Die Piano-Rolls verwenden die
tatsächlichen Projektticks, auch bei Lücken und Überlappungen.

Auf dem Branch `feat/steps-music-keyboard-interactive-engine` (ADR-018,
vorgeschlagen, nicht angenommen) öffnet der Keyboard-Dialog aus dem Werkzeuge-Menü
und der Seitenleiste eine 88-Tasten-Ansicht. Die Progressionsvorschau zeigt das
tatsächlich berechnete Voicing des gewählten Akkords mit Rollen, Grundton und
Basston, optional eine Tonleiter als Ring und den Vergleich mit dem vorherigen
Akkord. Voicing-Typ und Umkehrung sind reine Vorschau. Die freie Eingabe
(Maus, Computertastatur) nennt alle unterstützten Akkorddeutungen mit Gründen;
nur „In Progression einfügen“ verändert das Projekt und ist rückgängig machbar.
Der Übungspilot (sechs Aufgaben) ist ein KI-Entwurf ohne Fachprüfung. Audio
und MIDI-Eingang sind nach ADR-007 nicht enthalten; ADR-019 beschreibt die
Optionen. Details: [Keyboard-Architektur](architecture/KEYBOARD_ARCHITECTURE.md).

Die Anfänger-Voicings berechnen die beste Folge iterativ und verwenden
bereits berechnete Teilpfade. Bewegungsmaß und Auswahl bei Gleichstand
folgen derselben Regel wie zuvor.

Die Python-API des Cross-Domain-Recommenders liefert Vorschläge für Drums,
Piano und Bass mit ausgewiesenem Prüfstatus. Die API gibt keine
Sicherheitswerte aus. [Vertrag für den Prüfstatus](engineering/MUSIC_DOMAIN_AND_MIDI.md#7-fachreview-statt-pseudogenauigkeit)

Der native MIDI-Dateidialog schlägt den Projekttitel als Dateinamen vor. Beim
ersten Export öffnet er für gespeicherte Projekte deren Ordner. Weitere
Exporte im selben Projekt öffnen den zuletzt erfolgreich verwendeten Ordner,
solange er verfügbar ist. Ein Projektwechsel setzt die Ordnerauswahl zurück.

Der Harmonie-Inspektor verwendet für Grund- und Skalentöne die Projektnotation.
Anfänger-Voicings behalten auch bei reduzierten Akkordsymbolen die gewählte
Schreibweise. Die linke Hand spielt den angegebenen Slash-Bass auch bei
akkordfremden Basstönen. Die rechte Hand behält die verminderte Quinte bei
`C7b5` in der vereinfachten Form `C(b5)` mit C, E und G♭. Ausgelassene
Töne werden für das gesamte Voicing bestimmt. Eine Sexte, die im Bass
erklingt, zählt dabei als gespielt. Die Oberfläche zeigt die vereinfachte
Form und tatsächlich ausgelassene Erweiterungen. Sie zeigt gemeinsame Töne, Gesamtbewegung und
größten Sprung in EN/DE. Der ursprüngliche didaktische Hinweis bleibt als
Originaltext gekennzeichnet.

Bei Skalen zeigt der Inspektor eine Tonmengenprüfung. Die am Akkordgrundton
gebildete Skala muss alle theoretischen Akkordtöne und einen expliziten
Slash-Bass enthalten. Liegen benötigte Vorzeichen außerhalb des unterstützten
Schreibbereichs, weist der Inspektor darauf hin. Die Eignung für eine konkrete
Tonart und einen Stil ist eine zusätzliche musikalische Entscheidung. Die Anfängeransicht benennt für jede rechnerisch
bewegte Stimme der rechten Hand den Ausgangs- und Zielton und die vorzeichenbehaftete
Halbtonbewegung. Gemeinsame Tonhöhen in zwei Voicings und liegenbleibende
Stimmen sind unterschiedliche Messgrößen. Historische Originalhinweise aus
dem Pop-Beispiel behalten ihre Kennzeichnung.


Der Inspektor zeigt die harmonische Stufe des ausgewählten Akkordereignisses.
Die Stufenanalyse leitet die Stufe aus der Schreibweise des Grundtons ab.
Sie bestimmt Groß-/Kleinschreibung und Suffix aus der Akkordqualität, zeigt
gängige Umkehrungen mit Generalbassziffern und benennt übrige Slash-Bässe
direkt. Eine chromatische Dominante mit direkt folgendem passendem Ziel kann
als angewandte Dominante erscheinen. Die Anzeige bildet eine mögliche
harmonische Lesart ab. Mehrdeutigkeit, Phrasenabschluss und die gehörte Tonika
erfordern weiteren musikalischen Kontext.

Der Wissensadapter nutzt dieselbe Prüfung für registrierte Quellen,
Claim-Fingerprints und menschliche Freigabebelege wie der App-Lernkatalog.
Er beantwortet exakte Abfragen im Pilotumfang mit sämtlichen Fundstellen.
Leere, nicht zugeordnete und unbelegte Fragen liefern `NO_EVIDENCE`.
Für das mehrdeutige B ohne Notationsangabe fordert der Adapter eine
Schreibkonvention an. Der [Knowledge-Skill](../skills/steps-knowledge/SKILL.md)
beschreibt den verfügbaren Umfang und seine Grenzen.

Der Next Chord Explorer zeigt pro ausgewähltem Kandidaten die EN/DE-Beziehung,
die Originalerklärung und deren Provenienz. Beim Öffnen liegt der Fokus auf
dem ersten Vorschlag. Pfeiltasten wechseln die Vorschau, Enter oder
„Auswahl hinzufügen“ fügt den Akkord ein und fokussiert die Progression. Mit
Umschalt+Tab ist die schreibgeschützte Begründung erreichbar. Beim Wechsel
der Oberflächensprache bleibt die Auswahl erhalten, solange Projekt und
Ausgangsakkord unverändert sind. **Auswahl vergleichen** hält einen
Kandidaten fest und zeigt bei Auswahl eines anderen Kandidaten beide
Beziehungen, Begründungen und Provenienzen in der Vorschau. Der Vergleich
übersteht einen Sprachwechsel im selben Kontext. Ein Projekt- oder
Ausgangsakkordwechsel verwirft ihn. Einfügen bleibt an die aktuelle
Listenauswahl gebunden. Die Anwendung
prüft bei identischem Akkordsymbol auch den konkret gewählten Vorschlag.
Der Explorer unterscheidet einen berechneten Grundtonabstand von einer
möglichen Auflösung. Stilbezogene Vorschläge prüfen die dafür benötigte
Akkordqualität. Die Jazzfortsetzungen ii⁷–V⁷–Imaj7 und iiø⁷–V⁷–i⁷
sind im passenden Dur-/Mollkontext wählbar.
Für Python-Aufrufer sind `source_id` und `source_locator` optional.
`evidence_kind` kennzeichnet `MODEL_RULE`, `LITERATURE_REFERENCE` oder
`CREATIVE_SUGGESTION`. Die Literaturverweise beziehen sich auf die
Tritonussubstitution, Tonikalisierung, das Doo-Wop-Schema und den Jazz-ii–V–I.
Die unabhängige Freigabe der konkreten Empfehlungen steht aus.
Erfordert eine einzelne Vorschlagsregel ein nicht unterstütztes dreifaches
Vorzeichen, wird diese Option ausgelassen. Die übrigen Vorschläge bleiben
in INT oder DE abrufbar. Die geschriebene Stufe wird dabei erhalten.
Die MIDI- und Projektformate folgen denselben Verträgen.

Der bestehende Desktop-Einstieg ist mehr als ein theoretischer Architekturentwurf:
die Tkinter-Shell ist unter `app/ui/main_window.py` implementiert und
`tests/test_desktop_app_entrypoint.py` prüft GUI-Initialisierung, Tastenkürzel
und den Save/Open/MIDI-Exportpfad mit echten Session- und Controller-Objekten.
Außerhalb des strikten Smoke-Modus darf ein fehlendes Display den Test
überspringen; die CI-Smoke-Jobs setzen `STEPS_REQUIRE_DESKTOP_TK=1` und schlagen
bei fehlendem Tk fehl. Ubuntu nutzt Xvfb; Windows und macOS nutzen eigene Runner.
Diese Runner-Konfiguration ersetzt keine menschliche Accessibility- oder
Plattformabnahme.

Das ist **kein** Nachweis für eine veröffentlichungsreife Desktop-App. PR #158
ergänzt Save/Open mit Rückfrage bei ungespeicherten Änderungen; PR #159 ergänzt
die MIDI-Dateiauswahl und Sprachumschaltung. Dieser Arbeitszweig verbindet
Hinzufügen, Ändern, Entfernen, Verschieben und Undo/Redo mit der UI und weist
ungültige Eingaben sichtbar ab. Die Bedienpfade sind headless getestet. Noch offen sind
native Accessibility-/Plattformprüfung, unabhängige Übersetzungsabnahme,
Wiederherstellungs- und Kompatibilitätsabnahme, Installer und Benutzerabnahme. Die
[1.0.0-Readiness-Matrix](product/V1.0.0_PRODUCT_CONTRACT.md#readiness-and-gap-matrix)
ordnet diese Lücken nach Status.

`ProgressionSession.export_midi_file()` verwendet den ADR-017-Export mit
Conductor-, Chords- und Bass-Spur. Die Akkordspur enthält genau vier
CLOSE-Stimmen im Bereich MIDI 48–72. Der Abstand von der tiefsten zur
höchsten Akkordstimme beträgt höchstens eine Oktave. Dreiklänge werden
mit dem Grundton verdoppelt. Erweiterungsakkorde verwenden Grundton,
Terz, Septime und die höchste Erweiterung. Ein Slash-Bass wird separat
auf der Bassspur ausgegeben.
Tempo, Taktart, passende Dur-/Moll-Tonartmetadaten und individuelle
Event-Startzeiten/-Dauern bleiben erhalten; deutsches `B` und `H` bleiben
getrennte Tonarten. Zehn SHA-256-Golden-Fälle prüfen den Session-Export auch
mit dem separat implementierten `SMFParser`; das ersetzt keine DAW-Abnahme.
Der Widget-Test speichert und öffnet ein Projekt über die native Tk-Verkabelung und prüft Bibliothek, Akkordvorschlag, Stilvergleich und SMF-Format 0. Der ergänzende Installations-Smoke verifiziert die Ressourcen aus dem Wheel und der [macOS-Entwicklungsbuild](../tests/native_ui/README.md) ergänzt den lokalen Start über ein App-Bundle. Der Bundle-Bau prüft die Ressourcen, den EN-/DE-Start und einen MIDI-Export aus der gepackten Anwendung und schreibt einen SHA-256-Nachweis. Unabhängige DAW-Importe sind weiterhin
nicht belegt. Das [DAW-Prüfprotokoll](quality/MIDI_DAW_MANUAL_PROTOCOL.md)
liefert einen Generator mit SHA-256-Manifest für sechs reproduzierbare
Importdateien einschließlich überlappender Einsätze in SMF 0 und 1.
Das lokalisierte MIDI-Exportstudio reicht optionale `CLOSE`/`DROP2`/`ROOTLESS`,
`FIXED_GAP`/`PERCENT_95` und SMF-Format-0/1-Einstellungen über Controller und
Session an denselben ADR-017-Exporter weiter. Die bisherigen CLOSE-/10-Tick-/
Format-1-Standards gelten, wenn CLOSE für die Progression verfügbar ist.
Für DROP2 sinkt die zweithöchste Stimme der exportierten CLOSE-Lage
um eine Oktave. Voraussetzung sind vier verschiedene Tonklassen.
Bei Bedarf verschiebt der Exporter die gesamte resultierende Lage
um eine Oktave. Passt sie so
nicht in MIDI 48–72, ist DROP2 für den betreffenden Akkord nicht verfügbar.
Die getrennte Bassstimme folgt weiterhin dem Slash-Bass oder Grundton.
Die Voicing-Prüfung verwendet dieselbe Tonhöhenauswahl wie der Exporter.
Das Optionsfenster deaktiviert inkompatible Modi und nennt jeweils den ersten
blockierenden Akkord. Es prüft die Auswahl erneut vor der Dateiauswahl.
Die Timing-Vorschau verwendet die absoluten Start-Ticks und die tatsächlich
exportierten Notenlängen für das gewählte Voicing. Sie zählt jeden Einsatz,
der vor dem Ende einer vorherigen Note mit gleicher MIDI-Tonhöhe und
gleichem Kanal beginnt, und nennt den ersten betroffenen Tick. Gleichzeitige
Einsätze zählen ab der zweiten Note. Treffen Ende und nächster Start auf
demselben Tick zusammen, zählt der Einsatz als überlappungsfrei. Die Vorschau
ist informativ. Die Exportdatei folgt weiterhin ADR-017.
Die Vorschau zeigt zusätzlich Spurzahl, frühesten Notenbeginn, spätestes
Notenende und MIDI-Umfang sowie Notenzahl je Kanalgruppe. Sie verwendet
dieselben Notenereignisse wie der ADR-017-Exporter und aktualisiert sich
bei Format-, Voicing- oder Längenwechsel. Änderungen am Projektstand
zwischen Vorschau und Dateiauswahl stoppen den Export vor dem Schreiben.

Der Exporter schreibt die vollständige MIDI-Datei zunächst in ein temporäres
Verzeichnis im Zielordner und ersetzt das Ziel erst nach einem erfolgreichen
Schreibvorgang. Bei einem Schreib- oder Ersetzungsfehler bleiben die vorhandenen
Dateibytes erhalten. Der Dialog beschreibt Dateifehler in EN/DE und bleibt für
einen weiteren Versuch geöffnet. Type 0 führt alle
exportierten Inhalte in einer Spur zusammen. Dies ist ein automatisierter
Desktop-Exportpfad, keine unabhängige DAW- oder Accessibility-Abnahme.
Der Projekt-Exporter interpretiert Textpayloads nur auf `CHORDS`-Spuren als
Akkordsymbole; fehlerhafte Akkordsymbole werden nicht still ausgelassen,
sondern werfen den Akkordfehler. Listen- und Einzelnoten-Payloads müssen
Ganzzahlen im MIDI-Bereich 0–127 enthalten; ungültige Noten erzeugen einen
Exportfehler statt eines unvollständigen Exports. Text auf `ANNOTATIONS`-Spuren
wird als Marker-Metaereignis (`FF 06`, UTF-8) auf die erste Spur geschrieben.
Der Desktop-Export nach ADR-017 schreibt Songabschnitte auf dieselbe Weise und
nennt ihre Anzahl in der Vorschau. Ohne Abschnitte bleibt die Exportdatei
bytegleich.

[Testanleitung](../tests/README.md) · [Quellen und Archiv](../archive/INDEX.md)

## E11-Abschluss und TC-00

Mit [#303](https://github.com/n05a-design/steps/pull/303) sind gemeinsamer Akkordkatalog, kontextbezogene Bibliotheksbeispiele, Dock-Fokus und kompakter Guided-Arbeitsbereich auf [`ab0c815`](https://github.com/n05a-design/steps/commit/ab0c81523329409760222449bddf8992a09c7e2a) integriert. Technische und native Nachweise stehen in der [Verifikation](product/tulip-chords/VERIFICATION.md#tc-00-integrated-evidence). Die menschliche Produktabnahme läuft unter #151. [TC-01](product/tulip-chords/READINESS_GATE.md) wartet auf die offenen Entscheidungen und Fachprüfungen.

Der E11-Integrationssprint ergänzte MIDI-Exportbestätigung, native macOS-Dateinamen, Akkordzählung EN/DE, Tempo-Entwurf sowie Piano-Roll-Auswahl und Folgeakkordvorschau ([#316](https://github.com/n05a-design/steps/pull/316), [#317](https://github.com/n05a-design/steps/pull/317), [#319](https://github.com/n05a-design/steps/pull/319), [#320](https://github.com/n05a-design/steps/pull/320), [#321](https://github.com/n05a-design/steps/pull/321)). Die [Main-CI](https://github.com/n05a-design/steps/actions/runs/48388745101) war erfolgreich. Gegenüber dem abgelösten [Abnahmekandidaten #318](https://github.com/n05a-design/steps/pull/318) kamen elf Governance-Dateiänderungen hinzu. Produkt- und Packaging-Eingaben entsprechen weiterhin den [drei E11-Entwicklungsbuilds](https://github.com/n05a-design/steps/actions/runs/48317456556). Persönliche Produktabnahme und externe Prüfungen bleiben offen.

### E10-E.2 · Guided Harmony

Dieser Follow-up zeigt Projekttonart und vorübergehend erkundete Tonart separat. Guided Composition reicht den Dur-/Moll-Kontext an die Harmonic Map weiter. Weitere Modi bleiben dort reine Exploration. Der gemeinsame 31-Template-Katalog steht auch im separaten Map-Dialog zur Verfügung. Die Folgeakkordliste nennt den Ausgangsakkord und die Projekttonart. Erst die visuelle Vorschau zeigt gemeinsame Akkordtöne und die vorhandene Modellbegründung bzw. den Review-Hinweis für kreative Anregungen. Die Übernahme bleibt eine separate Aktion.

Die technische Ergänzung schließt die konkreten UI-Lücken bei der Kontextanzeige, dem Katalogzugang und der Erklärung vorhandener Vorschläge aus dem [E10-C/D-Bericht](audit/2026-12-03/E10-C_D_CHORD_FILES_COVERAGE_AND_GUIDED_UX.md). Musikalische Reichweite und unabhängige Prüfung der Empfehlungen, weiterführende Kontext-Lernhilfen, native Accessibility und EN/DE-Abnahme bleiben offen. Full `7alt` und Dark-Harmony-Freigaben bleiben außerhalb des Umfangs.

## GitHub-Nachweis für die Pilotfreigaben

Die App prüft die lokal gespeicherten Freigaben gegen die Fingerabdrücke und kann
die geprüften Pilotbeispiele offline anzeigen. Für die Freigabe eines Git-Stands
prüft `python -B scripts/verify_pilot_review_evidence.py --revision <commit-sha>`
zusätzlich die Originalkommentare per GitHub-API. Bei Netzfehlern oder abweichenden
Belegen schlägt dieser Befehl fehl. Die zwei bestehenden Nachweise behalten ihr
Format. Für neue Freigaben trägt ein zugelassenes Reviewkonto (`n05a-design` oder `timvontrostorff`) eine Zeile
`STEPS-APPROVED <claim-id> <fingerprint>` in einen PR-Kommentar ein. Datum ist
der Tag der Erstellung in UTC. Nach einer Bearbeitung ist ein neuer Kommentar
erforderlich. Eine fachliche Prüfung der Fundstelle bleibt Teil des Reviews.

Der Workflow `Pilot review evidence` vergleicht die Daten des Merge-Kandidaten
mit diesen Nachweisen. Er führt den Prüfer aus dem Basiscommit aus und meldet
`steps/pilot-review-evidence` auf dem PR-Commit. Nach Einführung auf `main` muss
der Repository-Verantwortliche diesen Status als erforderlichen Check und
menschliche Freigaben für Änderungen am Prüfer, Workflow und den Reviewkonten
über die Repository-Regeln absichern. Bei geänderter Basis oder widerrufenem
Beleg vor der Freigabe einen frischen Lauf verlangen. Für einen Release den
Belegcheck für den exakten Release-Commit ausführen.

## Local advanced headless development, 30 November 2026

Branch codex/steps-advanced-music-development adds structured harmony and scale inspection, tonal candidates and cadence evidence, reversible multi-chord variations, bounded piano layouts, generated practice, timeline diagnostics and typed music requests in the existing CLI. The integrated project scenario uses existing undo/redo, persistence and MIDI export. Human musical acceptance, native audio/MIDI and production drum editing remain separate gates. [Development evidence and run commands](audit/2026-11-30/ADVANCED_MUSIC_DEVELOPMENT.md)
