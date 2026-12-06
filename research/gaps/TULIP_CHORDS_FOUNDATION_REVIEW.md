# Tulip-Chords Foundation review gaps

**Status** Open evidence and decision requests. The [TC-PRE gate](../../docs/product/tulip-chords/READINESS_GATE.md) owns the readiness rating.

| Open item | Evidence required before changing its status |
| --- | --- |
| Foundation rights review | Inventory the exact interfaces and interaction sequences proposed for implementation. Record target markets, rights holders, current patent-family and status evidence and any specialist review needed for each relevant sequence. The supplied development assessment gives EP4749613A1 and US20260155125A1 as leads. Treat their applicability and legal status as unverified. Record owner disposition and any excluded behavior in the accepted scope. |
| Independent design and dependencies | Keep the STEPS design and provenance record for source, imagery, audio, presets and any external dependency. Exclude proprietary code, firmware, factory content and close interface replication. Confirm compatibility and notices under [ADR-004](../../decisions/ADR-004-lizenz-und-marke.md) before importing material. Future backends require their own licensing and packaging checks. |
| Public name | Check the proposed name in the intended markets and relevant classes before external publication. Record owner and qualified reviewer outcome. The internal roadmap identifier can be used for planning. |
| Original research locator | Recover the named Orchid research source from the project archive if needed for TC-00. Preserve the existing source and its rights status. The [source note](../../docs/product/tulip-chords/RESEARCH_REFERENCES.md) records the current indirect reference. |
| Shared keyboard and audio boundaries | Resolve [ADR-018 and ADR-019 scope](../../docs/product/tulip-chords/DECISIONS.md) and verify the shared workspace lifecycle. Keep hardware evaluation tied to the later live-device package. |

Review any unresolved E11-B2/B4 work against the existing E11 integration record and STEPS tracker. Any technical defects uncovered during that review belong in the repository's existing issue tracker.
