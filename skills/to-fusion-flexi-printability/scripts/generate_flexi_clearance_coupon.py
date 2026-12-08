#!/usr/bin/env python3
"""
generate_flexi_clearance_coupon.py - Parametric 2-Segment Flexi Clearance Ladder Coupon.

Generates a fast-printing calibration array in an isolated Fusion 360 component
(`Flexi_Clearance_Coupon`) testing XY radial clearances (0.20, 0.25, 0.30, 0.35,
0.40 mm) and Z bridge gaps (0.35, 0.40, 0.45 mm) for any target filament/printer.
"""

from __future__ import annotations

from typing import Any, Dict, Sequence


DEFAULT_XY_STEPS_MM = (0.20, 0.25, 0.30, 0.35, 0.40)
DEFAULT_Z_STEPS_MM = (0.35, 0.40, 0.45)


def mm(val_mm: float) -> float:
    """Convert millimeters to Autodesk Fusion 360 internal centimeters."""
    return float(val_mm) / 10.0


def build_coupon_spec(
    xy_steps_mm: Sequence[float] = DEFAULT_XY_STEPS_MM,
    z_steps_mm: Sequence[float] = DEFAULT_Z_STEPS_MM,
    pin_diameter_mm: float = 3.0,
    link_wall_mm: float = 2.0,
    block_height_mm: float = 8.0,
) -> Dict[str, Any]:
    """Return the deterministic geometry specification for the clearance ladder coupon."""
    stations = []
    for idx, xy_gap in enumerate(xy_steps_mm):
        z_gap = z_steps_mm[min(idx, len(z_steps_mm) - 1)]
        stations.append({
            "station_index": idx,
            "xy_clearance_mm": round(float(xy_gap), 2),
            "z_bridge_gap_mm": round(float(z_gap), 2),
            "bore_diameter_mm": round(pin_diameter_mm + 2.0 * float(xy_gap), 2),
            "pin_diameter_mm": round(pin_diameter_mm, 2),
            "link_wall_mm": round(link_wall_mm, 2),
            "block_height_mm": round(block_height_mm, 2),
        })
    return {
        "component_name": "Flexi_Clearance_Coupon",
        "station_count": len(stations),
        "stations": stations,
    }


def generate_clearance_coupon_in_fusion(
    design: Any,
    xy_steps_mm: Sequence[float] = DEFAULT_XY_STEPS_MM,
    z_steps_mm: Sequence[float] = DEFAULT_Z_STEPS_MM,
    pin_diameter_mm: float = 3.0,
    link_wall_mm: float = 2.0,
    block_height_mm: float = 8.0,
) -> Dict[str, Any]:
    """
    Create a parametric multi-station pin-and-shackle clearance ladder coupon
    inside a new isolated Fusion 360 component (`Flexi_Clearance_Coupon`).
    """
    import adsk.core
    import adsk.fusion

    spec = build_coupon_spec(
        xy_steps_mm=xy_steps_mm,
        z_steps_mm=z_steps_mm,
        pin_diameter_mm=pin_diameter_mm,
        link_wall_mm=link_wall_mm,
        block_height_mm=block_height_mm,
    )

    root = design.rootComponent
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = spec["component_name"]

    sketches = comp.sketches
    extrudes = comp.features.extrudeFeatures
    xy_plane = comp.xYConstructionPlane

    pitch_mm = 16.0
    block_len_mm = 12.0
    block_w_mm = 12.0

    for st in spec["stations"]:
        x0_mm = st["station_index"] * pitch_mm
        bore_r_mm = st["bore_diameter_mm"] / 2.0
        pin_r_mm = st["pin_diameter_mm"] / 2.0

        # 1. Outer shackle block with precision clearance bore
        sk_outer = sketches.add(xy_plane)
        sk_outer.sketchCurves.sketchLines.addTwoPointRectangle(
            adsk.core.Point3D.create(mm(x0_mm), mm(-block_w_mm / 2.0), 0.0),
            adsk.core.Point3D.create(mm(x0_mm + block_len_mm), mm(block_w_mm / 2.0), 0.0),
        )
        cx_mm = x0_mm + block_len_mm / 2.0
        sk_outer.sketchCurves.sketchCircles.addByCenterRadius(
            adsk.core.Point3D.create(mm(cx_mm), 0.0, 0.0),
            mm(bore_r_mm),
        )

        # Select the outer annular profile (largest area profile in sketch)
        outer_prof = max(
            list(sk_outer.profiles),
            key=lambda p: p.areaProperties().area,
        )
        ext_in = extrudes.createInput(
            outer_prof,
            adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
        )
        ext_in.setDistanceExtent(
            False,
            adsk.core.ValueInput.createByReal(mm(block_height_mm)),
        )
        ext_outer = extrudes.add(ext_in)
        ext_outer.bodies.item(0).name = f"coupon_block_xy{int(st['xy_clearance_mm'] * 100):02d}"

        # 2. Concentric free-spinning pin inside the bore
        sk_pin = sketches.add(xy_plane)
        sk_pin.sketchCurves.sketchCircles.addByCenterRadius(
            adsk.core.Point3D.create(mm(cx_mm), 0.0, 0.0),
            mm(pin_r_mm),
        )
        pin_in = extrudes.createInput(
            sk_pin.profiles.item(0),
            adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
        )
        pin_in.setDistanceExtent(
            False,
            adsk.core.ValueInput.createByReal(mm(block_height_mm - st["z_bridge_gap_mm"])),
        )
        ext_pin = extrudes.add(pin_in)
        ext_pin.bodies.item(0).name = f"coupon_pin_xy{int(st['xy_clearance_mm'] * 100):02d}"

    return spec
