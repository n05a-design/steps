"""Exercise release-note validation without talking to GitHub."""
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.render_steps_release import ROOT, render


class ReleaseDraftTests(unittest.TestCase):
    def setUp(self):
        self.release_dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        package = self.version.removesuffix("-dev") + ".dev0"
        self.wheel = self.release_dir / f"steps_music-{package}-py3-none-any.whl"
        self.wheel.write_bytes(b"synthetic release fixture")

    def test_release_structure_and_actual_asset_digest(self):
        draft = render(ROOT, "a" * 40, {"wheel": self.wheel})
        self.assertIn(f"STEPS {self.version}", draft)
        self.assertIn(f"/releases/download/v{self.version}/{self.wheel.name}", draft)
        self.assertIn(sha256(self.wheel.read_bytes()).hexdigest(), draft)
        self.assertIn("MPL-2.0", draft)
        self.assertIn("More from SHAYE", draft)
        self.assertIn("Chess &amp; Chains", draft)
        self.assertIn("Technical changelog", draft)
        self.assertEqual(draft.count("/releases/download/"), 1)
        self.assertNotIn("$version", draft)
        self.assertNotIn("GlideSetup", draft)

    def test_wrong_version_wrong_product_and_empty_artifact_are_rejected(self):
        for name in ("glide_tools-0.9.0.dev0-py3-none-any.whl", "steps_music-1.0-py3-none-any.whl"):
            with self.subTest(name=name):
                wrong = self.release_dir / name
                wrong.write_bytes(b"invalid fixture")
                with self.assertRaisesRegex(ValueError, "incorrectly named"):
                    render(ROOT, "a" * 40, {"wheel": wrong})
        self.wheel.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "empty"):
            render(ROOT, "a" * 40, {"wheel": self.wheel})


    def test_defective_template_and_missing_brand_resource_are_rejected(self):
        root = self.release_dir / "repo"
        template_name = "templates/steps_release.md.in"
        logo_name = "glide_shell/brand_assets/steps.png"
        for name in ("LICENSE", "CHANGELOG.md", "VERSION", "pyproject.toml", template_name,
                     logo_name, "glide_shell/brand_assets/glide.png", "glide_shell/brand_assets/chess-and-chains.png"):
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        template = root / template_name
        source = template.read_text(encoding="utf-8")
        scenarios = (
            (source + "\nTODO\n", "placeholder"),
            (source + "\nThis binary is signed.\n", "signing claim"),
            (source.replace("STEPS $version", "Glide $version", 1), "product or version title"),
            (source.replace("$checksums", ""), "missing the checksum"),
            (source.replace("Mozilla Public License 2.0", "Wrong license"), "license link"),
            (source + "\nhttps://github.com/n05a-design/glide-to-do/releases/download/v1.2.1/Glide.zip\n",
             "download URLs"),
        )
        for unsafe, error in scenarios:
            with self.subTest(error=error):
                template.write_text(unsafe, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, error):
                    render(root, "a" * 40, {"wheel": self.wheel})
        template.write_text(source, encoding="utf-8")
        (root / logo_name).unlink()
        with self.assertRaisesRegex(ValueError, "Missing release resource"):
            render(root, "a" * 40, {"wheel": self.wheel})
