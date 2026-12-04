# E10-F: Dark Harmony Coverage and Source Review

**Status:** Research preparation only. New claims remain `REVIEW_REQUIRED`;
no new teaching content or musical function is approved for production.
**Repository baseline:** `36c1eda38f8c4b7684371e080ed21e631337197c`
(`origin/main`, checked 2026-12-04).

## Scope and evidence boundary

This report audits the existing STEPS domain, tests, and Guided Composition
surface. It does not add a second harmony engine, alter an ADR, modify the
canonical Golden Master, or change any claim's review status. Existing palette
outputs are implementation evidence, not independent music-theory acceptance.
The source-bound case proposals remain outside the executable Golden Master
until human review.

## Coverage inventory

| Area | Observed capability | Status | Boundary |
|---|---|---|---|
| Harmonic-minor scale | `scale.py` constructs a spelled harmonic-minor collection; `guided.py` exposes a harmonic-minor palette. | `IMPLEMENTED` | This is a scale/palette computation, not a universal account of minor-key practice or harmonic function. |
| Harmonic-minor chords | The scale model derives triad and seventh-chord qualities; the Guided palette returns seven seventh-chord candidates. | `PARTIAL` | The current tests check selected outputs. The seventh-chord inventory has no independently reviewed Golden Case or production-approved teaching claim. |
| Secondary diminished chords | `guided.py` returns diminished-chord candidates with target symbols. | `PARTIAL` | These are palette heuristics, not typed relations in `advanced_harmony.py`; the target and interpretation are not analyzed from a complete passage. |
| Neapolitan harmony | The Guided palette returns a first-inversion `bII` candidate and a target symbol. | `PARTIAL` | It does not model a context-specific `N6` interpretation or establish one resolution for all styles. |
| Extended dominant relations | `advanced_harmony.py` models direct secondary dominants; the progression recommender supplies bounded candidates. | `PARTIAL` | No closed model of extended dominant chains, competing functions, or target inference exists. |
| Chord/scale relationships | `chord_scale_fit` classifies chord tones against one supplied scale. | `PARTIAL` | It neither selects a scale nor establishes function, stylistic fit, or a performed voicing. |
| Altered dominants / `V7alt` | ADR-016 specifies a scale-chord concept and explicitly leaves implementation open; parser rejection of `7(alt)` is intentional. | `BLOCKED` | `CLAIM-017` remains `REVIEW_REQUIRED`; no new source review or parser/voicing contract is authorized here. |
| Enharmonic spelling | `NoteSpelling` and scale/chord rendering support explicit `INT` and `DE` conventions. | `PARTIAL` | The underlying notation model exists; end-to-end relation labels and context-specific enharmonic analysis are not complete. |
| Tonic and musical context | Palette generation accepts a key/mode; some recommender rules depend on chord sequence. | `PARTIAL` | There is no comprehensive passage-level or style-context interpretation engine. ADR-014 requires parallel, sourced interpretations rather than a universal label. |
| Dark Harmony product surface | Existing Guided Composition groups expose harmonic-minor, secondary-diminished, and Neapolitan candidates with chord previews. | `PARTIAL` | No separate Dark Harmony workspace is needed. The existing surface does not yet explain the confidence, scope, or review state of each candidate. |
| Typed secondary-diminished relation | The domain returns palette candidates, but `advanced_harmony.py` has no corresponding relation type. | `MISSING` | Requires a reviewed, source-bound relation contract before implementation. |
| Typed Neapolitan relation | The domain returns a chord and target candidate, but no relation type or context-specific analysis is registered. | `MISSING` | Requires a reviewed scope that distinguishes classical N6 from other uses. |
| Extended dominant chains | Direct secondary-dominant candidates exist; no chain-level relation model is present. | `MISSING` | Do not infer a chain from independent direct candidates. |

`IMPLEMENTED` describes only the scoped computation in that row. It does not
mean that the output is a reviewed musical fact or approved learning content.
The `MISSING` rows identify relation types that do not exist; they are not
claims that no related candidate calculation is present.

## Facts, interpretations, heuristics, and release state

- **Implemented computation:** scale construction, spelled chord-quality
  derivation, direct secondary-dominant candidates, and chord-tone membership
  against a supplied scale.
- **Context-dependent interpretation:** tonicization, secondary diminished
  function, Neapolitan function, and altered-dominant reading. These cannot be
  inferred universally from pitch-class membership.
- **Heuristic recommendation:** Guided palette targets and the next-chord
  recommender. A candidate is not a prediction or a guaranteed resolution.
- **Experimental surface:** secondary-diminished and Neapolitan candidates are
  exploratory palette outputs, not registered relation types.
- **Approved new teaching content:** none.
- **Unreviewed source-backed proposals:** `CLAIM-067` through `CLAIM-069`;
  each remains `REVIEW_REQUIRED` with human review outstanding.
- **Existing claim:** `CLAIM-016` remains `REVIEW_REQUIRED`. This work does not
  use it as approval for the 28-mode taxonomy. `CLAIM-017` and `CLAIM-018`
  likewise remain unapproved.

## Source record and permitted use

`SRC-0052` records Robert Hutchinson, *Music Theory for the 21st-Century
Classroom*, University of Puget Sound, 2017, official online edition. The site
identifies the stable source commit `6c761d3dba23af92cba35001c852aac04ae99a5f`
and reports a generated page date of 2026-03-30. Pages directly inspected on
2026-12-04:

| Locator | Verified scope | Limitation |
|---|---|---|
| §3.1, [Minor Scales](https://musictheory.pugetsound.edu/mt21c/MinorScales.html) | Distinguishes natural, harmonic, and melodic minor; the figure identifies the different lowered scale degrees. | Does not establish which minor form applies to every passage. |
| §7.3, [Diatonic Chords in Minor](https://musictheory.pugetsound.edu/mt21c/DiatonicChordsInMinor.html) | States that three minor-scale forms yield more than seven possible diatonic triads; its figure includes A harmonic minor and its common-triad figure names the A-minor collection. | The text and figure reviewed here support triads, not the complete seventh-chord inventory proposed below. |
| §17.3, [Secondary Dominants in Major and Minor](https://musictheory.pugetsound.edu/mt21c/SecondaryDominantsInMajorAndMinor.html) | Provides tonal major/minor secondary-dominant examples and notes that the same chord can have different labels according to progression. | Classical/tonal teaching context; not a universal classifier. |
| §§18.1–18.2, [Secondary Diminished Chords](https://musictheory.pugetsound.edu/mt21c/SecondaryDiminishedChordSection.html) and [major/minor examples](https://musictheory.pugetsound.edu/mt21c/SecondaryDiminishedChordsInMajorAndMinor.html) | Describes secondary diminished chords in dominant-function/target contexts and distinguishes a secondary leading-tone reading from a diatonic chord with the same pitch content. | Does not validate STEPS' complete candidate-generation rule or a style-independent resolution. |
| §§20.1–20.2, [The Neapolitan Chord](https://musictheory.pugetsound.edu/mt21c/NeapolitanIntroduction.html) and [examples](https://musictheory.pugetsound.edu/mt21c/ExamplesOfTheNeapolitanChord.html) | Defines the classical Neapolitan as `bII`, notes first inversion as the most common (`N6`), and describes predominant function. | Does not establish a universal label or target outside the stated tonal context. |

The official source identifies the book as © 2017 Robert Hutchinson and states
GNU Free Documentation License 1.2 or later. The repository's existing rights
audit (`docs/audit/rights_audit/license_findings.csv`, `FIND-002`) records the
license review. This E10-F record is for attribution and bibliographic links
only; no prose, figure, or other media is copied. The separate local PDF
inventory record `F01050` remains `RESTRICTED_LOCAL` / `PARTIAL`; it is not
silently reclassified by this online-source check.

The `SRC-0003` Prehn chart is not used to substantiate the claims below:
distribution rights remain unassessed in its locator, and `CLAIM-016` stays
open. Open Music Theory pages attempted earlier returned HTTP 403 and are not
treated as inspected evidence here.

## Proposed claims and human review

The following claim records are registered as pending, not approved. Their
scope is deliberately narrower than any product-wide functional explanation.

| Claim | Exact source locator | Proposed scope | Boundary / required review |
|---|---|---|---|
| `CLAIM-067` | Hutchinson, §§3.1 and 7.3 | Harmonic minor is a distinct minor-scale form; relative to natural minor its seventh degree is raised while the third and sixth remain lowered relative to the parallel major. | Human reviewer must verify the notation, context, and teaching scope. Do not imply that one scale form governs every minor passage. |
| `CLAIM-068` | Hutchinson, §§18.1–18.2 | In the book's tonal major/minor framework, secondary diminished chords are presented in relation to dominant function and target chords; a pitch-identical chord can have a different role under another analysis. | Human reviewer must check the framework and target examples. Do not generalize to every style or equate STEPS' heuristic target with proven function. |
| `CLAIM-069` | Hutchinson, §20.1; examples in §20.2 | In the stated classical context, Neapolitan names a `bII` chord; first inversion is common and labeled `N6`; the chord has predominant function. | Human reviewer must assess context and German/International spellings. Do not turn this into a universal Pop/Jazz interpretation. |

Required human reviewers are **unassigned**. Musical domain acceptance,
learning-content approval, translation review, product/owner review, and
accessibility review are distinct gates. No AI-only source reading closes any
of them.

## Product scope and next safe work

Keep the existing Guided Composition palette as the entry point; do not create
an empty Dark Harmony workspace. Current `INT`/`DE` preview behavior is
observable in the domain, but no new interface or user-facing claim is added
by this research PR. The next safe product step is to present these groups as
exploratory choices with a short, context-aware explanation only after the
claims, candidate cases, and wording receive human review.

### Ready for human review

- A harmonic-minor scale and triad proposal, with the current domain's
  seventh-chord output marked explicitly as a derived, not source-validated,
  candidate.
- A `C`-major secondary-diminished candidate and an `A`-minor Neapolitan
  candidate, each retaining the current implementation output separately from
  the theory interpretation.
- An `INT`/`DE` notation check, including `B`/`Bb` versus `H`/`B`.

### Not ready for publication or implementation expansion

- A universal secondary-diminished relation taxonomy or next-chord rule.
- Neapolitan labeling across Pop/Jazz contexts.
- Extended dominant chains or altered-dominant scale selection.
- `V7alt` parser, voicing, or export behavior beyond ADR-016's open
  implementation specification.
- Any change to `CLAIM-016`, `CLAIM-017`, or `CLAIM-018` status.

OA-0037 remains `OPEN`. The candidate cases are in
[`E10-F_DARK_HARMONY_CANDIDATES.md`](../../knowledge/research/golden_cases/E10-F_DARK_HARMONY_CANDIDATES.md);
they are not in the canonical Golden Master or its test mirror.
