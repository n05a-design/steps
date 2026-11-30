# STEPS advanced music development, 30 November 2026

Local branch: **codex/steps-advanced-music-development**. Base: **5e811f8fbb33a5c82af2c7eb8f223e0cc0348918**. Local main: **8338ebc089b1a96a234b8dd7b26a218bb861943a**. The previous seven readiness commits are ancestors on their own retained branch. The historical benchmark reference remains **7972f1357f63bda05cd91f8aa8eaa8f2171e37e8**. Run historical evaluation at its own checkout with the fingerprints and evidence described in the [earlier runbook](../2026-11-29/LOCAL_AI_EVALUATION_GUIDE.md). The advanced API belongs to the next development generation.

## Function catalog

| Phase | Runnable API and evidence | Boundary |
| --- | --- | --- |
| 03 Theory | inspect_chord distinguishes chords from MIDI realizations. compare_chords and chord_scale_fit expose audible, written and scale differences. rank_scale_fits and scale_steps compare registered scales. Cmaj7/E identifies B as major seventh and E as actual bass. C6 and Am7/C can share material while keeping distinct roots and roles. | Recognized symbol grammar remains the canonical grammar. An unrepresented alteration or interval spelling can still be rejected by the core. |
| 04 Tonal context | analyze_tonal_context returns ranked candidates with tonic positions, written degrees, context-dependent functions, out-of-scale and tendency tones. analyze_in_context flags ii–V–I, dominant–tonic, plagal, half-close, deceptive and subtonic patterns with structural evidence. C–G–Am–F in loop mode remains ambiguous. | Scores are ordinal heuristics. Candidate roots come from observed chord roots. A full stylistic cadence or key-center perception still requires phrase, bass and voice evidence. |
| 05 Composition | extend_progression explores existing Next Chord Explorer rules in a bounded 1–4-step beam. Each edge reports the original reason, shared pitch classes, bass interval and key fit. apply_continuation and apply_variation validate the source and use one undoable session edit. propose_variation supports replacement, transposition and exact retiming. | Search explores the current rules; a feasible path outside the beam may be absent. Application is explicit. Technique, genre authenticity and recommendations require human review. |
| 06 Piano | piano_layouts filters canonical layouts against per-hand width, reachable bands and outer voice targets. optimize_piano_path minimizes total paired MIDI movement then peak leap over at most 32 chords. Dm7–G7–Cmaj7 works under the default profile. | Contiguous hands, supported canonical profiles, ordered register voices and equal voice counts on paired transitions. Span and key count are heuristics; no fingering or ergonomic claim. |
| 07 Keyboard | KeyboardWorkbench.inspect_input retains original recognition, adds written interval alternatives, overlay gaps and separate exact-with-extra-tone interpretations. Existing latch, temporary key and sustain paths remain the input sources. | Extra-tone readings remove at most one non-bass pitch class. Raw MIDI cannot decide a unique written interval. Native input and audio remain subject to ADR-019 and ADR-007. |
| 08 Learning | generate_exercise, assess_task and PracticeProgress support ten objectives, reproducible tasks, MIDI or applicable written answers, bass/inversion, ordered scales, and rhythm in absolute ticks. Workbench consumes eligible generated pitch tasks through existing practice evaluation. | Examples are unreviewed. Timed/ordered tasks use the headless answer route. Progress is in memory and describes recent attempts, without a competence measurement. |
| 09 Melody | analyze_melody reads monophonic NOTE and harmonic CHORD events and measures exact overlap, rests, contour, signed/written intervals and possible non-chord roles. melodic_targets derives nearby chord tones at a tick. transpose_melody and compare_motifs preserve timeline and compare intervals and rhythm. | Multiple harmonic layers remain visible. Passing, neighbor, anticipation and suspension are candidates. No general automatic style or composition system. |
| 10 Rhythm | analyze_rhythm measures onsets, exact PPQ meter positions, grouping, gaps, repetition and observed subdivision ratios. retime_events and repeat_events support explicit rational scaling, shifts, grid quantization and bounded repeats. analyze_drum_pattern reads the existing drum rendering and relates velocity, grid offset and chord changes. | Ratios identify measured onsets rather than style. Drum work is headless under ADR-013. No inferred accent or pickup intent. |
| 11 Knowledge | Existing KnowledgeAdapter powers curated lookup. The [existing glossary](../../../knowledge/glossary/README.md) connects code-backed definitions, exercises and distinct attribution. | No new historical definition, original-source claim or draft-rights authorization. |
| 12 Assistant | assist accepts typed theory, keyboard, progression, voicing, practice, timeline and knowledge requests. Existing CLI supports a UTF-8 JSON request or short EN/DE grammar. Malformed supported requests report INVALID_INPUT. Unsupported language requests abstain. | No general natural language understanding. Curated source results remain bound to the existing adapter and review status. |
| 13 Performance | The piano DP caches only per-run numeric edge costs. Rich comparison objects are produced for the winning path. Scale registry is compiled and cached once from immutable data. Continuation parses and rule expansions are cached per request. | Measurements below are local synthetic timings. No global mutable project-state or knowledge cache was added. |
| 14 Integration | Project, MIDI, melody, rhythm, keyboard, practice and assistant are exercised together by synthetic workflows. The tests verify applying, undoing, redoing, saving, loading and parsing the existing MIDI export. | Desktop interfaces retain their existing phase gates. New advanced views and device-level acceptance are separate from tested headless paths. |

## Run it

~~~powershell
python -B -m app.main --language de --music-notation DE --music-query 'Welche Töne hat Hmaj7?'
python -B -m app.main --music-query 'interval between C4 and Gb4'
python -B -m app.main --music-query 'recognize midi 48 52 55 57'
$req = Join-Path ([IO.Path]::GetTempPath()) ('steps-music-' + [guid]::NewGuid() + '.json')
@{ kind = 'progression'; action = 'continue'; symbols = @('Dm7'); goal = 'authentic' } |
    ConvertTo-Json | Set-Content -LiteralPath $req -Encoding UTF8
python -B -m app.main --music-request $req
python -B -m unittest discover -s tests -p 'test_advanced*.py'
~~~

The integration suite executes the ordinary CLI with ten synthetic requests and checks outcomes. The project test applies Dm7–G7–Cmaj7, undoes and redoes it, loads the result from a temporary project, and parses MIDI event starts at 240, 1200 and 3120 ticks. It also exercises a note partly overlapping the first chord, a rational timing variation and piano optimization. Native Windows PowerShell testing covers the separate [ACL inspect/apply/rollback handoff](PRIVATE_PILOT_ACL.md) on synthetic files. No live model is needed.

## Controlled performance measurements

Single Windows process, Python stdlib timeit, milliseconds per call, small repeat counts, no concurrent test workers. Recognition of four notes averaged 0.382 ms over 100 calls. Scale fit on seven pitch classes averaged 1.187 ms over 50 calls including the first catalog construction. Tonal context on 64 chords averaged 27.892 ms over five calls. For the repeated 16-chord Dm7–G7–Cmaj7–Am7 case, four calls averaged 70.478 ms before optimization and 2.993 ms afterward. The small exhaustive oracle continues to verify the minimum total movement and peak leap. The practice-policy integration initially interrupted two frozen MVVE source witnesses. The policy dispatch was moved to the boundary, and all 56 frozen locations resolve again without editing the cohort or relocation contract. The measurement does not establish full application or platform latency.

~~~python
from timeit import timeit
from src.steps.keyboard.piano_voicing import optimize_piano_path
from src.steps.theory.chord import parse_chord

chords = tuple(map(parse_chord, ("Dm7", "G7", "Cmaj7", "Am7"))) * 4
print(timeit(lambda: optimize_piano_path(chords), number=4) * 1000 / 4)
~~~

## Verification after the practice integration correction

Windows CPython 3.15.1 ran the complete unittest suite at code revision 7145cc9af275b1397348ce6d31ed103212d0ad30. It reported **1,113 passed, 2 skipped, 0 failed** out of 1,115 in 108.909 seconds. The skipped areas were the POSIX permission/symlink test and the property-test group behind the optional Hypothesis dependency. The frozen witness test passed. The documentation checker resolved the component and CLI references. The link checker passed on 429 tracked Markdown files. Native devices, macOS/Linux operation, model inference, musical approval and rights acceptance remain outside this Windows run.

## Review, release and handoff

The current application/version axes remain those of the existing development project. Interface localization uses the existing EN/DE dictionaries. Domain logic, the existing project storage schema and MIDI file export remain under their existing contracts. Alternative approaches rejected were independent chord/scale engines, an unbounded composition search, new product storage for practice history, and a second CLI parser or provider. This work uses bounded read models and reversible session edits. Keep human review open for stylistic conclusions, exercises, physical playability and product gates. ADR-019 live audio/MIDI and ADR-013 drum-editor activation remain blocked. No private pilot evaluation belongs to this branch.

The privacy state is BLOCKED_PRIVACY until the owner authorizes effective ACL changes and current model/runtime logging is tested using public data. This work used only synthetic ACL targets. A metadata-only check found the replacement Q4_K_M GGUF and BF16 projector under their final filenames on F:. Storage integrity, exact weight identity and current calibration remain unverified. See the [status matrix](ADVANCED_MUSIC_STATUS.json) for package status, commit IDs, files, tests and residual limitations. Conditional expansions exercised where they fit the main development include shared tonal material, bass/soprano constraints, pitch and pattern comparisons, synthetic project scenarios and headless commands. The remaining expansions are listed as follow-up scope rather than implied complete.
