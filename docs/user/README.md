# STEPS verwenden

Der Python-Kern und der Desktop-Prototyp laufen aus dem Repository-Root, die Desktop-App mit `python3 STEPS.pyw`. Die [nativen Entwicklungsbauten](../../.github/workflows/development-builds.yml) für Windows, macOS und Linux bringen Python mit; ein veröffentlichter Installer fehlt noch. Einstellungen und Sicherungen liegen unter Windows in `%APPDATA%\STEPS`, unter macOS in `~/Library/Application Support/STEPS`. Mit `STEPS_DATA_DIR` läuft die App in einem eigenen Ordner, etwa für Tests.

| Einstieg | Inhalt |
| --- | --- |
| [Schnellstart](../../README.md#schnellstart) | Voraussetzungen und erster Parser-Aufruf. |
| [Vom Symbol zum Voicing](../IMPLEMENTATION.md#ein-beispiel-vom-symbol-bis-zum-voicing) | Ausführbares Beispiel für Akkord, Stufe und Stimmführung. |
| [Geprüfte Lernbeispiele](../../knowledge/concepts/progressions/REVIEWED_PROGRESSIONS.md) | Die drei Pilotprogressionen und ihre Fundstellen. |
| [Eingabekonventionen](../theory/API_VERTRAEGE.md) | Notennamen, Tonarten und musikalische Grenzen. |

[Zur Bereichsübersicht](../README.md)
