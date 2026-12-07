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

## TC-00 technical comparison

The [ORC-1 hardware](https://telepathicinstruments.com/products/orchid-orc-1) and [Orchid V](https://telepathicinstruments.com/products/orchid-v-plugin) are functional product references. The two A1 publications identify Telepathic Pty Ltd and share the Australian priority reference AU2024903884. Claim 1 in each describes a combination of root input, chord-type input, a range-start input, selection of chord tones in the resulting one-octave range, and output to a sound generator. Claims 4 and 5 address the dial and the use of an inversion in that range. [EP4749613A1](https://patents.google.com/patent/EP4749613A1/en#claims) · [US20260155125A1](https://patents.google.com/patent/US20260155125A1/en#claims)

The proposed STEPS Foundation uses the existing independently developed `ChordDefinition`, interval tables, written spelling and conventional typed voicing routines. The C-to-C keyboard is a fixed pitch-class diagram. The standard MIDI writer exports a saved progression at explicit project ticks. The Foundation scope excludes a user-adjustable one-octave window for automatic inversion choice and associated real-time synthesis/routing, as well as vendor UI, code, graphics, firmware, presets and sounds. Applying typical range and hand constraints in exploratory layouts remains subject to review of the proposed interaction.

For G4, the owner must identify target jurisdictions and the exact implementation to submit for specialist patent and naming review. Ask the reviewer to check the current status and relevant claims in official registers, map them to the proposed operations and assess any changes or exclusions. The product-reference original cited by TC-PRE remains unlocated. No freedom-to-operate or trademark clearance has been recorded.
