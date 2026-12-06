# E11-B8: Dark Harmony Review Package

**Status:** Prepared for independent human music review. Nothing in this
package approves a claim, a teaching text, a UI surface, or a release scope.
**Repository baseline:** `cc5c20e` (`origin/main`, 2026-12-05).
**Version:** `0.10.0-dev` (unchanged).

## Purpose and boundaries

E11-B8 asks for one review package that gives each Dark Harmony area a
subject assignment for the acceptance scope, literature sources, and Golden
Case candidates outside the master. The package builds on
`src/steps/progression/advanced_harmony.py`, the Guided palette in
`src/steps/progression/guided.py`, `chord_scale_fit` in
`src/steps/keyboard/harmony.py`, and the existing knowledge layer. It follows
[E10-F](E10-F_DARK_HARMONY_COVERAGE_AND_SOURCE_REVIEW.md) and does not repeat
its coverage inventory.

Out of scope by owner decision (2026-12-05):

- no new engine, no new data model, no feature flags;
- no code change in `src/` or `app/`; the findings below are review input,
  not fixes;
- `CLAIM-016` and `CLAIM-067`–`CLAIM-069` stay `REVIEW_REQUIRED` and locked;
- nothing becomes visible in the UI; no unreviewed claim is released.

## Deliverables

| Item | Location | State |
|---|---|---|
| Review package (this file) | `research/gaps/E11-B8_DARK_HARMONY_REVIEW_PACKAGE.md` | For review |
| 14 Golden Case candidates with domain snapshots | [`E11-B8_DARK_HARMONY_CANDIDATES.json`](../../knowledge/research/golden_cases/E11-B8_DARK_HARMONY_CANDIDATES.json) | `PROPOSED_REVIEW_REQUIRED`, not in master or mirror |
| Claims `CLAIM-070`–`CLAIM-075` | `knowledge/sources/MUSIC_SOURCE_CLAIM_REGISTER.csv`, `CLAIM_AUDIT_MATRIX.csv` | `REVIEW_REQUIRED`, human review `AUSSTEHEND`, no production approval |
| Sources `SRC-0053`–`SRC-0058`; extended `SRC-0052` locator | `knowledge/sources/curated_sources_registry.yaml` | Link-only, no text or media bundled |
| Drift and lock guard | `tests/test_e11_b8_dark_harmony_candidates.py` | Checks snapshots, master separation, claim locks, source records |

The guard test is computation evidence only. It fails when domain output
changes, so a later fix must update the snapshot deliberately and cite the
reviewed decision.

## Subject assignment per area

"Proposed scope" is a recommendation for the owner's decision in #151. Until
the reviews close, the default for every area is the owner's visibility rule
from the plan: unreviewed content stays hidden.

| Area | Knowledge domain | Code anchor | Claims | Proposed scope for the acceptance candidate |
|---|---|---|---|---|
| Harmonic minor | M03 scale form; M04 chord qualities | `scale.py` template `harmonic_minor`; `guided.chord_choices(group="harmonic_minor")` | `CLAIM-067` (locked), `CLAIM-072`; `CLAIM-016` not used | Scale and triad palette: candidate for scope after review. Seventh-chord palette: only with the label "chords of the harmonic-minor collection" (F-B8-03). |
| Secondary diminished chords | M05 tonicization | `guided.chord_choices(group="secondary_diminished")` | `CLAIM-068` (locked), `CLAIM-071` | Exploratory, hidden until F-B8-02 is decided. No typed relation in `advanced_harmony.py`. |
| Neapolitan | M05 chromatic predominant | `guided.chord_choices(group="neapolitan")`; `resolve_roman_degree("bII6")` | `CLAIM-069` (locked), `CLAIM-073` | Candidate for scope in its classical reading once wording shows the target as one option (F-B8-04). |
| Extended dominant chains | M05 secondary function, sequence | `advanced_harmony.build_secondary_dominants`; recursive numerals in `resolve_roman_degree` | `CLAIM-070`, `CLAIM-074` | Direct secondary dominants are already in the plan's acceptance flow; they need F-B8-01 decided first. Chains: not in scope; the domain has no chain relation (F-B8-05). |
| Chord-scale relationship | M03 scales; M05 context | `harmony.chord_scale_fit` | `CLAIM-075`; `CLAIM-016`, `CLAIM-017` not used | Membership display only ("inside / outside this scale"), no scale recommendation (F-B8-06). Altered dominant stays blocked by ADR-016 and `CLAIM-017`. |

## Findings for the music reviewer

Each finding compares current domain output with the cited sources. None is a
confirmed defect: the music reviewer decides, and only then a GitHub issue
with label `defect` is opened.

| ID | Observation (current output) | Source position | Question for the reviewer | Candidates |
|---|---|---|---|---|
| F-B8-01 | `build_secondary_dominants` returns `V7/vii` in major (C: `F#7 -> Bm7b5`) and `V7/ii` in minor (A: `F#7 -> Bm7b5`). The Guided group `secondary_dominants` uses the same projection. | Hutchinson §17.2, OMT2 Tonicization and Mount §27.5 agree that diminished triads are not tonicized in the tonal framework (`CLAIM-070`). | Remove diminished targets, or keep them under a separately reviewed jazz reading? | SDOM-01, SDOM-02 |
| F-B8-02 | The secondary-diminished palette uses only fully diminished chords and, in minor, includes `vii°/III` (`Bdim -> C`, `Bdim7 -> Cmaj7`). | Hutchinson §18.2: major targets traditionally take half-diminished, fully diminished also possible; `vii°/III` in minor is not used because it equals `ii°`; the seventh-chord form named is `viiø7/III` (`CLAIM-071`). | Drop `vii°/III` in minor? Offer `viiø7` for major targets or document the narrower scope? | SD-01, SD-02 |
| F-B8-03 | The harmonic-minor seventh palette stacks only the harmonic-minor collection: `Am(maj7)`, `Cmaj7#5`. | OMT2 Seventh Chords lists minor-key sevenths as `i7`, `IIImaj7`, `V7`, `vii°7`; Hutchinson §31.10.1 maps `mΔ7` to melodic minor and `Δ7(#5)` to Lydian augmented (`CLAIM-072`). | Is a scale-derived palette acceptable with an explicit label, and which wording? | HM-02, CS-03 |
| F-B8-04 | The Neapolitan palette always shows one target, the dominant (`Bb/D -> E`, `Db/F -> G`). | OMT2 bII6: `bII6–V` and `bII6–vii°7/V–V`, often with a cadential 6/4; also used in major (`CLAIM-073`). Hutchinson §20.1 (`CLAIM-069`, locked) supports the classical label and function. | Keep the single target with "one option" wording, or show no target? How to phrase the major-key case with lowered 6? | N6-01, N6-02, CS-04 |
| F-B8-05 | The resolver builds chains from explicit numerals (`V7/V/V/V … Imaj7` gives `E7 A7 D7 G7 Cmaj7`). No chain relation or chain recommendation exists. | Hutchinson §31.8.2 gives exactly `E7–A7–D7–G7` as `V7/vi–V7/ii–V7/V–V7`; OMT2 Chromatic Sequences treats chains as sequences with elided resolutions and tenuous Roman labels (`CLAIM-074`). | Confirm that chains stay out of the candidate scope and that the reading is sequence-level. | CHAIN-01, CHAIN-02 |
| F-B8-06 | `chord_scale_fit` reports membership only; `G7` fits C major and C harmonic minor, `Am(maj7)` fits harmonic and melodic minor, the Neapolitan root is outside both minor forms. | Hutchinson §31.10 and OMT2 Chord-Scale Theory: a chord can map to several scales, key context decides, and the method has stated limits (`CLAIM-075`). | Confirm membership-only wording; no recommended scale in the candidate. | CS-01 to CS-04 |

Side note for the maintainers, not a music finding: with default arguments,
`resolve_roman_degree("V7/vi", "C", True)` returns `Eb7` and
`resolve_roman_degree("V7/iii", "C", True)` returns `Bb7`, so in a minor key
the applied target is read on the natural-minor degree regardless of numeral
case. Whether that is the intended reading under the default
`minor_accidentals="major_reference"` was not verified here. The candidates
use only major-key numerals for chains.

## Sources

All sources were opened on 2026-12-05 and are recorded as links only. No
prose, figures, or audio are copied. Locators name sections, not page numbers,
because these are online editions.

| ID | Source | Locators used | Rights note |
|---|---|---|---|
| `SRC-0052` | Robert Hutchinson, *Music Theory for the 21st-Century Classroom* (2017), official online edition, source commit `6c761d3d…` | §§3.1, 7.3, 17.2, 17.3, 18.2, 20.1–20.2, 31.8.2, 31.10–31.10.1 | GFDL 1.2 or later; rights audit `FIND-002` |
| `SRC-0053` | Lavengood and Peterson, "Tonicization", *Open Music Theory*, Version 2 | Secondary leading-tone chords; Tonicizing chords other than V | CC BY-SA 4.0 |
| `SRC-0054` | Hughes, "Chromatic Sequences", *Open Music Theory*, Version 2 | Descending-Fifths Sequence, Example 3 | CC BY-SA 4.0 |
| `SRC-0055` | Jarvis, "Neapolitan Sixth Chords (bII6)", *Open Music Theory*, Version 2 | Key Takeaways; Voice Leading; Associated Progressions; Less Common Uses | CC BY-SA 4.0 |
| `SRC-0056` | Kocur, "Chord-Scale Theory", *Open Music Theory*, Version 2 | Chord-Scales and Major Keys; Applying Chord-Scales; Limitations | CC BY-SA 4.0 |
| `SRC-0057` | Andre Mount, *Fundamentals, Function, and Form*, ch. 27 "Applied Chords" | §§27.3–27.5 | CC BY-NC 4.0; not reusable without separate review |
| `SRC-0058` | Hamm, "Seventh Chords", *Open Music Theory*, Version 2 | Seventh chords in minor keys | CC BY-SA 4.0 |

Printed standard texts (for example Kostka, Payne and Almén, *Tonal Harmony*,
or Aldwell, Schachter and Cadwallader, *Harmony and Voice Leading*) were not
available in this environment. They are not cited, and no page numbers are
given for them. A reviewer can add them with a checked locator.

The previous attempt to open Open Music Theory (E10-F) returned HTTP 403; on
2026-12-05 the pages were reachable and the cited sections were read.

## Claims added

All six claims are `REVIEW_REQUIRED`, with human review `AUSSTEHEND` and
production approval `NONE_FROM_THIS_AUDIT`. They narrow scope; none widens an
existing claim.

| Claim | Domain | Primary source | Scope in one line |
|---|---|---|---|
| `CLAIM-070` | M05 | `SRC-0052` §§17.2–17.3 | Tonal framework: only major and minor triads are tonicized. |
| `CLAIM-071` | M05 | `SRC-0052` §18.2 | Applied leading-tone seventh quality by target; `vii°/III` versus `ii°` in minor. |
| `CLAIM-072` | M04 | `SRC-0058` | Common-practice minor-key sevenths mix scale forms; pure harmonic-minor stacking differs. |
| `CLAIM-073` | M05 | `SRC-0055` | Neapolitan progressions `bII6–V`, `bII6–vii°7/V–V`, cadential 6/4, use in major. |
| `CLAIM-074` | M05 | `SRC-0052` §31.8.2 | `III–VI–II–V` as a dominant-seventh chain; sequence-level reading. |
| `CLAIM-075` | M03 | `SRC-0052` §31.10 | Chord-scale mapping is non-unique and context-dependent. |

## Review gates and checklist

Music-domain acceptance, learning-content approval, translation review,
product/owner review, and accessibility review are separate gates. No AI
source reading or passing test closes any of them.

- [ ] Independent music-theory reviewer named (currently unassigned).
- [ ] Each claim checked against the cited section, including scope and boundary.
- [ ] F-B8-01 to F-B8-06 decided; a `defect` issue opened for each confirmed finding.
- [ ] Every candidate's `theory_expectation` confirmed or corrected, with `INT` and `DE` spelling.
- [ ] Owner decides per area whether it enters the #151 acceptance scope.
- [ ] Wording for any visible text drafted in `en` and `de` and reviewed separately.
- [ ] Only after these steps: promote reviewed candidates into the Golden Master through `scripts/build_unified_golden_cases.py`.

Related: OA-0037 (knowledge review), #150, #151, [E10-F](E10-F_DARK_HARMONY_COVERAGE_AND_SOURCE_REVIEW.md),
[E10-C/D](E10-C_DARK_HARMONY_AND_RELATIONSHIP_REVIEW.md).
