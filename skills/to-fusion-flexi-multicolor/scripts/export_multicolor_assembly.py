#!/usr/bin/env python3
"""
export_multicolor_assembly.py - Zero-Overlap Multi-Color Inlay & Unified STEP/3MF Export.

Provides pure-Python naming validation (`validate_color_body_names`) for offline
testing alongside Autodesk Fusion 360 API helpers for flush inlay boolean cuts,
zero-overlap interference verification, and unified multi-body STEP/3MF export.
"""

from __future__ import annotations

import os
import re
from typing import Any, Dict, List, Sequence, Tuple


COLOR_SUFFIX_PATTERN = re.compile(r"^[a-zA-Z0-9]+(?:_[a-zA-Z0-9]+)+$")


def validate_color_body_names(body_names: Sequence[str]) -> Dict[str, Any]:
    """
    Validate that all multi-color body names follow `<zone>_<feature>_<color>`
    (at least one underscore-delimited color suffix) and summarize detected color groups.
    """
    invalid: List[str] = []
    color_groups: Dict[str, List[str]] = {}

    for name in body_names:
        if not COLOR_SUFFIX_PATTERN.match(name):
            invalid.append(name)
            continue
        color_tag = name.rsplit("_", 1)[-1].lower()
        color_groups.setdefault(color_tag, []).append(name)

    return {
        "valid": len(invalid) == 0 and len(body_names) > 0,
        "body_count": len(body_names),
        "invalid_names": invalid,
        "color_groups": color_groups,
        "unique_color_count": len(color_groups),
    }


def apply_flush_color_inlay(
    comp: Any,
    host_body: Any,
    inlay_body: Any,
) -> Any:
    """
    Cut `inlay_body` out of `host_body` with `isKeepToolBodies = True` so both
    bodies remain discrete, zero-overlap solids in the same parent component.
    """
    import adsk.core
    import adsk.fusion

    combine_feats = comp.features.combineFeatures
    tools = adsk.core.ObjectCollection.create()
    tools.add(inlay_body)
    c_in = combine_feats.createInput(host_body, tools)
    c_in.operation = adsk.fusion.FeatureOperations.CutFeatureOperation
    c_in.isKeepToolBodies = True
    return combine_feats.add(c_in)


def verify_zero_color_overlap(design: Any, comp: Any) -> Dict[str, Any]:
    """
    Run `design.analyzeInterference()` across all visible solid bodies in `comp`
    to guarantee zero volumetric overlap before AMS/MMU multi-color export.
    """
    import adsk.core

    bodies = [b for b in comp.bRepBodies if b.isLightBulbOn and b.isSolid]
    if len(bodies) < 2:
        return {
            "passed": True,
            "body_count": len(bodies),
            "interference_count": 0,
            "overlaps": [],
        }

    coll = adsk.core.ObjectCollection.create()
    for b in bodies:
        coll.add(b)

    inter_in = design.createInterferenceInput(coll)
    inter_res = design.analyzeInterference(inter_in)
    overlaps: List[Tuple[str, str, float]] = []
    for res in inter_res:
        vol_mm3 = round(res.interferenceBody.volume * 1000.0, 4) if res.interferenceBody else 0.0
        overlaps.append((res.entityOne.name, res.entityTwo.name, vol_mm3))

    return {
        "passed": len(overlaps) == 0,
        "body_count": len(bodies),
        "interference_count": len(overlaps),
        "overlaps": overlaps,
    }


def export_unified_multicolor(
    design: Any,
    comp: Any,
    output_dir: str,
    base_name: str,
    formats: Sequence[str] = ("step", "3mf"),
    enforce_zero_overlap: bool = True,
) -> Dict[str, Any]:
    """
    Export all bodies in `comp` as one unified multi-body STEP and/or 3MF file.
    Refuses to export separate STLs and optionally blocks export on color overlap.
    """
    if enforce_zero_overlap:
        audit = verify_zero_color_overlap(design, comp)
        if not audit["passed"]:
            raise RuntimeError(
                f"Multi-color export blocked: {audit['interference_count']} volumetric "
                f"overlap(s) detected: {audit['overlaps']}"
            )

    os.makedirs(output_dir, exist_ok=True)
    export_mgr = design.exportManager
    exported_files: List[str] = []

    for fmt in formats:
        fmt_lower = fmt.lower().strip(".")
        if fmt_lower == "stl":
            raise ValueError(
                "Separate STL export is forbidden for multi-color flexis. "
                "Use unified 'step' or '3mf'."
            )
        if fmt_lower in ("step", "stp"):
            out_path = os.path.join(output_dir, f"{base_name}.step")
            opts = export_mgr.createSTEPExportOptions(out_path, comp)
            export_mgr.execute(opts)
            exported_files.append(out_path)
        elif fmt_lower == "3mf":
            out_path = os.path.join(output_dir, f"{base_name}.3mf")
            opts = export_mgr.createC3MFExportOptions(comp, out_path)
            export_mgr.execute(opts)
            exported_files.append(out_path)
        else:
            raise ValueError(f"Unsupported multi-color export format: '{fmt}'")

    return {
        "component": comp.name,
        "exported_files": exported_files,
        "body_names": [b.name for b in comp.bRepBodies if b.isLightBulbOn and b.isSolid],
    }
