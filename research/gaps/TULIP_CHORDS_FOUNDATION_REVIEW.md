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

## Independent patent and name review brief

**Review basis** 7 December 2026. Proposed first-pass jurisdictions are Germany and other intended EU distribution countries, the United States and Australia. Confirm actual download and distribution territories with the owner, including whether the public GitHub channel will be globally accessible. Include the United Kingdom and any additional territories if in scope. This is a proposed review scope.

| Published family member | Official lookup and evidence |
| --- | --- |
| EP4749613A1, application EP25217957.7 | Published 27 May 2026. The [EPO publication server](https://data.epo.org/publication-server/rest/v1.2/patents/EP4749613NWA1/document.html) confirms the publication. The [European Patent Register](https://register.epo.org/application?number=EP25217957&lng=en) did not return a readable docket in this check. |
| US20260155125A1, application 19/398,643 | Published 4 June 2026. The [USPTO publication](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/20260155125) is available. The [Patent Center docket](https://patentcenter.uspto.gov/applications/19398643) did not return a readable record in this check. |
| AU2025271221A1, application 2025271221 | Published 11 June 2026 according to the [family index](https://patents.google.com/patent/AU2025271221A1/en). The [Australian Patent Search record](https://ipsearch.ipaustralia.gov.au/patents/2025271221) did not return a readable docket in this check. Use [IP Australia's search page](https://ipsearch.ipaustralia.gov.au/patents/) to verify the record. The family claims Australian priority AU2024903884 of 25 November 2024. |

The non-official [family index](https://patents.google.com/patent/EP4749613A1/en#family) lists published EP, US and AU applications as pending at the time checked. Official current status and claim history remain unverified. Obtain dated docket extracts covering grant or abandonment, amendments, assignments, continuations or divisionals and country-specific coverage. Review the latest claims independently of the original A1 text.

| Proposed interaction | Existing STEPS path and boundary |
| --- | --- |
| Choose tonic/mode and root, quality and approved modifiers. | Existing project context and [canonical catalogue](../../src/steps/keyboard/chord_catalog.py) use written chord identity. Further modes are transient. |
| Visualize chord tones, then explicitly select a conventional inversion or a supported voicing profile. | [Chord voicing](../../src/steps/theory/chord.py), [diagnostics](../../src/steps/keyboard/voicing_inspector.py) and the [shared Dock](../../app/ui/keyboard_dock.py) supply spellings and pitches. Written bass is a constraint. The fixed C-to-C keyboard diagram displays pitch classes. The Foundation excludes a movable one-octave pitch window and automatic chord-note or inversion selection driven by that window, including a dial or equivalent interaction. |
| Commit an explicit chord event, save or reopen, then export the project as a MIDI file. | The [session](../../src/steps/progression/session.py) captures written chord and timing. [ADR-017 export](../../decisions/ADR-017-midi-export-v01.md) reads saved project events. Concrete preview pitches remain transient. Internal audio, live MIDI routing and sound generation are excluded from the Foundation. |

Review EP and US claims 1 and 12 on device and software-medium implementations, associated claims 2–5 and 13–16 on moving the range and selecting an inversion, and claims 10–11 and 18–19 on external instruments or plugins. Map the corresponding Australian claims and any amended claims to the proposed flows. Can ordinary register controls, fixed diagrams, explicit inversions or later offline MIDI consumption create material exposure in a proposed market? Which boundary or UI wording should be recorded as an implementation constraint? What changes would require renewed review in TC-05/06?

For naming, check `Tulip-Chords`, `Tulip Chords` and confusingly similar software or musical-instrument marks in the intended markets. Use [TMview](https://www.tmdn.org/tmview/), the [USPTO trademark search](https://www.uspto.gov/trademarks/search) and [Australian Trade Mark Search](https://search.ipaustralia.gov.au/trademarks/search/quick) alongside any local registers and marketplace checks the specialist needs. Confirm relevant goods and services before selecting classes. Give the owner a recorded recommendation on continued internal use, public naming, or renaming.

Provide the review date, territories, claim versions, recorded findings, changes required and any restrictions on distribution or future functionality. G4 remains open until the qualified opinion and owner disposition are recorded.
