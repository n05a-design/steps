---
name: glide-shell
description: Applies the glide-shell Glide contract in STEPS.
---

# Glide Shell

Produktarbeit auf dem festgelegten Framework-Stand fortsetzen. Für die Entwicklung gelten [Q1–Q5](../../../GLIDE_DEVELOPMENT_CONTRACT.md#produktentwicklung-und-prüfstufen) nach Risiko. Vollprüfungen bündeln, Pflichtgates erhalten.

Operative Vorgaben und Prüfbefehle stehen im [STEPS-Entwicklungsvertrag](../../../GLIDE_DEVELOPMENT_CONTRACT.md). Die Glide-Produktanwendung bleibt die Referenz für vorgelagerte Arbeit.

Verwende das [Shell-KI-Handbuch](../../../docs/governance/glide/upstream/GLIDE_SHELL_KI_HANDBUCH.md), das [Architekturkonzept](../../../docs/governance/glide/upstream/GLIDE_SHELL_FRAMEWORK_KONZEPT.md) und die [Übernahmeanleitung](../../../glide_shell/AKTUALISIERUNG.md). Laufzeitquellen ausschließlich aus dem gemeinsamen Checkpoint (`glide_shell` 0.27.3, siehe `GLIDE_INTEGRATION_MANIFEST.json`). Nutze öffentliche APIs, prüfe Wiederholungs-Upgrades mit `scripts/rehearse_glide_adoption.py` und verifiziere mit `python -B -m glide_shell.selftest` sowie der STEPS-Konformitätsprüfung.

[Original (bd67a96d)](https://github.com/n05a-design/glide-to-do/blob/bd67a96ded47f40a6c5ce14d6ddf3aef22fb2e88/.agents/skills/glide-shell/SKILL.md)
