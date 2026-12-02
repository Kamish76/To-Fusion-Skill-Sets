#!/usr/bin/env python3
"""
create_safe_working_copy.py - Non-Destructive Fusion 360 Sandbox Cloner.

Clones selected solid B-Rep body(ies) into a brand-new isolated top-level
component occurrence so downstream edits (flexi articulation, color inlays,
boolean cuts) NEVER mutate or corrupt the user's original master component.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def _find_matching_bodies(design: Any, source_body_names: Optional[List[str]]) -> List[Any]:
    """Locate visible solid B-Rep bodies matching the requested names (or all visible solids)."""
    root = design.rootComponent
    candidates: List[Any] = []

    def _scan_comp(comp: Any) -> None:
        for body in comp.bRepBodies:
            if not body.isSolid:
                continue
            if source_body_names is None:
                if body.isLightBulbOn:
                    candidates.append(body)
            elif body.name in source_body_names:
                candidates.append(body)

    _scan_comp(root)
    for occ in root.allOccurrences:
        _scan_comp(occ.component)
    return candidates


def _dims_mm(body: Any) -> Dict[str, float]:
    bb = body.boundingBox
    return {
        "length_x_mm": round((bb.maxPoint.x - bb.minPoint.x) * 10.0, 2),
        "width_y_mm": round((bb.maxPoint.y - bb.minPoint.y) * 10.0, 2),
        "height_z_mm": round((bb.maxPoint.z - bb.minPoint.z) * 10.0, 2),
    }


def create_safe_working_copy(
    design: Any,
    target_component_name: str = "Model_Flexi_WIP",
    source_body_names: Optional[List[str]] = None,
    hide_source: bool = True,
) -> Dict[str, Any]:
    """
    Create an isolated top-level component occurrence containing independent solid
    B-Rep copies of the requested source bodies, leaving the master bodies untouched.

    Uses `TemporaryBRepManager.copy()` inserted into a `BaseFeature` inside the new
    component so the clone is 100% decoupled from the master component's timeline
    and never mutates parent occurrences.
    """
    import adsk.core
    import adsk.fusion

    root = design.rootComponent
    source_bodies = _find_matching_bodies(design, source_body_names)
    if not source_bodies:
        raise ValueError(
            "No matching solid B-Rep bodies found to clone. "
            "Run inspect_fusion_scene.py first to verify exact body names."
        )

    source_snapshots = [
        {"name": b.name, "parent": b.parentComponent.name, "dims_mm": _dims_mm(b)}
        for b in source_bodies
    ]

    # 1. Auto-upgrade Part Design documents to Hybrid Design so multi-component isolation succeeds
    switched_to_hybrid = False
    if (
        hasattr(design, "designIntent")
        and hasattr(adsk.fusion, "DesignIntentTypes")
        and design.designIntent == adsk.fusion.DesignIntentTypes.PartDesignIntentType
    ):
        design.designIntent = adsk.fusion.DesignIntentTypes.HybridDesignIntentType
        switched_to_hybrid = True

    # 2. Create brand-new isolated top-level occurrence
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    target_comp = occ.component
    target_comp.name = target_component_name

    # 2. Copy solid B-Rep bodies via TemporaryBRepManager into an isolated BaseFeature
    tmp_mgr = adsk.fusion.TemporaryBRepManager.get()
    base_feat = target_comp.features.baseFeatures.add()
    base_feat.startEdit()
    cloned_names: List[str] = []
    try:
        for src in source_bodies:
            tmp_copy = tmp_mgr.copy(src)
            new_body = target_comp.bRepBodies.add(tmp_copy, base_feat)
            new_body.name = f"{src.name}_WIP"
            cloned_names.append(new_body.name)
    finally:
        base_feat.finishEdit()

    # 3. Hide original source bodies so only the isolated sandbox is visible
    if hide_source:
        for src in source_bodies:
            src.isLightBulbOn = False

    # 4. Verify body count & bounding box parity
    cloned_bodies = list(target_comp.bRepBodies)
    parity_ok = len(cloned_bodies) == len(source_bodies)
    parity_checks: List[Dict[str, Any]] = []
    for src_snap, clone_body in zip(source_snapshots, cloned_bodies):
        c_dims = _dims_mm(clone_body)
        delta = max(
            abs(src_snap["dims_mm"]["length_x_mm"] - c_dims["length_x_mm"]),
            abs(src_snap["dims_mm"]["width_y_mm"] - c_dims["width_y_mm"]),
            abs(src_snap["dims_mm"]["height_z_mm"] - c_dims["height_z_mm"]),
        )
        if delta > 0.05:
            parity_ok = False
        parity_checks.append({
            "source_name": src_snap["name"],
            "clone_name": clone_body.name,
            "max_bbox_delta_mm": round(delta, 3),
        })

    return {
        "working_component": target_comp.name,
        "cloned_body_count": len(cloned_bodies),
        "cloned_bodies": cloned_names,
        "source_hidden": hide_source,
        "switched_to_hybrid_design": switched_to_hybrid,
        "parity_ok": parity_ok,
        "parity_checks": parity_checks,
    }
