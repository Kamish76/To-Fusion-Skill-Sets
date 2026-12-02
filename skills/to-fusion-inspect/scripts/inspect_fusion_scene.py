#!/usr/bin/env python3
"""
inspect_fusion_scene.py - Strictly Read-Only Autodesk Fusion 360 Scene Census.

Inventories components, occurrences, B-Rep bodies (dimensions in mm, volume,
face counts, Z_min), mesh bodies (triangle counts), Form/T-Spline features,
user parameters, and timeline health WITHOUT mutating the active document.

Pure-Python risk analysis (`summarize_scene_report`) can be imported and tested
outside Fusion 360 without `adsk` installed.
"""

from __future__ import annotations

from typing import Any, Dict, List


def _bbox_mm(bb: Any) -> Dict[str, float]:
    """Convert a Fusion BoundingBox3D (cm) to mm dimensions and bounds."""
    min_p = bb.minPoint
    max_p = bb.maxPoint
    return {
        "min_x_mm": round(min_p.x * 10.0, 2),
        "min_y_mm": round(min_p.y * 10.0, 2),
        "min_z_mm": round(min_p.z * 10.0, 2),
        "max_x_mm": round(max_p.x * 10.0, 2),
        "max_y_mm": round(max_p.y * 10.0, 2),
        "max_z_mm": round(max_p.z * 10.0, 2),
        "length_x_mm": round((max_p.x - min_p.x) * 10.0, 2),
        "width_y_mm": round((max_p.y - min_p.y) * 10.0, 2),
        "height_z_mm": round((max_p.z - min_p.z) * 10.0, 2),
    }


def _collect_component_inventory(comp: Any, occ_path: str) -> Dict[str, Any]:
    """Read-only inventory of bodies and features inside a single Fusion Component."""
    brep_bodies: List[Dict[str, Any]] = []
    for body in comp.bRepBodies:
        bb = _bbox_mm(body.boundingBox)
        vol_mm3 = round(body.volume * 1000.0, 2) if body.isSolid else 0.0
        brep_bodies.append({
            "name": body.name,
            "is_visible": bool(body.isLightBulbOn),
            "is_solid": bool(body.isSolid),
            "face_count": int(body.faces.count),
            "volume_mm3": vol_mm3,
            "bbox": bb,
        })

    mesh_bodies: List[Dict[str, Any]] = []
    for mesh in comp.meshBodies:
        tri_count = 0
        try:
            tri_count = int(mesh.mesh.triangleCount)
        except Exception:
            tri_count = -1
        mesh_bodies.append({
            "name": mesh.name,
            "is_visible": bool(mesh.isLightBulbOn),
            "triangle_count": tri_count,
        })

    form_feature_count = 0
    try:
        form_feature_count = int(comp.features.formFeatures.count)
    except Exception:
        form_feature_count = 0

    return {
        "component_name": comp.name,
        "occurrence_path": occ_path,
        "brep_bodies": brep_bodies,
        "mesh_bodies": mesh_bodies,
        "form_feature_count": form_feature_count,
    }


def inspect_active_document() -> Dict[str, Any]:
    """
    Execute a strictly read-only census of the currently active Fusion 360 document.
    Raises RuntimeError if Fusion 360 is not running or no design is open.
    """
    import adsk.core
    import adsk.fusion

    app = adsk.core.Application.get()
    if not app:
        raise RuntimeError("Autodesk Fusion 360 is not running.")

    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        raise RuntimeError("No active Fusion 360 design document is open.")

    root = design.rootComponent
    components: List[Dict[str, Any]] = [_collect_component_inventory(root, "ROOT")]

    for occ in root.allOccurrences:
        components.append(_collect_component_inventory(occ.component, occ.fullPathName))

    user_params: List[Dict[str, Any]] = []
    for param in design.userParameters:
        user_params.append({
            "name": param.name,
            "expression": param.expression,
            "unit": param.unit,
            "value_cm": round(float(param.value), 4),
        })

    timeline_warnings = 0
    timeline_errors = 0
    timeline_suppressed = 0
    timeline_count = 0
    if design.designType == adsk.fusion.DesignTypes.ParametricDesignType:
        tl = design.timeline
        timeline_count = int(tl.count)
        for i in range(timeline_count):
            item = tl.item(i)
            if item.isSuppressed:
                timeline_suppressed += 1
            if item.healthState == adsk.fusion.FeatureHealthStates.WarningFeatureHealthState:
                timeline_warnings += 1
            elif item.healthState == adsk.fusion.FeatureHealthStates.ErrorFeatureHealthState:
                timeline_errors += 1

    report = {
        "document_name": app.activeDocument.name if app.activeDocument else "Untitled",
        "design_type": (
            "parametric"
            if design.designType == adsk.fusion.DesignTypes.ParametricDesignType
            else "direct"
        ),
        "default_units": design.unitsManager.defaultLengthUnits,
        "components": components,
        "user_parameters": user_params,
        "timeline": {
            "count": timeline_count,
            "warnings": timeline_warnings,
            "errors": timeline_errors,
            "suppressed": timeline_suppressed,
        },
    }
    report["risk_summary"] = summarize_scene_report(report)
    return report


def summarize_scene_report(report: Dict[str, Any]) -> Dict[str, Any]:
    """
    Pure-Python risk & readiness analyzer for a Fusion 360 scene census.

    Flags:
    - Loose B-Rep bodies sitting directly on ROOT (violates component isolation)
    - Open surface bodies (is_solid == False) that cannot undergo boolean cuts
    - High-poly meshes (> 10,000 warning, > 50,000 block per Autodesk guidance)
    - Existing timeline warnings or errors
    - Direct modeling mode (no parametric timeline)
    """
    warnings: List[str] = []
    blockers: List[str] = []
    solid_count = 0
    surface_count = 0
    mesh_count = 0

    if report.get("design_type") == "direct":
        warnings.append(
            "Document is in Direct Modeling mode (no parametric timeline). "
            "Enable Design History before building parametric features."
        )

    tl = report.get("timeline", {})
    if tl.get("errors", 0) > 0:
        blockers.append(
            f"Timeline has {tl['errors']} error(s). Resolve or isolate into a clean "
            "working copy before running boolean operations."
        )
    if tl.get("warnings", 0) > 0:
        warnings.append(f"Timeline has {tl['warnings']} warning(s).")

    for comp in report.get("components", []):
        occ_path = comp.get("occurrence_path", "")
        breps = comp.get("brep_bodies", [])
        meshes = comp.get("mesh_bodies", [])

        if occ_path == "ROOT" and breps:
            warnings.append(
                f"{len(breps)} loose B-Rep body(ies) found directly in ROOT. "
                "Clone into a dedicated component occurrence before modifying."
            )

        for body in breps:
            if body.get("is_solid"):
                solid_count += 1
            else:
                surface_count += 1
                warnings.append(
                    f"Body '{body.get('name')}' in '{occ_path}' is an open surface "
                    "(not a watertight solid) and will fail boolean Combine cuts."
                )

        for mesh in meshes:
            mesh_count += 1
            tris = int(mesh.get("triangle_count", 0))
            if tris > 50000:
                blockers.append(
                    f"Mesh '{mesh.get('name')}' has {tris:,} triangles (> 50,000). "
                    "Do NOT run direct Mesh-to-BRep conversion; quad-remesh externally "
                    "or remodel parametrically."
                )
            elif tris > 10000:
                warnings.append(
                    f"Mesh '{mesh.get('name')}' has {tris:,} triangles (> 10,000 ceiling). "
                    "Prefer Quad Mesh -> T-Spline -> B-Rep or reduce below 10k faces."
                )

    if solid_count == 0 and mesh_count == 0:
        warnings.append("No solid or mesh bodies found in active document.")

    return {
        "solid_body_count": solid_count,
        "surface_body_count": surface_count,
        "mesh_body_count": mesh_count,
        "safe_to_clone_solid": solid_count > 0 and len(blockers) == 0,
        "warnings": warnings,
        "blockers": blockers,
    }
