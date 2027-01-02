# STEPS Glide development contract

## Produktentwicklung und Prüfstufen

Verbindlich ab 31.12.2026 für die Arbeitsplanung. Frühere pauschale Vollprüfungen pro Änderung oder Wartepflichten zwischen Produkten entfallen. Bestehende Pflichtprüfungen, Merge-, Sicherheits-, Fach- und Release-Gates sowie Inhaberfreigaben bleiben uneingeschränkt wirksam.

Priorität haben nutzbare Funktionen, Fehlerbehebung, Bedienbarkeit und Design, Leistung und Stabilität sowie regelmäßige Releases. Jedes Produkt folgt eigener Roadmap, Version und Abnahme auf seinem festgelegten Shell-/Bento-Stand. Glide First regelt die Wiederverwendung. Keine allgemeine Foundation-Arbeit ohne Produktbedarf. Pro gemeinsamem Schnitt genau ein Integrationsstand, Plattformen liefern Befunde und Gegenproben. Upgrades nur gebündelt bei konkretem Bedarf, Fehler, Kompatibilitätsänderung oder Meilenstein über bestehende Checkpoints und Verträge. Keine automatische Migration.

Risiko und Auswirkungen entscheiden. Sicherheit, Datenintegrität oder grundlegende Stabilität können auch bei einer Zeile eine höhere Stufe verlangen.

| Stufe | Umfang |
|---|---|
| Q1 isolierte Korrektur | Fachtest, betroffene Geometrie, notwendige Statik und direkte Regression |
| Q2 Produktfunktion | Betroffene Units und Integration, Positiv- und Negativfälle, Datenintegrität und benachbarte Abläufe |
| Q3 Komponente | Selbsttests, öffentliche API, Kompatibilität, betroffenes Layout und Design, relevante Consumer und Lieferabgleich |
| Q4 Meilenstein | Gebündelte vollständige Produktprüfung, relevante Plattformen, Performance, Integrität, Stabilität, Dokumentation und Lieferung |
| Q5 Release | Vollständige Releasematrix, native Pakete, Installation, Update, Wiederherstellung, persönliche Abnahmen, Release Notes, Prüfsummen und Freigaben |

Vor Ausführung deckungsgleiche Prüfungen, Kopien und Builds zusammenfassen. Nachweise nur bei erlaubter Wiederverwendung, gleichen relevanten Eingaben und Verträgen, unveränderten Abhängigkeiten sowie vergleichbarer Laufzeit nutzen. Produkt, Tests, Dokumentation, Build-Metadaten und Commitbindung getrennt bewerten. Commitgebundene Belege bleiben beim geprüften Commit. Native GUI-Ressourcen exklusiv nutzen, unabhängige Arbeiten parallel planen.

Eingefrorene Kandidaten unverändert lassen. Während CI auf getrennten Arbeitsständen weiterarbeiten. Keine Polling-Schleifen oder doppelten Läufe. Nur abhängige Schritte warten. Pro Regel eine führende Quelle und knappe Verweise, Spiegel synchron halten. Ergebnisse als Produktnutzen, Fehlerbehebung, Meilenstein, nächste Arbeit und konkrete Blocker berichten. Je Meilenstein Veröffentlichung, qualifizierte Vorabversion, gezielte Korrektur oder konkret begründete Bündelung entscheiden.

Glide First governs general application behavior. Check [Shell](glide_shell/README.md), [Bento](glide_bento/README.md), the [design rules](docs/governance/glide/upstream/DESIGN_RICHTLINIEN.md), then the [system inventory](docs/governance/glide/ADOPTION_MATRIX.md) before implementing a general feature. Prefer either a portable component or a host adapter. Document a missing public API using the [upstream requirements](docs/governance/glide/UPSTREAM_REQUESTS.md). A local exception requires owner approval and an entry in the [integration manifest](GLIDE_INTEGRATION_MANIFEST.json).

## Layer contract

STEPS owns musical computation, project serialization, knowledge, audio, MIDI, and learning evidence. Desktop adapters may use Bento and public Shell APIs. Bento depends on public Shell APIs. Shell has no Bento or STEPS dependency. Runtime framework copies are managed by the upstream checkpoint tools. The pinned source and individual asset digests are recorded in the manifests.

Use the portable [Shell design rules](glide_shell/DESIGN_RICHTLINIEN.md), [Bento design contract](glide_bento/BENTO_DESIGN_CONTRACT.md), and the [pinned Glide design decisions](docs/governance/glide/upstream/ARBEITSRICHTUNG.md) for UI changes. Maintain the STEPS brand, test German and English separately from note spelling, and verify focus, responsive layout and button accessibility under P1–P6, B11 and B15.

## Development and quality

Group implementation and QA phases as in D51. Version STEPS, data formats, domain skills, Shell, Bento and the shared checkpoint independently as in D104 and D109. Use the shared component showcase for visual reference as in D105 and D106. Apply D110 for framework feedback and shared releases. Read the pinned [working direction](docs/governance/glide/upstream/ARBEITSRICHTUNG.md), [document maintenance](docs/governance/glide/upstream/DOKUMENTENPFLEGE.md), [test plan](docs/governance/glide/upstream/05_QA_TESTPLAN.md) and [QA report](docs/governance/glide/upstream/07_QA_BERICHT.md) in conjunction with [STEPS maintenance](docs/governance/CONTINUOUS_MAINTENANCE.md).

Every change accounts for all 22 items in the [portable handover checklist](glide_shell/KI_ANLEITUNG_NEUE_PROJEKTE.md).

1. Requirements
2. Implementation
3. Architecture
4. Design system
5. Tests
6. Regressions
7. Data integrity
8. Versioning
9. System register
10. Documentation
11. User manuals in all supported languages
12. Agent and developer skills
13. Manifests
14. Resources
15. Project layout
16. Development plan
17. Decisions
18. Changelog
19. QA
20. Handover
21. Backup
22. Git and delivery status

Give a reason for inapplicable items. Retain the full STEPS music and knowledge gates. Record GUI, artifact, performance, CI and owner acceptance evidence with the exact source revision and platform. Release notes are rendered locally from actual artifact bytes. Publication requires the separate approval and acceptance described in the integration manifest.

## Framework update and rollback

Use the approved Git-blob checkpoint for the framework versions in the integration manifest. The [upstream update contract](glide_shell/AKTUALISIERUNG.md) defines the CLI. Before a first Bento adoption run `python -B scripts/rehearse_glide_adoption.py CHECKPOINT EVIDENCE_DIR` with an external evidence directory. Keep an external verified backup. Compare the live host recursively against the public interfaces, and exercise both success and partial-copy failure in isolation. If an incomplete first-time Bento copy blocks rollback, first verify and quarantine only that incomplete output outside the host, then use the checkpoint rollback and compare against the original package bytes. Use `python -B scripts/check_glide_integration.py` and both framework self-tests after the update.

The [E07-A delivery report](docs/governance/glide/VALIDATION.md) records current scope and remaining acceptance. Provisional STEPS workspace outer-alignment findings and the Glide handover note are recorded in [GLIDE_HANDOVER_WORKSPACE_ALIGNMENT_2026-12-30.md](docs/governance/glide/GLIDE_HANDOVER_WORKSPACE_ALIGNMENT_2026-12-30.md) pending the central Glide checkpoint update.

## Gebündelte Integration

Zusammengehörige freigegebene Branches auf aktueller Main-Basis in einem Kandidaten bündeln. Gemeinsamen Merge-Tree nach Q1–Q5 risikogerecht prüfen. Nachweise nur bei identischen relevanten Eingaben und zulässiger Wiederverwendung übernehmen. Pflichtgates und direkte Main-Prüfungen erhalten. Einzelmerges für dringende unabhängige Fixes, getrennte Releases, Sicherheits- oder Datenintegritätsrisiken, fachlich notwendige Trennung oder verbindliche Repository-Vorgaben.
