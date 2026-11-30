# STEPS – Arbeitsvertrag für Codex und andere Agenten

1. **Erst inventarisieren, dann verändern:** aktuelle `main`-SHA, `git status`, Quelle, Lizenz, Dateihashes, interne Verweise, offener Review.
2. **Preservation-first:** keine stillschweigende Löschung, kein Force-Push, kein Rewrite der Historie, keine automatische Entfernung historisch verschiedener Versionen. Exact duplicates sind nur Kandidaten.
3. **Verifikation:** Produkt-, Forschungs- und Archivstand nicht vermischen. `V6.6/V6.7` ist nicht automatisch die App-Version. Keine erfundenen APIs oder Testresultate.
4. **Domänengrenze:** `src/steps/` enthält später die pure und testbare Harmonielehre; `app/` ausschließlich Desktop-Start, UI und Integrationen; `knowledge/` enthält Fakten mit Provenienz.
5. **Musikmodell:** deutsches H/B vs. internationales B/Bb explizit, Enharmonik, Kontext, funktionale Mehrdeutigkeit und alternative Analysen bewahren.
6. **Datenherkunft:** eigene Notizen von fremden Originalen unterscheiden. Keine urheberrechtlich geschützten Volltexte, Screenshots, heruntergeladenen Web-Assets oder Drittanbieter-Quellcodes ungeprüft übernehmen.
7. **Arbeiten in PRs:** Branch, differenzierbare Schritte, Bericht zu Mappings/Integrität, Test-/Linkchecks, Review durch Menschen. Kein direktes Merge nach `main`.
8. **Qualitätsgates:** Syntax, Schemata, Tests, Indexe, Migration-Manifest, keine unerwarteten Dateiverluste und keine neuen binären Großdateien.
9. **Glide First:** Der [Glide-Entwicklungsvertrag](GLIDE_DEVELOPMENT_CONTRACT.md) gilt für allgemeine Anwendungsfunktionen, Gestaltung und Qualitätssicherung.
10. **Kritische offene Fragen:** markieren und in `research/gaps/` dokumentieren, nicht als entschiedenen Stand ausgeben.
11. **Sprachen und Notation:** neue sichtbare UI-/CLI-Texte sind lokalisierungspflichtig. Zielsprachen sind Englisch (`en`) und Deutsch (`de`); die UI-Sprache ist strikt von `INT`/`DE`-Notationskonvention, Tonhöhe und Projektdaten getrennt. Bis ein getesteter i18n-Kern existiert, keine ungetestete zweite Übersetzungslogik anlegen.
12. **Dokumentationspflege:** bei jedem PR die Cross-Domain-Matrix in [`docs/governance/CONTINUOUS_MAINTENANCE.md`](docs/governance/CONTINUOUS_MAINTENANCE.md) prüfen. Öffentliche neue Dokumente sind standardmäßig englisch; bestehende deutsche Originale und historische Quellen nicht still ersetzen. Dokumentation, Tests, menschliche Fachprüfung und Release getrennt ausweisen.

Primärer Kontext: `docs/project/`; Fachbestand `knowledge/`; Workflows `SKILL.md`.

## Glide-Integration

Die Framework-Versionen, Prüfschritte, Portabilitätsgrenzen und Pflichten
stehen im [Integrationsmanifest](GLIDE_INTEGRATION_MANIFEST.json).
Bei UI-Arbeit die Skills [Design](.agents/skills/design-richtlinien/SKILL.md),
[Shell](.agents/skills/glide-shell/SKILL.md) und [Bento](.agents/skills/glide-bento/SKILL.md)
anwenden. Für Daten- und Skill-Verträge gilt [Glide-Aufbau](.agents/skills/glide-aufbau/SKILL.md).
Die musikalische Schicht bleibt frei von Tk und den beiden Frameworks.
