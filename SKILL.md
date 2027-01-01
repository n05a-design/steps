---
name: steps-project
description: Einstieg und Arbeitsrouten für die STEPS-Entwicklung; kein eigenständiger musiktheoretischer Wissensspeicher.
---
# STEPS – Projekt-Workflow

Produktarbeit auf dem festgelegten Framework-Stand fortsetzen. Für die Entwicklung gelten [Q1–Q5](GLIDE_DEVELOPMENT_CONTRACT.md#produktentwicklung-und-prüfstufen) nach Risiko. Vollprüfungen bündeln, Pflichtgates erhalten.

1. **Kontext und Scope:** `README.md`, `docs/project/`, `docs/architecture/` prüfen.
2. **Fachliche Aussagen:** `knowledge/` und `knowledge/sources/registry.yaml` heranziehen; nur verifizierbare Belege nennen.
3. **Harmonieaufgaben:** Für freigegebene STEPS-Lerninhalte den Pilotkatalog über `app/knowledge.py` verwenden. Fachliche Aussagen mit den dort hinterlegten Fundstellen belegen. Forschungsdaten und historische Coach-Notizen als solche kennzeichnen.
4. **Migration:** `docs/architecture/migration.md` und das lokale Audit/Manifest verwenden.
5. **Umsetzung:** Die Musiklogik und ihre Tests in `src/steps/` weiterentwickeln. `app/` bindet sie an die Anwendung an.
6. **Review und Integration:** Risiko und Freigaben nach der [Review-Matrix](docs/governance/CONTINUOUS_MAINTENANCE.md#review-and-authorization) am konkreten PR-Stand dokumentieren. Agentenreview, CI, Owner-Review, Merge-Autorisierung, Integration, Produktabnahme, externe Prüfung und Release-Freigabe getrennt belegen.
7. **Abschluss:** Änderungen, Risiken, Quellen, Tests und nicht abgeschlossene Punkte übergeben.

## Gebündelte Integration

Zusammengehörige freigegebene Branches auf aktueller Main-Basis in einem Kandidaten bündeln. Gemeinsamen Merge-Tree nach Q1–Q5 risikogerecht prüfen. Nachweise nur bei identischen relevanten Eingaben und zulässiger Wiederverwendung übernehmen. Pflichtgates und direkte Main-Prüfungen erhalten. Einzelmerges für dringende unabhängige Fixes, getrennte Releases, Sicherheits- oder Datenintegritätsrisiken, fachlich notwendige Trennung oder verbindliche Repository-Vorgaben.
