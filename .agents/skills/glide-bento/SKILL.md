---
name: glide-bento
description: Applies the glide-bento Glide contract in STEPS.
---

# Glide Bento Box System

Operative Vorgaben und Prüfbefehle stehen im [STEPS-Entwicklungsvertrag](../../../GLIDE_DEVELOPMENT_CONTRACT.md). Die Glide-Produktanwendung bleibt die Referenz für vorgelagerte Arbeit.

Verwende das [Architekturkonzept](../../../docs/governance/glide/upstream/GLIDE_BENTO_SYSTEM_KONZEPT.md) und den [Bento-Vertrag](../../../glide_bento/BENTO_DESIGN_CONTRACT.md). Hostdaten bleiben in STEPS. Nutze BentoContext mit Host-Providern und die vorhandene Layoutplanung für 616 und 932 px Inhaltsbreite. Prüfe mit `python -B -m glide_bento.selftest` und dem produktiven Tk-Test.

[Original (9ec8f323)](https://github.com/n05a-design/glide-to-do/blob/9ec8f323709de1fe16f89d05de62b21a32e4115a/.agents/skills/glide-bento/SKILL.md)
