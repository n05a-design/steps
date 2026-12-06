# Golden-Master

Die JSON-Datei ist der kanonische Golden-Bestand. Der Testspiegel wird aus diesem Master synchronisiert.

| Einstieg | Inhalt |
| --- | --- |
| [Golden-Master](golden_reference_cases.json) | Fall-ID, Eingaben, Sollwerte, Kontext und Testklasse. |
| [Datenvertrag](../GOLDEN_DATA_SOURCE_OF_TRUTH.md) | Herkunft und geschützte Identität. |
| [Testspiegel](../../../tests/golden_cases/README.md) | Synchronisierung und Auswertung. |

Vor einer Korrektur den Fall fachlich belegen und die erforderliche Migration erfassen. Danach aus dem Repository-Root `python -B scripts/build_unified_golden_cases.py --check` ausführen.

[Zur Bereichsübersicht](../README.md)

[64 einzelne Ergänzungsprüfungen](REMAINING_64_AUDIT.json) und [Ergebnisbericht](../../../docs/audit/fable-5.2/GOLDEN_64_QUELLENPRUEFUNG_2026-11-14.md): Originalbestand unverändert; typisierte Modellvorschläge und Quellen-/Fachgrenzen separat.

[Sieben Konflikte: getrennte Revisionsvorschläge](CONFLICT_REVISION_PROPOSALS.json) bleiben ausdrücklich neben dem unveränderten Golden-Master. `python -B scripts/audit_conflict_revisions.py --check` reproduziert 15 Einzelprüfungen.

[E11-B8 Dark Harmony candidates](E11-B8_DARK_HARMONY_CANDIDATES.json) record
current domain output next to a source-bound reading for review; they are not
part of the master or test mirror, and `tests/test_e11_b8_dark_harmony_candidates.py`
guards that separation.

[E10-F Dark Harmony candidates](E10-F_DARK_HARMONY_CANDIDATES.md) are
proposals for independent human review only; they are not part of the
canonical master or test mirror.
