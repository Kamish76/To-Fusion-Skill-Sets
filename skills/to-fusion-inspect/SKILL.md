---
name: to-fusion-inspect
description: Performs a strictly read-only inspection of the currently open Autodesk Fusion 360 document (components, B-Rep solids, bounding boxes, volumes, mesh triangle counts, T-Splines, user parameters, timeline health, and multi-view screenshots) and creates isolated non-destructive working-copy components before any modification. Use anytime before editing, articulating, or modifying an existing Fusion 360 model.
when_to_use: |
  - User asks to inspect, analyze, or check what is currently open in Fusion 360 before making changes
  - Starting a conversion or modification workflow (e.g., turning a normal model into a print-in-place flexi)
  - Need to clone a master component or body into an isolated working sandbox so the original model stays untouched
---

# To-Fusion Inspect: Read-Only Scene Census & Non-Destructive Working Sandbox

Use this skill **before touching or modifying any existing Autodesk Fusion 360 design**. It enforces two ironclad safety guarantees:
1. **Read-Only First:** Analyze the active document's geometry, units, parameters, timeline health, and visual state with **zero mutations**.
2. **Never Corrupt the Master Model:** Whenever modifications are requested (articulating into a flexi, adding cutouts, testing variants), clone the target solid body(ies) into a brand-new isolated top-level component occurrence (`<SourceName>_WIP` or `<SourceName>_Flexi_WIP`), hide the original master component untouched, and work strictly inside the clone.

---

## Strict Engineering Mandates

1. **Pre-Flight Canary Probe:** Always verify `adsk.core.Application.get()` and `adsk.fusion.Design.cast(app.activeProduct)` before querying geometry. If Fusion 360 is closed or no design is active, STOP and inform the user.
2. **Zero Mutations During Inspection:** `inspect_fusion_scene.py` MUST NOT create, rename, move, hide, or delete any entity.
3. **One Atomic Operation per MCP Call:** When executing through `fusion-mcp`, run the read-only census in one call, capture screenshots in separate calls, and run sandbox cloning only *after* the user confirms the plan.
4. **Centimeter-to-Millimeter Reporting:** Fusion's internal core uses centimeters (`1.0 cm = 10.0 mm`). Always report dimensions in `mm`, areas in `mm²`, and volumes in `mm³` (and `cm³`).
5. **No Blind Mesh-to-BRep Conversion:** Flag any mesh body with `> 10,000` triangles (`WARN`) or `> 50,000` triangles (`BLOCK`) immediately during inspection so the user can decide whether to quad-remesh or remodel parametrically.

---

## Workflow

```mermaid
flowchart TD
    A["Phase 0: Read-Only Scene Census"] --> B["Phase 1: Multi-View Visual Capture"]
    B --> C["Phase 2: Risk Summary & User Decision Brief"]
    C -->|User Confirms Target & Plan| D["Phase 3: Non-Destructive Working Copy Clone"]
    D --> E["Handoff Isolated Component to Downstream Skill"]
```

### Phase 0: Read-Only Scene Census (`scripts/inspect_fusion_scene.py`)
Run `inspect_active_document()` via `fusion-mcp` `execute_api_script`:
- Inventories every `Occurrence` and `Component` (plus loose bodies on `rootComponent`).
- Extracts per-body metrics for all `BRepBody` items: visibility, `isSolid`, bounding box (`L x W x H` in mm), `Z_min` (mm), face count, and volume (`mm³`).
- Extracts all `MeshBody` items with triangle counts and flags meshes exceeding Autodesk's `10,000`-triangle ceiling.
- Detects Form / T-Spline features, active `userParameters`, and timeline health (`hasError`, `hasWarning`, suppressed count).
- Runs `summarize_scene_report(report)` to highlight risks before planning:
  - Loose solid bodies unparented in `rootComponent`
  - High-poly meshes (`> 10,000` or `> 50,000` triangles)
  - Existing timeline warnings or errors
  - Open surface bodies (`isSolid == False`) that will break boolean cuts

### Phase 1: Multi-View Visual Capture
After the census returns, capture at least two viewport screenshots via `fusion-mcp` `get_screenshot` (and inspect them with `read_file`):
1. `iso-top-right` (`1024x1024`) — overall silhouette, orientation, and component layout.
2. `bottom` or `front` (`1024x1024`) — bed-contact flatness, overhangs, and taper profile.

### Phase 2: Report Findings & Confirm Target Before Touching Geometry
Present a concise **Scene Inspection Brief** to the user:
- Active document name, unit system, and timeline health.
- Candidate solid bodies/components with exact `L x W x H mm` dimensions and `Z_min`.
- Any flagged risks (mesh bodies, loose root bodies, non-solid surfaces, timeline warnings).
- Proposed name for the isolated working-copy component (e.g., `Axolotl_Flexi_WIP`).

### Phase 3: Non-Destructive Working Copy Clone (`scripts/create_safe_working_copy.py`)
Once the user approves which body(ies) to modify:
1. Run `create_safe_working_copy(design, source_body_names, target_component_name, hide_source=True)`.
2. The helper automatically upgrades `PartDesignIntentType` documents to `HybridDesignIntentType` (so multi-component isolation succeeds), creates a brand-new top-level occurrence via `root.occurrences.addNewComponent(Matrix3D.create())`, copies each target solid B-Rep body into the new component (using `TemporaryBRepManager` into an isolated `BaseFeature`), hides the untouched source component/body, and asserts that:
   - The new working component contains the exact expected solid body count.
   - Bounding box dimensions match the source within `0.01 mm`.
   - The original source component was **not** modified or deleted.
3. Capture one confirmation `get_screenshot` (`iso-top-right`) showing only the new working copy active, then hand off to downstream skills (`to-fusion-flexi-articulator`, `to-fusion-flexi-multicolor`, `text-to-fusion`, etc.).

---

## Companion Scripts
- [`scripts/inspect_fusion_scene.py`](scripts/inspect_fusion_scene.py) — Read-only Fusion 360 document census + offline-testable `summarize_scene_report()`.
- [`scripts/create_safe_working_copy.py`](scripts/create_safe_working_copy.py) — Non-destructive component isolation & B-Rep body cloner.
