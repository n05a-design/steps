---
name: glide-bento
description: Applies the glide-bento Glide contract in STEPS.
---

# Glide Bento Box System

Produktarbeit auf dem festgelegten Framework-Stand fortsetzen. Für die Entwicklung gelten [Q1–Q5](../../../GLIDE_DEVELOPMENT_CONTRACT.md#produktentwicklung-und-prüfstufen) nach Risiko. Vollprüfungen bündeln, Pflichtgates erhalten.

Operative Vorgaben und Prüfbefehle stehen im [STEPS-Entwicklungsvertrag](../../../GLIDE_DEVELOPMENT_CONTRACT.md). Die Glide-Produktanwendung bleibt die Referenz für vorgelagerte Arbeit.

Verwende das [Architekturkonzept](../../../docs/governance/glide/upstream/GLIDE_BENTO_SYSTEM_KONZEPT.md) und den [Bento-Vertrag](../../../glide_bento/BENTO_DESIGN_CONTRACT.md). Hostdaten bleiben in STEPS. Nutze `BentoContext` mit Host-Providern, die vorhandene Layoutplanung für 616 und 932 px Inhaltsbreite sowie `settings_view.product_pages` (`ProductAboutView` ohne Familie, `PortfolioView` mit markierter aktueller App) für „Über diese App“ und „Weitere Projekte“ und `LicenseView` mit `Entitlements` für die Lizenzseite, jeweils als Seiten der gemeinsamen `SettingsView` (kein zweites Fenster). Gespeicherte Einstellungen, Draft und musikalische Session bleiben unberührt; STEPS hat keine Premium-Funktion. Prüfe mit `python -B -m glide_bento.selftest` und dem produktiven Tk-Test.

[Original (bd67a96d)](https://github.com/n05a-design/glide-to-do/blob/bd67a96ded47f40a6c5ce14d6ddf3aef22fb2e88/.agents/skills/glide-bento/SKILL.md)
