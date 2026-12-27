# ADR-006: Datenhaltung – JSON mit ganzzahliger Schemaversion

**Status:** accepted
**Datum:** 2026-11-17
**Entscheidungsträger / Beleg:** Inhaber, Gesamtspezifikation vom 17.11.2026 mit Angleichung an den Bestand

## Kontext
Der Vorschlag lautete JSON + Schema + atomarer Writer für den MVP, eine Datenbank erst nach gemessenem Bedarf. Bestehende JSON-Dateien führen `schema_version` als ganze Zahl (z. B. `GRAPH_AUDIT_PLAN.json`: `1`); die Schemas in `schemas/` heißen „v1“. Laut [`MUSIC_DOMAIN_AND_MIDI.md`](../docs/engineering/MUSIC_DOMAIN_AND_MIDI.md) §6 sind `chord.schema.json` und `progression.schema.json` noch Stubs.

## Entscheidung
- Primäres Speicherformat ist **JSON mit versioniertem Schema**: menschenlesbar, in Git vergleichbar, ohne Zusatzbibliothek lesbar.
- **`schema_version` ist eine ganze Zahl**, beginnend bei `1`, konsistent zum Bestand. Kein zweites Format wie `"0.1.0"`.
- Schreiben atomar (temporäre Datei, dann Umbenennen).

## Auswirkungen
- Jede inkompatible Änderung erhöht `schema_version` und braucht Migrationspfad und Rückwärtslesbarkeit (§6).
- Vor dem Schema werden Testfixtures festgelegt.
- Rückfall: Eine Datenbank kann später als Index neben JSON entstehen.

## Nachtrag 2026-12-27 – Owner-Entscheidung OWNER-02 (Option A)

**Status:** accepted (Präzisierung)
**Datum:** 2026-12-27
**Entscheidungsträger / Beleg:** Owner-Entscheidung `OWNER-02` (Option A) auf Grundlage von [`ADR_006_SCHEMA_VERSION_CONFLICT.md`](../docs/audit/2026-12-27/ADR_006_SCHEMA_VERSION_CONFLICT.md)

Die historische Entscheidung vom 17.11.2026 bleibt dokumentarisch erhalten. Für den produktiven Bestand gilt folgende verbindliche Trennung:

- **Projektdateien (`.stepsproj`):** Verwenden seit dem öffentlichen Release `v0.1.0` das dreiteilige Semver-String-Format für `schema_version` (aktuell `CURRENT_SCHEMA_VERSION = "1.0.0"` in `src/steps/storage/project_io.py` und `schemas/project.schema.json`). Integer-Werte in `.stepsproj` werden weiterhin abgewiesen.
- **Interne Manifeste, Register und Prüfartefakte:** Behalten ihre jeweils definierten ganzzahligen `schema_version`-Verträge (z. B. `GLIDE_INTEGRATION_MANIFEST.json`, `GRAPH_AUDIT_PLAN.json`).
- **Unveränderte Garantien:** Atomares Schreiben (temporäre Datei, anschließend Umbenennen), die definierten Kompatibilitätsmigrationen `MIG-001` bis `MIG-007` gemäß [`PROJECT_SCHEMA_MIGRATION.md`](../docs/architecture/PROJECT_SCHEMA_MIGRATION.md) sowie Backup-/Recovery-Verträge bleiben unverändert.
- **Keine Migration bestehender Dateien:** Vorhandene Projektdateien werden nicht verändert; es wird keine neue Projekt-Schemaversion eingeführt.
