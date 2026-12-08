#!/usr/bin/env python3
"""
tests/test_flexi_skills.py - Unit tests for to-fusion-inspect and to-fusion-flexi-* skills.

Verifies pure-Python scene risk analysis, V-cut articulation kinematics,
non-linear mini-keychain scaling floor clamps, multi-color naming validation,
0-100 P_flexi printability scoring & Hard-Fail Gates, clearance coupon specs,
JSON reference integrity, and SKILL.md frontmatter/length rules.
"""

import importlib.util
import json
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"


def _load_module(rel_path: str, module_name: str):
    full_path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(module_name, full_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


inspect_mod = _load_module(
    "skills/to-fusion-inspect/scripts/inspect_fusion_scene.py",
    "inspect_fusion_scene",
)
spine_mod = _load_module(
    "skills/to-fusion-flexi-articulator/scripts/spine_cutter_pipeline.py",
    "spine_cutter_pipeline",
)
multicolor_mod = _load_module(
    "skills/to-fusion-flexi-multicolor/scripts/export_multicolor_assembly.py",
    "export_multicolor_assembly",
)
printability_mod = _load_module(
    "skills/to-fusion-flexi-printability/scripts/audit_flexi_printability.py",
    "audit_flexi_printability",
)
coupon_mod = _load_module(
    "skills/to-fusion-flexi-printability/scripts/generate_flexi_clearance_coupon.py",
    "generate_flexi_clearance_coupon",
)


class TestFusionInspect(unittest.TestCase):
    def test_clean_parametric_scene(self):
        report = {
            "design_type": "parametric",
            "timeline": {"count": 12, "warnings": 0, "errors": 0, "suppressed": 0},
            "components": [
                {
                    "component_name": "Axolotl_Master",
                    "occurrence_path": "Axolotl_Master:1",
                    "brep_bodies": [{"name": "Body1", "is_solid": True}],
                    "mesh_bodies": [],
                }
            ],
        }
        summary = inspect_mod.summarize_scene_report(report)
        self.assertTrue(summary["safe_to_clone_solid"])
        self.assertEqual(summary["solid_body_count"], 1)
        self.assertEqual(summary["blockers"], [])
        self.assertEqual(summary["warnings"], [])

    def test_flags_loose_root_high_poly_mesh_and_timeline_error(self):
        report = {
            "design_type": "direct",
            "timeline": {"count": 5, "warnings": 1, "errors": 2, "suppressed": 0},
            "components": [
                {
                    "component_name": "ROOT",
                    "occurrence_path": "ROOT",
                    "brep_bodies": [
                        {"name": "LooseSolid", "is_solid": True},
                        {"name": "OpenShell", "is_solid": False},
                    ],
                    "mesh_bodies": [
                        {"name": "HeavySculpt", "triangle_count": 75000},
                        {"name": "MidMesh", "triangle_count": 15000},
                    ],
                }
            ],
        }
        summary = inspect_mod.summarize_scene_report(report)
        self.assertFalse(summary["safe_to_clone_solid"])
        self.assertEqual(len(summary["blockers"]), 2)  # timeline error + >50k mesh
        self.assertGreaterEqual(len(summary["warnings"]), 4)


class TestFlexiKinematicsAndScaling(unittest.TestCase):
    def test_vcut_parallel_vs_15deg_sweet_spot(self):
        parallel = spine_mod.compute_vcut_kinematics(
            body_width_mm=20.0, segment_pitch_mm=12.0, root_gap_mm=0.60, bevel_angle_deg=0.0
        )
        sweet = spine_mod.compute_vcut_kinematics(
            body_width_mm=20.0, segment_pitch_mm=12.0, root_gap_mm=0.60, bevel_angle_deg=15.0
        )
        self.assertLess(parallel["theta_max_deg"], 5.0)
        self.assertGreater(parallel["r_center_mm"], 150.0)

        self.assertGreater(sweet["theta_max_deg"], 30.0)
        self.assertLess(sweet["theta_max_deg"], 36.0)
        self.assertEqual(sweet["segments_for_180_uturn"], 6)

    def test_nonlinear_scaling_clamps_mini_keychain_floors(self):
        # 50% mini keychain in Silk PLA must clamp clearances, pin, and wall to Silk PLA floors
        clamped = spine_mod.clamp_scaled_parameters(
            scale_factor=0.50,
            material="Silk PLA",
            nozzle_mm=0.4,
            base_tail_bed_area_mm2=60.0,
        )
        self.assertTrue(clamped["requires_mini_cutter_preset"])
        self.assertEqual(clamped["xy_clearance_mm"], 0.35)
        self.assertEqual(clamped["z_bridge_gap_mm"], 0.45)
        self.assertEqual(clamped["pin_diameter_mm"], 3.0)
        self.assertEqual(clamped["link_wall_mm"], 2.0)
        self.assertEqual(clamped["projected_tail_bed_area_mm2"], 15.0)
        self.assertTrue(clamped["tail_adhesion_warning"])

    def test_nozzle_0_6_bumps_xy_clearance(self):
        clamped = spine_mod.clamp_scaled_parameters(
            scale_factor=0.60, material="PLA", nozzle_mm=0.6
        )
        self.assertAlmostEqual(clamped["xy_clearance_mm"], 0.40, places=3)


class TestMulticolorAndPrintability(unittest.TestCase):
    def test_color_body_naming_validation(self):
        res = multicolor_mod.validate_color_body_names(
            ["seg01_torso_white", "head_eyeL_black", "tail02_petal_pink"]
        )
        self.assertTrue(res["valid"])
        self.assertEqual(res["unique_color_count"], 3)

        bad = multicolor_mod.validate_color_body_names(["Body1", "seg01_torso_white"])
        self.assertFalse(bad["valid"])
        self.assertEqual(bad["invalid_names"], ["Body1"])

    def test_p_flexi_print_ready_axolotl(self):
        res = printability_mod.compute_p_flexi_score(
            min_bed_area_mm2=65.0,
            max_hb_ratio=1.3,
            min_xy_gap_mm=0.35,
            min_z_bridge_gap_mm=0.45,
            collision_count=0,
            has_bottom_chamfer=True,
            worst_overhang_deg=45.0,
            max_internal_bridge_mm=8.0,
            min_pin_diameter_mm=3.5,
            min_link_wall_mm=2.0,
            material="PLA+",
            is_multicolor=True,
            min_inlay_depth_mm=0.80,
            color_overlap_count=0,
        )
        self.assertEqual(res["verdict"], "PRINT-READY")
        self.assertGreaterEqual(res["p_flexi_score"], 95.0)
        self.assertEqual(res["hard_fails"], [])

    def test_p_flexi_hard_fails_downscaled_silk_dragon(self):
        res = printability_mod.compute_p_flexi_score(
            min_bed_area_mm2=16.0,
            max_hb_ratio=2.5,
            min_xy_gap_mm=0.175,
            min_z_bridge_gap_mm=0.225,
            min_pin_diameter_mm=1.75,
            min_link_wall_mm=1.2,
            pin_is_vertical_z=True,
            material="Silk PLA",
            has_keychain_eyelet=True,
            eyelet_bore_mm=4.0,
            eyelet_wall_mm=2.5,
            eyelet_printed_upright=True,
        )
        self.assertEqual(res["verdict"], "REDESIGN REQUIRED")
        self.assertGreaterEqual(len(res["hard_fails"]), 4)

    def test_coupon_spec_dimensions(self):
        spec = coupon_mod.build_coupon_spec()
        self.assertEqual(spec["station_count"], 5)
        self.assertEqual(spec["stations"][0]["bore_diameter_mm"], 3.4)
        self.assertEqual(spec["stations"][-1]["bore_diameter_mm"], 3.8)


class TestSkillAssetsAndFrontmatter(unittest.TestCase):
    NEW_SKILLS = [
        "to-fusion-inspect",
        "to-fusion-flexi-articulator",
        "to-fusion-flexi-multicolor",
        "to-fusion-flexi-printability",
    ]

    def test_skill_md_frontmatter_and_length(self):
        for skill_name in self.NEW_SKILLS:
            skill_md = SKILLS_DIR / skill_name / "SKILL.md"
            self.assertTrue(skill_md.exists(), f"Missing {skill_md}")
            text = skill_md.read_text(encoding="utf-8")
            lines = text.splitlines()
            self.assertLess(len(lines), 500, f"{skill_name}/SKILL.md exceeds 500 lines")
            self.assertIn(f"name: {skill_name}", text)
            self.assertIn("description:", text)

    def test_json_references_valid_and_weights_sum_to_one(self):
        rubric_path = (
            SKILLS_DIR / "to-fusion-flexi-printability" / "references" / "flexi-scoring-rubric.json"
        )
        presets_path = (
            SKILLS_DIR / "to-fusion-flexi-printability" / "references" / "material-presets.json"
        )
        rubric = json.loads(rubric_path.read_text(encoding="utf-8"))
        presets = json.loads(presets_path.read_text(encoding="utf-8"))

        weight_sum = sum(rubric["weights"].values())
        self.assertAlmostEqual(weight_sum, 1.0, places=6)
        for mat in ("PLA+", "PLA", "Silk PLA", "PETG"):
            self.assertIn(mat, presets["materials"])


if __name__ == "__main__":
    unittest.main()
