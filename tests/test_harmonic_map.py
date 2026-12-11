"""Regression coverage for the UI-independent Harmonic Map domain and controller."""

from __future__ import annotations

import unittest

from app.ui.session_controller import ProgressionSessionController
from src.steps.progression.harmonic_map import (
    HARMONIC_MAP_MODES,
    build_harmonic_map,
)
from src.steps.progression.session import ProgressionSession
from src.steps.theory.chord import parse_chord
from src.steps.theory.pitch import parse_spelling
from src.steps.theory.scale import SCALE_TEMPLATES, construct_scale


class HarmonicMapDomainTests(unittest.TestCase):
    TONICS = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")

    def test_c_major_diatonic_triad_and_seventh_symbols(self):
        harmonic_map = build_harmonic_map("C", "ionian", "INT")
        self.assertEqual(
            tuple(node.symbol for node in harmonic_map.nodes),
            ("C", "Dm", "Em", "F", "G", "Am", "Bdim"),
        )
        self.assertEqual(
            tuple(node.seventh_symbol for node in harmonic_map.nodes),
            ("Cmaj7", "Dm7", "Em7", "Fmaj7", "G7", "Am7", "Bm7b5"),
        )
        self.assertEqual(
            tuple(node.roman_triad for node in harmonic_map.nodes),
            ("I", "ii", "iii", "IV", "V", "vi", "vii°"),
        )
        self.assertEqual(
            tuple(node.roman_seventh for node in harmonic_map.nodes),
            ("Imaj7", "ii7", "iii7", "IVmaj7", "V7", "vi7", "viiø7"),
        )

    def test_supported_modes_are_explicit_and_deterministic(self):
        first = build_harmonic_map("D", "dorian", "INT")
        second = build_harmonic_map("D", "dorian", "INT")
        self.assertEqual(first, second)
        self.assertIn("dorian", HARMONIC_MAP_MODES)
        self.assertEqual(tuple(node.degree for node in first.nodes), (1, 2, 3, 4, 5, 6, 7))

    def test_unsupported_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            build_harmonic_map("C", "artificial_mode", "INT")

    def test_all_84_tonic_mode_combinations_are_complete_and_diatonic(self):
        for tonic in self.TONICS:
            for mode in HARMONIC_MAP_MODES:
                with self.subTest(tonic=tonic, mode=mode):
                    result = build_harmonic_map(tonic, mode, "INT")
                    template = SCALE_TEMPLATES[mode]
                    scale = construct_scale(parse_spelling(tonic, convention="INT"), template)
                    self.assertEqual(len(result.nodes), 7)
                    self.assertEqual(len(result.scale_notes), 7)
                    scale_pcs = {int(pc) for pc in scale.pitch_classes}
                    for degree, node in enumerate(result.nodes, start=1):
                        chord = parse_chord(node.symbol, convention="INT")
                        seventh = parse_chord(node.seventh_symbol, convention="INT")
                        self.assertLessEqual(chord.pitch_class_set, scale_pcs)
                        self.assertLessEqual(seventh.pitch_class_set, scale_pcs)
                        self.assertEqual(node.degree, degree)
                        self.assertEqual(
                            tuple(sorted(node.pitch_classes)),
                            tuple(sorted(seventh.pitch_class_set)),
                        )

    def test_requested_musical_golden_cases(self):
        cases = (
            ("C", "ionian", ("C", "Dm", "Em", "F", "G", "Am", "Bdim")),
            ("A", "aeolian", ("Am", "Bdim", "C", "Dm", "Em", "F", "G")),
            ("D", "dorian", ("Dm", "Em", "F", "G", "Am", "Bdim", "C")),
            ("E", "phrygian", ("Em", "F", "G", "Am", "Bdim", "C", "Dm")),
            ("F", "lydian", ("F", "G", "Am", "Bdim", "C", "Dm", "Em")),
            ("G", "mixolydian", ("G", "Am", "Bdim", "C", "Dm", "Em", "F")),
            ("B", "locrian", ("Bdim", "C", "Dm", "Em", "F", "G", "Am")),
        )
        for tonic, mode, expected in cases:
            with self.subTest(tonic=tonic, mode=mode):
                result = build_harmonic_map(tonic, mode, "INT")
                self.assertEqual(tuple(node.symbol for node in result.nodes), expected)

    def test_all_seven_modes_have_independent_golden_quality_and_degree_expectations(self):
        golden = {
            "ionian": ("I", "ii", "iii", "IV", "V", "vi", "vii°"),
            "dorian": ("i", "ii", "III", "IV", "v", "vi°", "VII"),
            "phrygian": ("i", "II", "III", "iv", "v°", "VI", "vii"),
            "lydian": ("I", "II", "iii", "iv°", "V", "vi", "vii"),
            "mixolydian": ("I", "ii", "iii°", "IV", "v", "vi", "VII"),
            "aeolian": ("i", "ii°", "III", "iv", "v", "VI", "VII"),
            "locrian": ("i°", "II", "iii", "iv", "V", "VI", "vii"),
        }
        for mode, expected in golden.items():
            with self.subTest(mode=mode):
                result = build_harmonic_map("C", mode, "INT")
                self.assertEqual(tuple(node.roman_triad for node in result.nodes), expected)

    def test_all_seven_modes_have_independent_golden_seventh_expectations(self):
        golden = {
            "ionian": ("Cmaj7", "Dm7", "Em7", "Fmaj7", "G7", "Am7", "Bm7b5"),
            "dorian": ("Cm7", "Dm7", "Ebmaj7", "F7", "Gm7", "Am7b5", "Bbmaj7"),
            "phrygian": ("Cm7", "Dbmaj7", "Eb7", "Fm7", "Gm7b5", "Abmaj7", "Bbm7"),
            "lydian": ("Cmaj7", "D7", "Em7", "F#m7b5", "Gmaj7", "Am7", "Bm7"),
            "mixolydian": ("C7", "Dm7", "Em7b5", "Fmaj7", "Gm7", "Am7", "Bbmaj7"),
            "aeolian": ("Cm7", "Dm7b5", "Ebmaj7", "Fm7", "Gm7", "Abmaj7", "Bb7"),
            "locrian": ("Cm7b5", "Dbmaj7", "Ebm7", "Fm7", "Gbmaj7", "Ab7", "Bbm7"),
        }
        for mode, expected in golden.items():
            with self.subTest(mode=mode):
                result = build_harmonic_map("C", mode, "INT")
                self.assertEqual(tuple(node.seventh_symbol for node in result.nodes), expected)

    def test_common_tone_relationships_are_deterministic_and_context_free(self):
        from src.steps.progression.harmonic_map import harmonic_relationships

        harmonic_map = build_harmonic_map("C", "ionian", "INT")
        for chord_type in ("triad", "seventh"):
            for degree in range(1, 8):
                first = harmonic_relationships(harmonic_map, degree, chord_type=chord_type)
                second = harmonic_relationships(harmonic_map, degree, chord_type=chord_type)
                self.assertEqual(first, second)
                self.assertEqual(len(first), 6)
                self.assertTrue(all(item.shared_count == len(item.shared_pitch_classes) for item in first))

class AdvancedHarmonyDomainTests(unittest.TestCase):
    def test_c_major_secondary_dominant_golden_cases(self):
        from src.steps.progression.advanced_harmony import build_secondary_dominants

        candidates = build_secondary_dominants("C", "ionian", "INT", chord_type="seventh")
        by_target = {candidate.roman: candidate for candidate in candidates}
        expected = {
            "V7/ii": "A7",
            "V7/iii": "B7",
            "V7/IV": "C7",
            "V7/V": "D7",
            "V7/vi": "E7",
        }
        for roman, symbol in expected.items():
            with self.subTest(roman=roman):
                candidate = by_target[roman]
                self.assertEqual(candidate.symbol, symbol)

    def test_regular_c_major_dominant_is_not_secondary_duplicate(self):
        from src.steps.progression.advanced_harmony import build_secondary_dominants

        symbols = {candidate.symbol for candidate in build_secondary_dominants(
            "C", "ionian", "INT", chord_type="seventh",
        )}
        self.assertNotIn("G7", symbols)

    def test_c_major_aeolian_borrowed_golden_cases(self):
        from src.steps.progression.advanced_harmony import build_modal_interchange

        triads = build_modal_interchange(
            "C", "ionian", "aeolian", "INT", chord_type="triad",
        )
        sevenths = build_modal_interchange(
            "C", "ionian", "aeolian", "INT", chord_type="seventh",
        )
        triad_map = {candidate.roman: candidate.symbol for candidate in triads}
        seventh_map = {candidate.roman: candidate.symbol for candidate in sevenths}
        self.assertEqual(triad_map["bIII"], "Eb")
        self.assertEqual(triad_map["iv"], "Fm")
        self.assertEqual(triad_map["bVI"], "Ab")
        self.assertEqual(triad_map["bVII"], "Bb")
        self.assertEqual(seventh_map["iiø7"], "Dm7b5")

    def test_modal_interchange_preview_data_does_not_mutate_project(self):
        session = ProgressionSession(initial_chords=["C"], key_root="C")
        controller = ProgressionSessionController(session)
        before_state = repr(session.state)
        before_dirty = session.is_dirty
        from src.steps.progression.advanced_harmony import build_modal_interchange
        candidate = build_modal_interchange(
            "C", "ionian", "aeolian", "INT", chord_type="seventh",
        )[0]
        controller.set_preview_chord(candidate.symbol, chord_type="seventh", source="harmonic_map")
        self.assertEqual(repr(session.state), before_state)
        self.assertFalse(session.is_dirty is not before_dirty)

    def test_advanced_harmony_is_transposed_and_notation_safe(self):
        from src.steps.progression.advanced_harmony import (
            build_modal_interchange,
            build_secondary_dominants,
        )

        secondary_int = build_secondary_dominants("D", "ionian", "INT", chord_type="seventh")
        self.assertTrue(all(candidate.symbol for candidate in secondary_int))
        modal_de = build_modal_interchange(
            "C", "ionian", "aeolian", "DE", chord_type="seventh",
        )
        symbols = {candidate.symbol for candidate in modal_de}
        self.assertIn("Esmaj7", symbols)
        self.assertTrue(all("Eb" not in symbol for symbol in symbols))


class HarmonicMapControllerTests(unittest.TestCase):
    def test_variation_preview_is_isolated_and_apply_is_undoable(self):
        session = ProgressionSession(initial_chords=["C", "G7"], key_root="C")
        controller = ProgressionSessionController(session)
        before_state = repr(session.state)
        before_dirty = session.is_dirty
        before_revision = controller.revision
        variation = controller.create_variation(
            semitones=2,
            replacement=(1, "F"),
        )
        self.assertEqual(session.chords, ["C", "G7"])
        self.assertEqual(repr(session.state), before_state)
        self.assertEqual(session.is_dirty, before_dirty)
        self.assertEqual(controller.revision, before_revision)
        comparison = controller.compare_variation()
        self.assertIsNotNone(comparison)
        self.assertIn(1, comparison.different_symbol_positions)
        controller.apply_variation()
        self.assertEqual(session.chords, ["D", "G"])
        self.assertTrue(session.can_undo)
        session.undo()
        self.assertEqual(session.chords, ["C", "G7"])

    def test_variation_is_invalidated_by_project_mutation(self):
        session = ProgressionSession(initial_chords=["C", "G7"], key_root="C")
        controller = ProgressionSessionController(session)
        controller.create_variation(semitones=2)
        self.assertIsNotNone(controller.creative_variation.variation)
        controller.add_chord("Am")
        self.assertIsNone(controller.creative_variation.variation)

    def test_variation_is_invalidated_by_all_project_chord_mutations(self):
        mutations = (
            lambda controller: controller.set_chord(0, "D"),
            lambda controller: controller.remove_chord(0),
            lambda controller: controller.move_chord(0, 1),
            lambda controller: controller.duplicate_chord_event(0),
            lambda controller: controller.split_chord_event(0),
            lambda controller: controller.set_chord_event_timing(0, 0, 480),
            lambda controller: controller.transpose(2),
            lambda controller: controller.set_notation_convention("DE"),
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                session = ProgressionSession(
                    initial_chords=["C", "G7"],
                    key_root="C",
                    convention="INT",
                )
                controller = ProgressionSessionController(session)
                notified = []
                controller.add_preview_listener(lambda: notified.append(True))
                controller.create_variation(semitones=2)
                notified.clear()
                mutation(controller)
                self.assertIsNone(controller.creative_variation.variation)
                self.assertTrue(notified)

    def test_voice_leading_style_change_preserves_valid_variation_preview(self):
        session = ProgressionSession(initial_chords=["C", "G7"], key_root="C")
        controller = ProgressionSessionController(session)
        controller.create_variation(semitones=2)
        controller.set_voice_leading_style("STRICT_CLASSICAL")
        self.assertIsNotNone(controller.creative_variation.variation)

    def test_discard_variation_removes_preview_only(self):
        session = ProgressionSession(initial_chords=["C"], key_root="C")
        controller = ProgressionSessionController(session)
        before_state = repr(session.state)
        controller.create_variation(semitones=-2)
        controller.discard_variation()
        self.assertIsNone(controller.creative_variation.variation)
        self.assertEqual(repr(session.state), before_state)

    def test_harmonic_apply_invalidates_variation_preview(self):
        session = ProgressionSession(initial_chords=["C"], key_root="C")
        controller = ProgressionSessionController(session)
        controller.create_variation(semitones=2)
        harmonic_map = controller.set_harmonic_preview_context("C", "ionian")
        controller.set_preview_chord(harmonic_map.nodes[4].seventh_symbol)
        controller.apply_harmonic_chord()
        self.assertIsNone(controller.creative_variation.variation)

    def test_preview_does_not_mutate_progression_and_apply_is_explicit(self):
        session = ProgressionSession(initial_chords=["C"], key_root="C")
        controller = ProgressionSessionController(session)
        controller.set_harmonic_preview_context("C", "ionian")
        harmonic_map = controller.get_harmonic_map()
        controller.set_preview_chord(harmonic_map.nodes[4].seventh_symbol)
        self.assertEqual(controller.session.chords, ["C"])
        controller.apply_harmonic_chord()
        self.assertEqual(controller.session.chords, ["C", "G7"])
        self.assertTrue(controller.session.can_undo)

    def test_preview_listener_is_separate_and_project_mutation_is_explicit(self):
        session = ProgressionSession(initial_chords=["C"], key_root="C")
        controller = ProgressionSessionController(session)
        previews = []
        listener = lambda: previews.append(controller.musical_preview)
        controller.add_preview_listener(listener)
        before_state = repr(session.state)
        before_dirty = session.is_dirty
        before_revision = controller.revision
        harmonic_map = controller.set_harmonic_preview_context("C", "ionian")
        controller.set_preview_chord(
            harmonic_map.nodes[0].symbol,
            chord_type="triad",
            source="harmonic_map",
        )
        self.assertEqual(repr(session.state), before_state)
        self.assertEqual(session.is_dirty, before_dirty)
        self.assertEqual(controller.revision, before_revision)
        self.assertEqual(controller.musical_preview.chord_type, "triad")
        self.assertEqual(controller.musical_preview.selected_symbol, "C")
        self.assertGreaterEqual(len(previews), 2)
        controller.remove_preview_listener(listener)

    def test_insert_and_replace_preserve_timing_contract(self):
        session = ProgressionSession(
            initial_chords=["C", "G"],
            key_root="C",
        )
        session.set_chord_event_timing(0, 0, 480)
        session.set_chord_event_timing(1, 480, 480)
        controller = ProgressionSessionController(session)
        harmonic_map = controller.set_harmonic_preview_context("C", "ionian")
        controller.set_preview_chord(
            harmonic_map.nodes[4].seventh_symbol,
            chord_type="seventh",
        )
        controller.insert_harmonic_chord(1)
        self.assertEqual(controller.session.chords, ["C", "G7", "G"])
        timings = controller.session.state.chord_event_timings
        controller.replace_harmonic_chord(1)
        self.assertEqual(controller.session.chords[1], "G7")
        self.assertEqual(controller.session.state.chord_event_timings, timings)

    def test_unchanged_context_keeps_preview_history_and_revision(self):
        session = ProgressionSession(initial_chords=["C"], key_root="C")
        controller = ProgressionSessionController(session)
        harmonic_map = controller.set_harmonic_preview_context("D", "aeolian")
        controller.set_preview_chord(harmonic_map.nodes[0].seventh_symbol)
        notifications = []
        controller.add_listener(lambda: notifications.append(controller.revision))
        before_state, before_revision = repr(session.state), controller.revision
        controller.set_context(session.key_root, session.is_minor, session.bpm)
        controller.set_context(session.key_root, session.is_minor, int(session.bpm), session.time_signature)
        self.assertEqual(notifications, [])
        self.assertEqual(controller.revision, before_revision)
        self.assertEqual(repr(session.state), before_state)
        self.assertFalse(session.is_dirty)
        self.assertEqual(controller.musical_preview.tonic, "D")
        self.assertEqual(controller.musical_preview.selected_symbol, harmonic_map.nodes[0].seventh_symbol)
        with self.assertRaises(ValueError):
            controller.set_context(session.key_root, session.is_minor, float("nan"))
        self.assertEqual(controller.musical_preview.tonic, "D")
        controller.set_context(session.key_root, session.is_minor, 100.0)
        self.assertEqual(notifications, [before_revision + 1])
        self.assertIsNone(controller.musical_preview.selected_symbol)
        controller.undo()
        self.assertEqual(repr(session.state), before_state)

    def test_project_lifecycle_invalidates_preview(self):
        session = ProgressionSession(initial_chords=["C"], key_root="C")
        controller = ProgressionSessionController(session)
        harmonic_map = controller.set_harmonic_preview_context("F", "lydian")
        controller.set_preview_chord(harmonic_map.nodes[0].seventh_symbol)
        controller.new_project()
        preview = controller.musical_preview
        self.assertIsNone(preview.selected_symbol)
        self.assertEqual(preview.tonic, "C")
        self.assertEqual(preview.mode, "ionian")


if __name__ == "__main__":
    unittest.main()
