---
name: glide-bento
description: Applies the glide-bento Glide contract in STEPS.
---

# Glide Bento Box System

Operative Vorgaben und Prüfbefehle stehen im [STEPS-Entwicklungsvertrag](../../../GLIDE_DEVELOPMENT_CONTRACT.md). Die Glide-Produktanwendung bleibt die Referenz für vorgelagerte Arbeit.

Verwende das [Architekturkonzept](../../../docs/governance/glide/upstream/GLIDE_BENTO_SYSTEM_KONZEPT.md) und den [Bento-Vertrag](../../../glide_bento/BENTO_DESIGN_CONTRACT.md). Hostdaten bleiben in STEPS. Nutze `BentoContext` mit Host-Providern, die vorhandene Layoutplanung für 616 und 932 px Inhaltsbreite sowie `ProductAboutView` (`include_current_in_family=False`) für „Über STEPS“ und die Produktfamilie. Prüfe mit `python -B -m glide_bento.selftest` und dem produktiven Tk-Test.

[Original (bd67a96d)](https://github.com/n05a-design/glide-to-do/blob/bd67a96ded47f40a6c5ce14d6ddf3aef22fb2e88/.agents/skills/glide-bento/SKILL.md)
