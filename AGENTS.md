# STEPS – Arbeitsvertrag für Codex und andere Agenten

Produktarbeit auf dem festgelegten Framework-Stand fortsetzen. Für die Entwicklung gelten [Q1–Q5](GLIDE_DEVELOPMENT_CONTRACT.md#produktentwicklung-und-prüfstufen) nach Risiko. Vollprüfungen bündeln, Pflichtgates erhalten.

1. **Erst inventarisieren, dann verändern:** aktuelle `main`-SHA, `git status`, Quelle, Lizenz, Dateihashes, interne Verweise, offener Review.
2. **Preservation-first:** keine stillschweigende Löschung, kein Force-Push, kein Rewrite der Historie, keine automatische Entfernung historisch verschiedener Versionen. Exact duplicates sind nur Kandidaten.
3. **Verifikation:** Produkt-, Forschungs- und Archivstand nicht vermischen. `V6.6/V6.7` ist nicht automatisch die App-Version. Keine erfundenen APIs oder Testresultate.
4. **Domänengrenze:** `src/steps/` enthält später die pure und testbare Harmonielehre; `app/` ausschließlich Desktop-Start, UI und Integrationen; `knowledge/` enthält Fakten mit Provenienz.
5. **Musikmodell:** deutsches H/B vs. internationales B/Bb explizit, Enharmonik, Kontext, funktionale Mehrdeutigkeit und alternative Analysen bewahren.
6. **Datenherkunft:** eigene Notizen von fremden Originalen unterscheiden. Keine urheberrechtlich geschützten Volltexte, Screenshots, heruntergeladenen Web-Assets oder Drittanbieter-Quellcodes ungeprüft übernehmen.
7. **Arbeiten in PRs:** Branch, nachvollziehbarer Diff, Integritätsnachweis und passende Test-/Linkchecks. Die [risikobasierte Freigabematrix](docs/governance/CONTINUOUS_MAINTENANCE.md#review-and-authorization) bestimmt die erforderlichen Reviews. Für risikoarme PRs genügen dokumentiertes technisches Review, erfolgreiche CI und ausdrückliche Owner-Merge-Autorisierung, sofern die wirksamen GitHub-Regeln dies zulassen. Höhere Risiken und betroffene Fach-, Rechts-, Sicherheits-, Produkt- und Release-Gates behalten ihre jeweiligen menschlichen Freigaben. Kein direkter Push oder Merge nach `main` außerhalb eines PRs.
8. **Qualitätsgates:** Syntax, Schemata, Tests, Indexe, Migration-Manifest, keine unerwarteten Dateiverluste und keine neuen binären Großdateien.
9. **Glide First:** Der [Glide-Entwicklungsvertrag](GLIDE_DEVELOPMENT_CONTRACT.md) gilt für allgemeine Anwendungsfunktionen, Gestaltung und Qualitätssicherung.
10. **Kritische offene Fragen:** markieren und in `research/gaps/` dokumentieren, nicht als entschiedenen Stand ausgeben.
11. **Sprachen und Notation:** neue sichtbare UI-/CLI-Texte sind lokalisierungspflichtig. Zielsprachen sind Englisch (`en`) und Deutsch (`de`); die UI-Sprache ist strikt von `INT`/`DE`-Notationskonvention, Tonhöhe und Projektdaten getrennt. Bis ein getesteter i18n-Kern existiert, keine ungetestete zweite Übersetzungslogik anlegen.
12. **Dokumentationspflege:** bei jedem PR die Cross-Domain-Matrix in [`docs/governance/CONTINUOUS_MAINTENANCE.md`](docs/governance/CONTINUOUS_MAINTENANCE.md) prüfen. Öffentliche neue Dokumente sind standardmäßig englisch; bestehende deutsche Originale und historische Quellen nicht still ersetzen. Dokumentation, Tests, menschliche Fachprüfung und Release getrennt ausweisen.
13. **Gemeinsamer Entwicklungsstand (Owner-Vorgabe 2026-12-08):** Jeder relevante lokale Arbeitsstand wird, sobald er übertragbar ist, auf GitHub (Branch/PR, bei Unfertigem WIP-Commit bzw. Draft-PR) **und** in der gemeinsamen OneDrive-Ablage (`STEPS-Übergaben`, Quellsnapshot/Git-Bundle, Patches, Builds, Nachweise, SHA-256) gesichert; `AGENT_HANDOVER.md` und `FILE_INVENTORY.json` werden danach aktualisiert. Lokal-only gilt nicht als abgeschlossen. Lokale Integrität (`LOCAL_VERIFIED`) und Cloud-Synchronisation (`CLOUD_VERIFIED` oder `CLOUD_NOT_VERIFIED`) separat belegen. Keine aktiven `.git`-Ordner, virtuellen Umgebungen oder Caches über OneDrive synchronisieren. Keine Secrets, personenbezogenen Daten, geschützten Fremdinhalte oder nicht öffentliche Forschung im öffentlichen Repository. Details: [`docs/governance/CONTINUOUS_MAINTENANCE.md`](docs/governance/CONTINUOUS_MAINTENANCE.md) §7.

Primärer Kontext: `docs/project/`; Fachbestand `knowledge/`; Workflows `SKILL.md`.

## Glide-Integration

Die Framework-Versionen, Prüfschritte, Portabilitätsgrenzen und Pflichten
stehen im [Integrationsmanifest](GLIDE_INTEGRATION_MANIFEST.json).
Bei UI-Arbeit die Skills [Design](.agents/skills/design-richtlinien/SKILL.md),
[Shell](.agents/skills/glide-shell/SKILL.md) und [Bento](.agents/skills/glide-bento/SKILL.md)
anwenden. Für Daten- und Skill-Verträge gilt [Glide-Aufbau](.agents/skills/glide-aufbau/SKILL.md).
Die musikalische Schicht bleibt frei von Tk und den beiden Frameworks.

Für die Trennung zwischen zentralen Glide-Designrollen und STEPS-geschützter Musikgeometrie gilt
[`app/ui/glide_roles.py`](app/ui/glide_roles.py). Den gepinnten Stand nennt `GLIDE_INTEGRATION_MANIFEST.json`.
Layoutprüfungen laufen über das offizielle Modul des Checkpoints ([`tests/glide_qa_adapter.py`](tests/glide_qa_adapter.py)),
Übernahmen werden mit [`scripts/rehearse_glide_adoption.py`](scripts/rehearse_glide_adoption.py) geprobt.
Unbestätigte künftige Framework-Verträge dürfen nicht als bereits integriert dargestellt werden.


### Owner-Nachtrag 15.12.2026 – sichtbare Aktionstexte

Statische sichtbare Button-, Menü- und Dialogbeschriftungen enden nicht mit `...` oder `…`.
Aktionen klar benennen, auch wenn sie ein weiteres Fenster öffnen. Das gilt für Deutsch
und Englisch in Glide, Chess & Chains und STEPS. Ein eigenständiges Mehr-Symbol,
semantische Auslassungen in Inhalten, Benutzerdaten und tatsächlich notwendige dynamische
Textkürzung sind keine Aktionssuffixe und werden nicht pauschal ersetzt. Frühere Beispiele
mit Aktionssuffix sind insoweit durch diese Owner-Klarstellung abgelöst.

## Gebündelte Integration

Zusammengehörige freigegebene Branches auf aktueller Main-Basis in einem Kandidaten bündeln. Gemeinsamen Merge-Tree nach Q1–Q5 risikogerecht prüfen. Nachweise nur bei identischen relevanten Eingaben und zulässiger Wiederverwendung übernehmen. Pflichtgates und direkte Main-Prüfungen erhalten. Einzelmerges für dringende unabhängige Fixes, getrennte Releases, Sicherheits- oder Datenintegritätsrisiken, fachlich notwendige Trennung oder verbindliche Repository-Vorgaben.

## SHAYE V1

[Verbindliche Paketprüfung](BUILD.md) für heruntergeladene native Pakete. Quelltests allein reichen nicht. Musikalische Freigaben bleiben eigenständig.

[SHAYE Build & Release Standard V1](SHAYE_BUILD_STANDARD.md) gilt für Paketbau, eigenständige Paketprüfung und Übergabe.
