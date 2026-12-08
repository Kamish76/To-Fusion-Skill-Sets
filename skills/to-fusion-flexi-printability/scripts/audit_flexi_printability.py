#!/usr/bin/env python3
"""
audit_flexi_printability.py - Fusion 360 B-Rep Flexi Audit & 0-100 P_flexi Scoring Engine.

Combines:
1. Pure-Python `compute_p_flexi_score()` engine (unit-testable outside Fusion 360).
2. Fusion 360 API `audit_flexi_assembly()` for bed contact, knock-over H/B ratio,
   downward face overhang/bridge detection, multi-body collision detection, and
   inter-segment clearance measurement.
3. `measure_bounded_wall_mm()` using `TemporaryBRepManager` sheet copies so
   parallel planar faces on the same body are measured accurately as bounded faces.
"""

from __future__ import annotations

import itertools
import math
from typing import Any, Dict, List, Optional


def compute_p_flexi_score(
    min_bed_area_mm2: float,
    max_hb_ratio: float,
    min_xy_gap_mm: float,
    min_z_bridge_gap_mm: float,
    collision_count: int = 0,
    has_bottom_chamfer: bool = True,
    worst_overhang_deg: float = 45.0,
    max_internal_bridge_mm: float = 8.0,
    has_floating_island: bool = False,
    min_pin_diameter_mm: float = 3.0,
    min_link_wall_mm: float = 1.6,
    pin_is_vertical_z: bool = False,
    material: str = "PLA+",
    has_keychain_eyelet: bool = False,
    eyelet_bore_mm: Optional[float] = None,
    eyelet_wall_mm: Optional[float] = None,
    eyelet_printed_upright: bool = False,
    is_multicolor: bool = False,
    min_inlay_depth_mm: Optional[float] = None,
    color_overlap_count: int = 0,
    com_outside_base: bool = False,
) -> Dict[str, Any]:
    """
    Compute the 0-100 Flexi-Specific Printability Factor (P_flexi) and Hard-Fail Gates.

    P_flexi = 0.25*S_adhesion + 0.25*S_clearance + 0.20*S_overhang
            + 0.20*S_strength + 0.10*S_hw_color
    """
    hard_fails: List[str] = []
    tuning_notes: List[str] = []

    # 1. Bed Adhesion & Knock-Over (25%)
    s_adhesion = 100.0
    if min_bed_area_mm2 < 20.0:
        hard_fails.append(f"BED_AREA={min_bed_area_mm2:.1f}mm2 (<20mm2)")
        s_adhesion -= 60.0
    elif min_bed_area_mm2 < 40.0:
        s_adhesion -= 25.0
        tuning_notes.append(
            "Add 0.2 mm sacrificial mouse-ear discs or outer-only brim (0.12-0.20 mm gap) on narrow tail tips."
        )

    if max_hb_ratio > 3.5:
        hard_fails.append(f"KNOCKOVER_HB={max_hb_ratio:.2f} (>3.5)")
        s_adhesion -= 40.0
    elif max_hb_ratio > 2.0:
        s_adhesion -= 20.0
        tuning_notes.append("Reduce travel speed or enable z-hop to avoid knocking over tall segments.")

    if com_outside_base:
        hard_fails.append("COM_OUTSIDE_BASE_HULL")
        s_adhesion = 0.0
    s_adhesion = max(0.0, min(100.0, s_adhesion))

    # 2. Clearance & Zero-Interference (25%)
    s_clearance = 100.0
    is_strict_mat = material in ("PETG", "Silk PLA")
    xy_hard_floor = 0.25 if is_strict_mat else 0.20
    xy_pass_target = 0.35 if is_strict_mat else 0.30

    if collision_count > 0:
        hard_fails.append(f"INTERFERENCE_COUNT={collision_count}")
        s_clearance -= 80.0

    if min_xy_gap_mm < xy_hard_floor:
        hard_fails.append(f"MIN_XY_GAP={min_xy_gap_mm:.3f}mm (<{xy_hard_floor:.2f}mm)")
        s_clearance -= 60.0
    elif min_xy_gap_mm < xy_pass_target:
        s_clearance -= 20.0
        tuning_notes.append(
            f"Tight XY gap ({min_xy_gap_mm:.2f} mm for {material}); calibrate flow and keep Seam Position Aligned/Rear."
        )

    if min_z_bridge_gap_mm < 0.30:
        hard_fails.append(f"MIN_Z_BRIDGE_GAP={min_z_bridge_gap_mm:.3f}mm (<0.30mm)")
        s_clearance -= 50.0
    elif min_z_bridge_gap_mm < 0.40:
        s_clearance -= 15.0
        tuning_notes.append("Tight Z bridge gap (<0.40 mm); set bridge flow to 95% and max bridge cooling.")

    if not has_bottom_chamfer:
        s_clearance -= 20.0
        tuning_notes.append("Missing 0.5 mm x 45 deg bottom chamfer; enable 0.15-0.20 mm Elephant Foot Compensation.")
    s_clearance = max(0.0, min(100.0, s_clearance))

    # 3. Internal Cavity Overhang & Bridge Audit (20%)
    s_overhang = 100.0
    if has_floating_island:
        hard_fails.append("UNSUPPORTED_FLOATING_ISLAND")
        s_overhang -= 70.0
    if max_internal_bridge_mm > 20.0:
        hard_fails.append(f"INTERNAL_BRIDGE={max_internal_bridge_mm:.1f}mm (>20mm)")
        s_overhang -= 60.0
    elif max_internal_bridge_mm > 10.0:
        s_overhang -= 20.0
        tuning_notes.append(
            f"Internal bridge span {max_internal_bridge_mm:.1f} mm (>10 mm); use 95% bridge flow and max cooling."
        )
    if worst_overhang_deg > 55.0:
        s_overhang -= 25.0
    elif worst_overhang_deg > 45.0:
        s_overhang -= 15.0
    s_overhang = max(0.0, min(100.0, s_overhang))

    # 4. Pin Shear & Silk PLA Delamination Risk (20%)
    s_strength = 100.0
    if min_link_wall_mm < 1.0:
        hard_fails.append(f"LINK_WALL={min_link_wall_mm:.2f}mm (<1.0mm)")
        s_strength -= 60.0
    elif min_link_wall_mm < 1.6:
        s_strength -= 25.0
        tuning_notes.append("Link wall <1.6 mm; enforce 3-4 Arachne perimeters with Detect Thin Walls OFF.")

    if material == "Silk PLA":
        if pin_is_vertical_z and min_pin_diameter_mm < 2.0:
            hard_fails.append(f"SILK_Z_PIN={min_pin_diameter_mm:.2f}mm (<2.0mm)")
            s_strength -= 70.0
        elif pin_is_vertical_z and min_pin_diameter_mm < 3.0:
            s_strength -= 30.0
            tuning_notes.append(
                "Silk PLA vertical Z-pin <3.0 mm loses up to 81% impact strength; print hotter (215-225C) & slower (35 mm/s) or switch to horizontal anchor bars."
            )
        elif min_pin_diameter_mm < 2.5:
            s_strength -= 20.0
    else:
        if min_pin_diameter_mm < 2.0:
            hard_fails.append(f"PIN_DIAMETER={min_pin_diameter_mm:.2f}mm (<2.0mm)")
            s_strength -= 60.0
        elif min_pin_diameter_mm < 2.2:
            s_strength -= 20.0
    s_strength = max(0.0, min(100.0, s_strength))

    # 5. Keychain Loop & Multi-Color Audit (10%)
    s_hw_color = 100.0
    if has_keychain_eyelet:
        if eyelet_printed_upright:
            hard_fails.append("EYELET_UPRIGHT_Z_TENSION")
            s_hw_color -= 60.0
        if eyelet_wall_mm is not None and eyelet_wall_mm < 1.8:
            hard_fails.append(f"EYELET_WALL={eyelet_wall_mm:.2f}mm (<1.8mm)")
            s_hw_color -= 50.0
        elif eyelet_wall_mm is not None and eyelet_wall_mm < 2.5:
            s_hw_color -= 20.0
        if eyelet_bore_mm is not None and eyelet_bore_mm < 4.0:
            s_hw_color -= 15.0
            tuning_notes.append("Keychain bore <4.0 mm may bind doubled split-ring wire; target 4.0-5.0 mm.")

    if is_multicolor:
        if color_overlap_count > 0:
            hard_fails.append(f"COLOR_OVERLAP_COUNT={color_overlap_count}")
            s_hw_color -= 60.0
        if min_inlay_depth_mm is not None and min_inlay_depth_mm < 0.60:
            s_hw_color -= 20.0
            tuning_notes.append("Flush color inlay <0.60 mm risks backing color bleed-through; deepen to 0.60-0.80 mm.")
    s_hw_color = max(0.0, min(100.0, s_hw_color))

    p_flexi = round(
        0.25 * s_adhesion
        + 0.25 * s_clearance
        + 0.20 * s_overhang
        + 0.20 * s_strength
        + 0.10 * s_hw_color,
        1,
    )

    if hard_fails or p_flexi < 65.0:
        verdict = "REDESIGN REQUIRED"
    elif p_flexi < 85.0:
        verdict = "PRINTABLE WITH TUNING"
    else:
        verdict = "PRINT-READY"

    return {
        "p_flexi_score": p_flexi,
        "verdict": verdict,
        "hard_fails": hard_fails,
        "tuning_notes": tuning_notes,
        "pillars": {
            "adhesion": round(s_adhesion, 1),
            "clearance": round(s_clearance, 1),
            "overhang": round(s_overhang, 1),
            "strength": round(s_strength, 1),
            "hw_color": round(s_hw_color, 1),
        },
    }


def audit_flexi_assembly(
    design: Any,
    material: str = "PLA+",
    target_comp: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Run automated bed-contact, knock-over H/B ratio, downward-face overhang/bridge,
    multi-body interference, and inter-segment clearance checks inside Fusion 360.
    """
    import adsk.core

    app = adsk.core.Application.get()
    comp = target_comp if target_comp is not None else design.rootComponent
    bodies = [b for b in comp.bRepBodies if b.isLightBulbOn and b.isSolid]
    if not bodies:
        return {"error": f"No visible solid bodies found in '{comp.name}'."}

    z_global_min = min(b.boundingBox.minPoint.z for b in bodies)  # internal cm
    hard_fails: List[str] = []
    segment_reports: List[Dict[str, Any]] = []

    for b in bodies:
        bb = b.boundingBox
        l_mm = (bb.maxPoint.x - bb.minPoint.x) * 10.0
        w_mm = (bb.maxPoint.y - bb.minPoint.y) * 10.0
        h_mm = (bb.maxPoint.z - bb.minPoint.z) * 10.0
        b_min = max(0.1, min(l_mm, w_mm))
        hb_ratio = h_mm / b_min

        bed_area_mm2 = 0.0
        worst_overhang_deg = 0.0
        horiz_down_candidates = 0

        for face in b.faces:
            eva = face.evaluator
            pr = eva.parametricRange()
            pts2d = []
            for i in range(4):
                u = pr.minPoint.x + (pr.maxPoint.x - pr.minPoint.x) * (i + 0.5) / 4.0
                for j in range(4):
                    v = pr.minPoint.y + (pr.maxPoint.y - pr.minPoint.y) * (j + 0.5) / 4.0
                    p2 = adsk.core.Point2D.create(u, v)
                    if eva.isParameterOnFace(p2):
                        pts2d.append(p2)
            if not pts2d:
                continue
            ok_n, normals = eva.getNormalsAtParameters(pts2d)
            ok_p, points = eva.getPointsAtParameters(pts2d)
            if not (ok_n and ok_p):
                continue

            # Coplanar bed contact at Z_min (0.05 mm tolerance = 0.005 cm)
            if face.boundingBox.maxPoint.z <= z_global_min + 0.005 and all(n.z < -0.99 for n in normals):
                bed_area_mm2 += face.area * 100.0  # cm^2 -> mm^2
                continue

            for n, pt in zip(normals, points):
                n.normalize()
                if pt.z > z_global_min + 0.005 and n.z < -0.01:
                    ang = math.degrees(math.asin(min(1.0, abs(n.z))))
                    if ang > worst_overhang_deg:
                        worst_overhang_deg = ang
                    if ang > 88.0 and face.area * 100.0 > 4.0:
                        horiz_down_candidates += 1

        if bed_area_mm2 < 20.0:
            hard_fails.append(f"{b.name}: BED_AREA={bed_area_mm2:.1f}mm2 (<20mm2)")
        if hb_ratio > 3.5:
            hard_fails.append(f"{b.name}: KNOCKOVER_HB={hb_ratio:.2f} (>3.5)")

        segment_reports.append({
            "name": b.name,
            "bed_area_mm2": round(bed_area_mm2, 1),
            "hb_ratio": round(hb_ratio, 2),
            "worst_overhang_deg": round(worst_overhang_deg, 1),
            "horiz_down_faces": horiz_down_candidates,
        })

    # 2. Multi-body interference check
    coll = adsk.core.ObjectCollection.create()
    for b in bodies:
        coll.add(b)
    inter_in = design.createInterferenceInput(coll)
    inter_res = design.analyzeInterference(inter_in)
    collisions = [(r.entityOne.name, r.entityTwo.name) for r in inter_res]
    if collisions:
        hard_fails.append(f"INTERFERENCE_COUNT={len(collisions)}")

    # 3. Bounded inter-segment minimum clearance (adjacent bodies)
    min_gap_mm = 999.0
    for b1, b2 in itertools.combinations(bodies, 2):
        bb1, bb2 = b1.boundingBox, b2.boundingBox
        if (
            bb1.maxPoint.x + 0.5 < bb2.minPoint.x
            or bb2.maxPoint.x + 0.5 < bb1.minPoint.x
            or bb1.maxPoint.y + 0.5 < bb2.minPoint.y
            or bb2.maxPoint.y + 0.5 < bb1.minPoint.y
        ):
            continue
        res = app.measureManager.measureMinimumDistance(b1, b2)
        gap_mm = res.value * 10.0
        if gap_mm < min_gap_mm:
            min_gap_mm = gap_mm

    xy_floor = 0.25 if material in ("PETG", "Silk PLA") else 0.20
    if min_gap_mm < xy_floor:
        hard_fails.append(f"MIN_CLEARANCE={min_gap_mm:.3f}mm (<{xy_floor}mm)")

    return {
        "component": comp.name,
        "material": material,
        "segment_count": len(bodies),
        "min_inter_body_gap_mm": round(min_gap_mm, 3) if min_gap_mm < 999 else None,
        "collisions": collisions,
        "hard_fails": hard_fails,
        "segments": segment_reports,
    }


def measure_bounded_wall_mm(app: Any, face1: Any, face2: Any) -> float:
    """
    Measure true bounded distance between two opposing planar BRepFaces on the same body
    via TemporaryBRepManager sheet copies (avoids Fusion's infinite-plane measurement).
    """
    import adsk.fusion

    tmp_mgr = adsk.fusion.TemporaryBRepManager.get()
    sheet1 = tmp_mgr.copy(face1)
    sheet2 = tmp_mgr.copy(face2)
    return app.measureManager.measureMinimumDistance(sheet1, sheet2).value * 10.0
