# Fusion 360 Autonomous CAD Rules & Standards

These engineering rules govern autonomous AI agents creating and modifying 3D CAD models in Autodesk Fusion 360 via the Fusion 360 MCP server (`fusion-mcp`).

---

## 1. Unit Conversion Mandate (`cm` vs `mm`)
- **Internal Database Standard:** Autodesk Fusion 360's internal C++ core and Python API (`adsk.core.ValueInput.createByReal()`) strictly represent lengths in **centimeters (`cm`)**.
- **Millimeter Division:** All user specifications and mechanical standards are in millimeters (`mm`). Every millimeter value MUST be divided by `10.0` before passing into `createByReal`.
- **Mandatory Helper Function:** Define this helper at the top of every generated API script:
  ```python
  import adsk.core, adsk.fusion

  def mm(val):
      """Converts millimeters to Fusion 360 internal centimeters."""
      return adsk.core.ValueInput.createByReal(float(val) / 10.0)
  ```

---

## 2. Pre-Flight Canary Probe (Fail-Fast Rule)
Before running extensive mesh slicing, computer vision metrology, or constructing CAD models, verify that Autodesk Fusion 360 is open with an active document:
```python
def probe_fusion():
    import adsk.core, adsk.fusion
    app = adsk.core.Application.get()
    if not app:
        raise RuntimeError("Autodesk Fusion 360 is not running.")
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        raise RuntimeError("No active Fusion 360 design document is open.")
    return app, design
```
If the probe fails or times out, **STOP immediately**. Instruct the user to launch Fusion 360 and open a new or existing design document.

---

## 3. Parametric BRep Solid Mandate (No Mesh-to-BREP)
> [!IMPORTANT]
> **Strictly Forbidden:** Never use `bRepBodies.addByMesh` or Fusion's built-in "Convert Mesh to Solid". Converting mesh facets into BRep creates thousands of tiny planar triangular facets that freeze the viewport, cannot be filleted or chamfered, break CAM workflows, and destroy parametric history.
>
> **Mandatory:** Construct 100% native parametric solid bodies in the Fusion 360 timeline using sketches, construction planes, driving user parameters, extrusions, revolves, sweeps, and pattern features.

---

## 4. Component Occurrence Isolation & Hybrid Design Auto-Upgrade
Every distinct physical part or model must be contained in its own dedicated component occurrence:
```python
# Auto-upgrade Part Design documents to Hybrid Design before creating occurrences
if (
    hasattr(design, "designIntent")
    and hasattr(adsk.fusion, "DesignIntentTypes")
    and design.designIntent == adsk.fusion.DesignIntentTypes.PartDesignIntentType
):
    design.designIntent = adsk.fusion.DesignIntentTypes.HybridDesignIntentType

# Create dedicated component
root = design.rootComponent
transform = adsk.core.Matrix3D.create()
occ = root.occurrences.addNewComponent(transform)
comp = occ.component
comp.name = "Part_Name"
```
- **Never** leave bodies unparented on the root component.
- **Never** modify bodies belonging to a sibling model or component without explicit intent.
- When multiple bodies share one component (e.g., AMS multi-color parts), always assign `feat_in.participantBodies = [target_body]` on every `Cut`, `Join`, and `Intersect` feature to prevent cross-body leaks.

---

## 5. Visual Self-Verification Loop
Autonomous CAD cannot rely solely on script exit codes. Geometry can succeed programmatically while being physically inverted, intersecting, or misaligned.
- **Mandatory Action:** After running `execute_api_script` to create or modify geometry, ALWAYS call `get_screenshot`:
  ```json
  {
    "view": "iso-top-right",
    "width": 1024,
    "height": 1024
  }
  ```
- Inspect the resulting image with `read_file` to visually verify:
  1. No feature warnings or yellow/red timeline errors.
  2. Extrusions cut or joined in the expected direction (no inverted cuts).
  3. Mating parts fit with proper FDM clearances ($0.20 - 0.40\text{ mm}$).
  4. Pivot pins and linkage bars align with station holes.

---

## 6. High-Speed Kinematics & Animations
- Do **NOT** use timeline `MoveFeatures` for kinematic sweeps, exploded views, or multi-frame animations. Adding timeline move features bloats the history tree and slows down playback.
- **MANDATORY:** Directly manipulate the component's `Occurrence.transform` matrix:
  ```python
  matrix = occ.transform
  matrix.translation = adsk.core.Vector3D.create(mm(delta_x), mm(delta_y), mm(delta_z))
  occ.transform = matrix
  ```
- For rotational joints, apply Euler or Rodrigues rotation matrices directly to `occ.transform`.

---

## 7. Fastener Standardization & Captive Pockets
For 3D-printed assemblies and mechanical prototypes, standardize on standard metric hardware:
- **Default Screws:** DIN 7991 M3 Countersunk Socket Screws ($\varnothing 3.20\text{ mm}$ clearance bore, 90° conical head $\varnothing 6.20\text{ mm} \times 1.80\text{ mm}$).
- **Default Nuts:** DIN 934 M3 Hex Nuts (modeled across flats at **`5.70 mm`** with `+0.20 mm` FDM clearance over `5.50 mm` nominal, pocket depth **`2.50 mm`**).
- **Template Parking:** Master hardware templates must be parked far below the workspace floor (e.g., $Z = -500\text{ cm}$) so child occurrences stay visible in the assembly while templates stay hidden.

---

## 8. Non-Destructive Variant Management & User Polish Preservation
When exploring design options or alternative geometries:
- Model candidate variations in an isolated showroom or sibling component (e.g., `<Model>_V2` offset cleanly along `+X`).
- Hide rejected or superseded bodies using `body.isLightBulbOn = False`.
- **Never call `body.deleteMe()`** on features that might break downstream sketches or projections in the Fusion 360 timeline.
- **Preserve User Manual Polish:** If the user applied manual direct-edit polish features (e.g., `DeleteFace`, `OffsetFaces`, custom fillets) on V1, freeze V1 untouched and carry the exact polished solid into V2 via `TemporaryBRepManager.get().copy(body)` inside a clean `BaseFeature`.

---

## 8b. Geometry Kernel Guardrails (`setSymmetricExtent` & Constant-Section Lofts)
- **Full-Span Symmetric Extrude:** When calling `ExtrudeFeatureInput.setSymmetricExtent(dist, isFullLength=True)`, always pass the **full** span (`2 * half_width`), or explicitly pass `isFullLength=False` for a half-width.
- **No Multi-Station Lofts Over Straight Spans:** For long constant-section hulls, pontoons, or tubes with tapered ends, extrude the straight center barrel (`ExtrudeFeature`) and `Combine > Join` short 2-station lofted end cones to avoid cubic spline Runge oscillation ("peanut" bulging).


---

## 9. In-Place Editing Mandate (Ban on Nuke-and-Pave)
> [!IMPORTANT]
> **Strictly Forbidden:** Never wipe an existing model, component, or occurrences (`child.deleteMe()` or deleting all bodies) to apply a design edit. Rebuilding models from line 1 destroys the parametric timeline, breaks assembly joints, invalidates downstream projections, and introduces 100x execution latency.
>
> **Mandatory 4-Tier In-Place Editing Hierarchy:**
> 1. **Tier 1 (Parametric Tweak — < 50ms):** Modify driving user parameters (`design.userParameters.itemByName`) or feature dimensions (`extrude.extentOne.distance.expression`) in-place. Zero new timeline nodes.
> 2. **Tier 2 (Timeline Rollback Surgery — < 200ms):** Roll marker back to target feature (`timelineObject.rollTo(False)`), update sketch geometry or feature inputs, and advance marker to end (`design.timeline.moveToEnd()`).
> 3. **Tier 3 (Localized Downstream Append — < 300ms):** Query target body face spatially and append a single localized feature (pocket cut, hole, magnet pocket, chamfer) at the end of the timeline without re-running earlier steps.
> 4. **Tier 4 (Scoped Sub-Component Replacement):** If a part requires radical topological redesign, isolate cleanup strictly to that child occurrence. Never touch sibling components or parent assemblies.
>
> **Post-Edit Health Diagnostic:**
> Every edit script MUST query `timelineObject.healthState`. If any downstream feature turns yellow (`WarningFeatureHealthState`) or red (`ErrorFeatureHealthState`), immediately auto-revert the parameter and report diagnostics.

---

## 10. Model-Level ICM Context & Memory Discipline
Every discrete model directory must maintain persistent context to eliminate memory loss:
- **`CONTEXT.md`:** System intent, kinematic tree, and reference media index.
- **`SPEC.md`:** Physical bounding envelope, tolerances, and hardware BOM.
- **`DECISIONS.md`:** Architectural Decision Records (ADRs) logging clearance and mechanical trade-offs.
- **`TIMELINE.md`:** Chronological log of user prompts, targeted features, and health verification status.
- **`assets/references/`:** Safe harbor for all user-uploaded photos, diagrams, and reference 3MF files.
