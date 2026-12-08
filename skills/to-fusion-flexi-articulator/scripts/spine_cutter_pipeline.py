#!/usr/bin/env python3
"""
spine_cutter_pipeline.py - Pure-Python Flexi Kinematics/Scaling + Fusion 360 Spine Cutter API.

Pure-Python engineering calculators (`compute_vcut_kinematics`, `clamp_scaled_parameters`)
can be imported and unit-tested outside Fusion 360. Fusion 360 API helpers
(`slice_flat_belly`, `create_spine_joint_planes`, `apply_boolean_joint_cutter`)
lazy-import `adsk.core` and `adsk.fusion` so the module compiles cleanly everywhere.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional


def mm(val_mm: float) -> float:
    """Convert millimeters to Autodesk Fusion 360 internal centimeters."""
    return float(val_mm) / 10.0


# ---------------------------------------------------------------------------
# Pure-Python Analytical Kinematics & Non-Linear Scaling Calculators
# ---------------------------------------------------------------------------

MATERIAL_FLOORS_MM: Dict[str, Dict[str, float]] = {
    "PLA+": {
        "xy_clearance_mm": 0.25,
        "z_bridge_gap_mm": 0.40,
        "pin_diameter_mm": 2.2,
        "link_wall_mm": 1.6,
        "eyelet_bore_mm": 4.0,
        "eyelet_wall_mm": 2.5,
    },
    "PLA": {
        "xy_clearance_mm": 0.30,
        "z_bridge_gap_mm": 0.40,
        "pin_diameter_mm": 2.2,
        "link_wall_mm": 1.6,
        "eyelet_bore_mm": 4.0,
        "eyelet_wall_mm": 2.5,
    },
    "Silk PLA": {
        "xy_clearance_mm": 0.35,
        "z_bridge_gap_mm": 0.45,
        "pin_diameter_mm": 3.0,
        "link_wall_mm": 2.0,
        "eyelet_bore_mm": 4.0,
        "eyelet_wall_mm": 3.0,
    },
    "PETG": {
        "xy_clearance_mm": 0.35,
        "z_bridge_gap_mm": 0.45,
        "pin_diameter_mm": 2.5,
        "link_wall_mm": 1.6,
        "eyelet_bore_mm": 4.0,
        "eyelet_wall_mm": 2.5,
    },
}


def compute_vcut_kinematics(
    body_width_mm: float,
    segment_pitch_mm: float,
    root_gap_mm: float = 0.60,
    bevel_angle_deg: float = 15.0,
) -> Dict[str, float]:
    """
    Analytical V-cut articulation kinematics model.

    Args:
        body_width_mm: Local cross-section width W (mm).
        segment_pitch_mm: Center-to-center distance P between adjacent joints (mm).
        root_gap_mm: Centerline spine gap g_root (mm), typically 2 * xy_clearance.
        bevel_angle_deg: Per-face V-cut bevel angle beta (degrees; total V = 2 * beta).

    Returns:
        Dict with outer skin gap, single-side stop angle theta_max (deg),
        centerline bend radius R_center (mm), inner coil radius R_inner (mm),
        and minimum segment count n_180 for a 180-degree U-turn.
    """
    if body_width_mm <= 0 or segment_pitch_mm <= 0 or root_gap_mm <= 0:
        raise ValueError("body_width_mm, segment_pitch_mm, and root_gap_mm must be positive.")

    beta_rad = math.radians(bevel_angle_deg)
    tan_beta = math.tan(beta_rad)
    g_edge_mm = root_gap_mm + body_width_mm * tan_beta

    half_theta_rad = math.atan((root_gap_mm / body_width_mm) + tan_beta)
    theta_max_deg = math.degrees(2.0 * half_theta_rad)

    sin_half = math.sin(half_theta_rad)
    r_center_mm = segment_pitch_mm / (2.0 * sin_half) if sin_half > 1e-9 else float("inf")
    r_inner_mm = max(0.0, r_center_mm - (body_width_mm / 2.0))
    n_180 = math.ceil(180.0 / theta_max_deg) if theta_max_deg > 1e-9 else 999

    return {
        "body_width_mm": round(body_width_mm, 2),
        "segment_pitch_mm": round(segment_pitch_mm, 2),
        "bevel_angle_deg": round(bevel_angle_deg, 2),
        "total_v_angle_deg": round(2.0 * bevel_angle_deg, 2),
        "outer_skin_gap_mm": round(g_edge_mm, 2),
        "theta_max_deg": round(theta_max_deg, 2),
        "r_center_mm": round(r_center_mm, 2),
        "r_inner_mm": round(r_inner_mm, 2),
        "segments_for_180_uturn": int(n_180),
    }


def clamp_scaled_parameters(
    scale_factor: float,
    material: str = "PLA+",
    nozzle_mm: float = 0.4,
    base_xy_clearance_mm: float = 0.35,
    base_z_bridge_gap_mm: float = 0.45,
    base_pin_diameter_mm: float = 3.5,
    base_link_wall_mm: float = 2.4,
    base_tail_bed_area_mm2: float = 80.0,
) -> Dict[str, Any]:
    """
    Apply non-linear scaling laws for mini flexi keychains and tapered tails.

    Scales outer geometry by `scale_factor` while clamping clearances, pin diameter,
    and link wall thickness to fixed FDM floors for the chosen filament and nozzle.
    Also reports the naive uniform-scale tail bed area (s^2) so agents can flag
    knock-over risks (< 20 mm^2) before touching Fusion 360.
    """
    if scale_factor <= 0:
        raise ValueError("scale_factor must be positive.")

    floors = MATERIAL_FLOORS_MM.get(material, MATERIAL_FLOORS_MM["PLA+"])
    nozzle_bump = 0.10 if nozzle_mm >= 0.6 else 0.0

    clamped_xy = max(base_xy_clearance_mm * scale_factor, floors["xy_clearance_mm"] + nozzle_bump)
    clamped_z = max(base_z_bridge_gap_mm * scale_factor, floors["z_bridge_gap_mm"])
    clamped_pin = max(base_pin_diameter_mm * scale_factor, floors["pin_diameter_mm"])
    clamped_wall = max(base_link_wall_mm * scale_factor, floors["link_wall_mm"])
    projected_tail_area = base_tail_bed_area_mm2 * (scale_factor ** 2)

    return {
        "scale_factor": round(scale_factor, 3),
        "material": material,
        "nozzle_mm": nozzle_mm,
        "requires_mini_cutter_preset": scale_factor < 0.80,
        "xy_clearance_mm": round(clamped_xy, 3),
        "z_bridge_gap_mm": round(clamped_z, 3),
        "pin_diameter_mm": round(clamped_pin, 2),
        "link_wall_mm": round(clamped_wall, 2),
        "projected_tail_bed_area_mm2": round(projected_tail_area, 1),
        "tail_adhesion_warning": projected_tail_area < 20.0,
    }


# ---------------------------------------------------------------------------
# Autodesk Fusion 360 API Spine Cutter Helpers
# ---------------------------------------------------------------------------

def slice_flat_belly(
    comp: Any,
    body: Any,
    cut_height_mm: float,
    remove_offcut: bool = False,
) -> Any:
    """
    Slice a flat print-bed belly plane across `body` at `Z_min + cut_height_mm`.
    Note: SplitBodyFeatures accepts ONE splitting tool per invocation.
    """
    import adsk.core

    z_min_cm = body.boundingBox.minPoint.z
    plane_in = comp.constructionPlanes.createInput()
    plane_in.setByOffset(
        comp.xYConstructionPlane,
        adsk.core.ValueInput.createByReal(z_min_cm + mm(cut_height_mm)),
    )
    belly_plane = comp.constructionPlanes.add(plane_in)

    split_feats = comp.features.splitBodyFeatures
    split_in = split_feats.createInput(body, belly_plane, True)
    split_feat = split_feats.add(split_in)

    bodies = list(split_feat.bodies)
    kept_body = max(bodies, key=lambda b: b.boundingBox.maxPoint.z)
    for b in bodies:
        if b != kept_body:
            if remove_offcut:
                comp.features.removeFeatures.add(b)
            else:
                b.isLightBulbOn = False
    return kept_body


def create_spine_joint_planes(
    comp: Any,
    spine_curve: Any,
    distances_mm: List[float],
) -> List[Any]:
    """
    Create spine-normal construction planes along `spine_curve` at physical mm distances.
    Uses `ConstructionPlaneInput.setByPath` (replaces retired `setByDistanceOnPath`).
    """
    import adsk.core
    import adsk.fusion

    path = comp.features.createPath(spine_curve, True)
    planes: List[Any] = []
    for d_mm in distances_mm:
        p_in = comp.constructionPlanes.createInput()
        dist_val = adsk.core.ValueInput.createByReal(mm(d_mm))
        p_in.setByPath(
            path,
            adsk.fusion.PathDistanceTypes.PhysicalPathDistanceType,
            dist_val,
        )
        planes.append(comp.constructionPlanes.add(p_in))
    return planes


def apply_boolean_joint_cutter(
    comp: Any,
    target_segments: List[Any],
    neg_cutter_body: Any,
    pos_link_body: Optional[Any],
    anchor_point: Any,
    taper_factor: float = 1.0,
) -> None:
    """
    Apply a parametric boolean joint cutter to adjacent segments.

    Only scales directly down to ~0.80; below 0.80, callers must instantiate a
    dedicated mini-cutter preset generated from `clamp_scaled_parameters()`.
    """
    import adsk.core
    import adsk.fusion

    if taper_factor < 0.80:
        raise ValueError(
            f"taper_factor={taper_factor:.2f} < 0.80 would collapse FDM clearances. "
            "Instantiate a clamped mini-cutter preset instead of uniform ScaleFeatures."
        )

    if abs(taper_factor - 1.0) > 1e-4:
        scale_feats = comp.features.scaleFeatures
        coll = adsk.core.ObjectCollection.create()
        coll.add(neg_cutter_body)
        if pos_link_body:
            coll.add(pos_link_body)
        s_in = scale_feats.createInput(
            coll,
            anchor_point,
            adsk.core.ValueInput.createByReal(taper_factor),
        )
        scale_feats.add(s_in)

    combine_feats = comp.features.combineFeatures

    # Step A: Boolean CUT V-gap and internal cavity across adjacent segments
    for seg in target_segments:
        tools = adsk.core.ObjectCollection.create()
        tools.add(neg_cutter_body)
        c_in = combine_feats.createInput(seg, tools)
        c_in.operation = adsk.fusion.FeatureOperations.CutFeatureOperation
        c_in.isKeepToolBodies = True
        combine_feats.add(c_in)

    # Step B: Boolean JOIN positive link/bar into anterior segment (omit for captive floating links)
    if pos_link_body and len(target_segments) >= 1:
        tools = adsk.core.ObjectCollection.create()
        tools.add(pos_link_body)
        j_in = combine_feats.createInput(target_segments[0], tools)
        j_in.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation
        j_in.isKeepToolBodies = False
        combine_feats.add(j_in)
