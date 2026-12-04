# E10-F Dark Harmony Golden-Case Candidates

**State:** Proposed for independent human music review; not canonical,
executable, or approved for publication.

These source-bound candidates preserve the current domain output separately
from its musical interpretation. Do not add them to
`golden_reference_cases.json` or its test mirror until an independent reviewer
approves the musical identity, notation, context, and expected result.

## Candidate E10F-HM-01: A harmonic minor

**Source scope:** Robert Hutchinson, *Music Theory for the 21st-Century
Classroom*, §3.1 and §7.3; see source record `SRC-0052`.

| Representation | Notes |
|---|---|
| `INT` | A, B, C, D, E, F, G# |
| `DE` | A, H, C, D, E, F, Gis |

The existing scale model derives these triad qualities by degree:

| Degree | `INT` chord | `DE` chord |
|---:|---|---|
| 1 | Am | Am |
| 2 | Bdim | Hdim |
| 3 | Caug | Caug |
| 4 | Dm | Dm |
| 5 | E | E |
| 6 | F | F |
| 7 | G#dim | Gisdim |

The existing seventh-chord palette returns:

| Degree | `INT` chord | `DE` chord |
|---:|---|---|
| 1 | Am(maj7) | Am(maj7) |
| 2 | Bm7b5 | Hm7b5 |
| 3 | Cmaj7#5 | Cmaj7#5 |
| 4 | Dm7 | Dm7 |
| 5 | E7 | E7 |
| 6 | Fmaj7 | Fmaj7 |
| 7 | G#dim7 | Gisdim7 |

The triad inventory is consistent with the source's discussion and figure for
A harmonic minor. The seventh-chord list is verified as current domain output
only; §7.3 does not independently validate it. A reviewer should check chord
qualities and spelling before any executable case is added. Neither table
represents a concrete voicing, octave, or MIDI-note event.

## Candidate E10F-SD-01: secondary diminished palette

**Context:** C major, seventh-chord Guided palette.

| Current candidate | Current target | Review boundary |
|---|---|---|
| F#dim7 | G7 | The code proposes the relation; it does not analyze a complete progression or prove that this is the only interpretation. |

The theoretical source locator is Hutchinson §§18.1–18.2. The case is
computational evidence, not an endorsement of STEPS' exact target-selection
algorithm. Review the spelling, target conditions, and competing diatonic
interpretations before promoting it.

## Candidate E10F-N6-01: Neapolitan palette

**Context:** A minor, triad Guided palette.

| Convention | Current candidate | Current target |
|---|---|---|
| `INT` | Bb/D | E |
| `DE` | B/D | E |

The candidate is a `bII` first-inversion pitch collection. The German `B`
spells international `Bb`; German `H` spells international `B`. Hutchinson
§20.1 supports the classical `bII`/`N6`/predominant scope, while the exact
target shown here is current STEPS behavior and still requires independent
review. Do not present it as a universal Pop/Jazz analysis.

## Negative and boundary cases

- A chord-tone/scale-tone match alone must not be used to select a scale or
  infer harmonic function.
- A slash-bass candidate is not a complete voicing; no octave or actual MIDI
  note length is encoded in these candidate records.
- `V7alt` has no candidate here: ADR-016 keeps its parser/voicing implementation
  open, and `CLAIM-017` is still `REVIEW_REQUIRED`.
- Major and minor spellings must remain explicit; do not collapse `B` and
  `Bb` or `H` and `B` across `INT`/`DE`.

## Review checklist

- [ ] Independent music-theory reviewer assigned.
- [ ] Each claim verified against the cited source edition and exact locator.
- [ ] Context, competing analysis, and style limitations recorded.
- [ ] `INT`/`DE` spelling independently checked.
- [ ] Actual voicing/MIDI cases added only where the domain supplies exact notes.
- [ ] Publication, translation, product, and accessibility reviews tracked
      separately.
