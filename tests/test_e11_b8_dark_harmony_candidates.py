"""Guards for the E11-B8 Dark Harmony review package.

The candidate file records current domain output next to a source-bound
reading. These tests detect drift in that output and keep the review locks in
place. A passing test is not musical acceptance: the human review gates in
research/gaps/E11-B8_DARK_HARMONY_REVIEW_PACKAGE.md stay open.
"""

from __future__ import annotations

import csv
import json
import re
import unittest
from pathlib import Path

import yaml

from src.steps.keyboard.chord_tones import render_chord_symbol
from src.steps.keyboard.harmony import chord_scale_fit
from src.steps.progression.advanced_harmony import build_secondary_dominants
from src.steps.progression.engine import resolve_roman_degree
from src.steps.progression.guided import chord_choices
from src.steps.theory.chord import parse_chord
from src.steps.theory.pitch import parse_spelling
from src.steps.theory.scale import construct_scale

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "knowledge/research/golden_cases/E11-B8_DARK_HARMONY_CANDIDATES.json"
MASTER = ROOT / "knowledge/research/golden_cases/golden_reference_cases.json"
MIRROR = ROOT / "tests/golden_cases/golden_reference_cases.json"
CLAIMS = ROOT / "knowledge/sources/MUSIC_SOURCE_CLAIM_REGISTER.csv"
AUDIT = ROOT / "knowledge/sources/CLAIM_AUDIT_MATRIX.csv"
SOURCES = ROOT / "knowledge/sources/curated_sources_registry.yaml"
LOCKED = {"CLAIM-016", "CLAIM-067", "CLAIM-068", "CLAIM-069"}
E11_B8_CLAIMS = {f"CLAIM-0{n}" for n in range(70, 76)}


def run_probe(probe: dict):
    kind, convention = probe["kind"], probe["convention"]
    if kind == "guided_chord_choices":
        return [[c.symbol, c.target] for c in chord_choices(
            probe["tonic"], probe["minor"], probe["chord_type"], probe["group"], convention)]
    if kind == "secondary_dominants":
        return [[c.roman, c.symbol, c.target_symbol]
                for c in build_secondary_dominants(probe["tonic"], probe["mode"], convention)]
    if kind == "roman_sequence":
        return [render_chord_symbol(resolve_roman_degree(
            degree, probe["tonic"], probe["minor"], convention=convention), convention)
            for degree in probe["degrees"]]
    if kind == "chord_scale_fit":
        inside, outside = chord_scale_fit(
            parse_chord(probe["chord"], convention=convention),
            construct_scale(parse_spelling(probe["tonic"], convention=convention), probe["mode"]))

        def names(tones):
            return [re.sub(r"-?\d+$", "", t.spelling.render(
                convention=convention, unicode_accidental=False)) for t in tones]
        return {"inside": names(inside), "outside": names(outside)}
    raise ValueError(f"Unknown probe kind: {kind}")


def _rows(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return {row["claim_id"]: row for row in csv.DictReader(handle)}


class E11B8CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(CANDIDATES.read_text(encoding="utf-8"))
        cls.candidates = cls.doc["candidates"]

    def test_snapshots_match_current_domain_output(self):
        for candidate in self.candidates:
            for entry in candidate["implementation_snapshot"]:
                with self.subTest(case=candidate["id"], probe=entry["probe"]):
                    self.assertEqual(run_probe(entry["probe"]), entry["output"])

    def test_candidates_stay_outside_the_golden_master_and_mirror(self):
        ids = {c["id"] for c in self.candidates}
        self.assertEqual(len(ids), len(self.candidates))
        for path in (MASTER, MIRROR):
            text = path.read_text(encoding="utf-8")
            for case_id in ids:
                with self.subTest(path=path.name, case=case_id):
                    self.assertNotIn(case_id, text)
        for candidate in self.candidates:
            self.assertEqual(candidate["status"], "PROPOSED_REVIEW_REQUIRED")
            self.assertFalse(candidate["in_golden_master"])

    def test_referenced_claims_remain_unapproved(self):
        register, audit = _rows(CLAIMS), _rows(AUDIT)
        referenced = {c for cand in self.candidates for c in cand["claims"] + cand["claims_not_used"]}
        for claim_id in referenced | LOCKED | E11_B8_CLAIMS:
            with self.subTest(claim=claim_id):
                self.assertEqual(register[claim_id]["validation_status"], "REVIEW_REQUIRED")
                self.assertEqual(audit[claim_id]["human_review"], "AUSSTEHEND")
                self.assertEqual(audit[claim_id]["production_approval"], "NONE_FROM_THIS_AUDIT")

    def test_cited_sources_are_registered_without_bundled_media(self):
        sources = {s["id"]: s for s in yaml.safe_load(SOURCES.read_text(encoding="utf-8"))["sources"]}
        register = _rows(CLAIMS)
        cited = {s for cand in self.candidates for s in cand["sources"]}
        cited |= {register[c]["source_id"] for c in E11_B8_CLAIMS}
        for source_id in cited:
            with self.subTest(source=source_id):
                self.assertIn(source_id, sources)
                self.assertTrue(sources[source_id]["reference_url"].startswith("https://"))
                self.assertRegex(sources[source_id]["usage_notes"].lower(),
                                 r"no (third-party )?text or media")


if __name__ == "__main__":
    unittest.main()
