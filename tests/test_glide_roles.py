"""The STEPS role register must resolve against the adopted Glide design contract."""
from __future__ import annotations

from pathlib import Path
import unittest

from app.ui import glide_roles
from glide_bento.tokens import DEFAULT_TOKENS
from glide_shell import design_contract

ROOT = Path(__file__).resolve().parents[1]


class TestGlideRoles(unittest.TestCase):
    def test_contract_v2_is_adopted_and_every_binding_resolves(self):
        self.assertEqual(design_contract.DESIGN_CONTRACT_VERSION, 2)
        categories = [binding.steps_category for binding in glide_roles.STEPS_DESIGN_ROLE_BINDINGS]
        self.assertEqual(len(categories), len(set(categories)))
        for binding in glide_roles.STEPS_DESIGN_ROLE_BINDINGS:
            with self.subTest(category=binding.steps_category):
                self.assertTrue(glide_roles.resolve_design_role_px(binding.role))
        with self.assertRaises(KeyError):
            glide_roles.resolve_design_role_px("row.regular")

    def test_bindings_match_the_metrics_steps_actually_uses(self):
        roles = {b.steps_category: b.role for b in glide_roles.STEPS_DESIGN_ROLE_BINDINGS}
        for category, used in (
            ("workspace_margin", DEFAULT_TOKENS.grid_margin),
            ("grid_gap", DEFAULT_TOKENS.gap_default),
            ("card_inner_padding", (DEFAULT_TOKENS.card_padding_x, DEFAULT_TOKENS.card_padding_y)),
            ("focus_ring", 2),
        ):
            with self.subTest(category=category):
                self.assertEqual(glide_roles.resolve_design_role_px(roles[category]), used)
        # Geometry scales, the focus ring does not.
        self.assertEqual(glide_roles.resolve_design_role_px(roles["workspace_margin"], 1.5), 24)
        self.assertEqual(glide_roles.resolve_design_role_px(roles["focus_ring"], 1.5), 2)

    def test_audited_call_sites_exist(self):
        for site in glide_roles.STEPS_GLIDE_HOST_AUDIT:
            for location in site.steps_location.split(", "):
                with self.subTest(component=site.component, location=location):
                    self.assertTrue((ROOT / location.split("::")[0]).is_file())


if __name__ == "__main__":
    unittest.main()
