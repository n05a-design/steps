import json
import tempfile
import unittest
from pathlib import Path

from scripts.distribution_resources import ROOT, resource_mappings
from scripts.package_license_notices import _framework_license


class DistributionResourceTests(unittest.TestCase):
    def test_allowlist_contains_required_runtime_contract_without_research_assets(self):
        mappings = resource_mappings()
        destinations = {target.as_posix() for _source, target in mappings}
        self.assertIn("app/locales/en.json", destinations)
        self.assertIn("app/locales/de.json", destinations)
        self.assertIn("design/tokens/tokens.json", destinations)
        self.assertIn("knowledge/sources/registry.yaml", destinations)
        self.assertIn("glide_shell/SHELL_MANIFEST.json", destinations)
        self.assertIn("glide_bento/BENTO_MANIFEST.json", destinations)
        self.assertIn("src/steps/progression/reviewed_progressions.json", destinations)
        self.assertFalse(any("research" in target.parts for _source, target in mappings))
        self.assertFalse(any(".git" in target.parts or "__pycache__" in target.parts for _, target in mappings))

    def test_distribution_documents_are_separate_from_runtime_resources(self):
        runtime = {source for source, _target in resource_mappings()}
        full = {source for source, _target in resource_mappings(include_documents=True)}
        self.assertEqual(full - runtime, {ROOT / "README.md", ROOT / "README.de.md"})

    def test_framework_license_candidates_include_platform_library_paths(self):
        candidates = _framework_license("Tcl")
        self.assertTrue(candidates)
        self.assertTrue(any(
            path.name in {"license.terms", "copyright"} for path in candidates
        ))

    def test_manifest_rejects_missing_resources_and_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "distribution_resources.json").write_text(
                json.dumps({
                    "schema_version": 1,
                    "runtime_resources": [
                        {"pattern": "../outside.txt", "destination": "../escape"},
                    ],
                    "distribution_documents": [],
                }),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "escapes bundle"):
                resource_mappings(root=root)


if __name__ == "__main__":
    unittest.main()
