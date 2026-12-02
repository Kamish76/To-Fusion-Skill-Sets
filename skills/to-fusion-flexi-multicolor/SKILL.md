---
name: to-fusion-flexi-multicolor
description: Splits articulated Fusion 360 flexi bodies into zero-overlap multi-color regions (flush eyes, paw pads, gills, hats, alternating tail petals) and exports unified multi-body STEP or 3MF files for Bambu Studio, OrcaSlicer, and PrusaSlicer AMS/MMU printing. Use when preparing multi-color flexis or optimizing AMS purge waste and color bleed-through.
when_to_use: |
  - User asks to add multi-color eyes, belly patches, gills, hats, or alternating petal colors to a Fusion 360 flexi model
  - User asks how to export multi-body 3MF or STEP files from Fusion 360 to Bambu Studio, OrcaSlicer, or PrusaSlicer without losing elevation or color assignments
---

# To-Fusion Flexi Multi-Color: Zero-Overlap AMS/MMU Inlays & Unified Export

Prepares articulated Fusion 360 flexi assemblies for clean, fast multi-color printing on single-nozzle AMS/MMU systems (Bambu Lab AMS, Prusa MMU, BoxTurtle) by modeling color zones as **discrete, zero-overlap CAD bodies** rather than relying on slicer mesh brush painting.

---

## Strict Engineering Mandates

1. **Work in an Isolated Component:** Never split color bodies inside an unprotected master component. Work inside the isolated `<Model>_Flexi_WIP` component created via `to-fusion-inspect`.
2. **0.60–0.80 mm Flush Inlay Depth (3–4 Layers):** Single-layer inlays (`0.20 mm`) let dark backing filaments bleed through white or pastel shells. Extrude flush eyes, paw pads, belly patches, and nose accents `0.60–0.80 mm` deep into the host segment, then run `Combine > Cut` (`isKeepToolBodies = True`).
3. **Zero Volumetric Overlap Gate:** Before exporting, run `verify_zero_color_overlap()` (`design.analyzeInterference()`). Any volumetric overlap between color bodies causes unpredictable color blotches along boundaries in Bambu Studio and OrcaSlicer.
4. **Never Export Separate STLs:** Individual STLs strip shared origin metadata, causing elevated eyes, gills, or hat accents to drop onto the build plate. Always export one unified **multi-body STEP** (preferred for curved chibi heads — preserves NURBS surfaces & body names) or one unified **high-refinement 3MF** via `ExportManager`.
5. **Descriptive Color-Suffixed Naming:** Name every body inside the unified parent component with a consistent `<segment>_<feature>_<color>` convention (e.g., `seg01_torso_white`, `head_eyeL_black`, `tail02_petal_pink`) for one-click AMS slot mapping.

---

## Phased Workflow

```mermaid
flowchart TD
    M1["Phase 1: Plan Color Zones & Purge Minimization"] --> M2["Phase 2: Flush Inlay Cut + Keep (0.60-0.80 mm)"]
    M2 --> M3["Phase 3: Zero-Overlap Interference & Naming Audit"]
    M3 --> M4["Phase 4: Unified Multi-Body STEP & 3MF Export"]
    M4 --> P["Handoff -> to-fusion-flexi-printability"]
```

### Phase 1: Plan Color Zones & AMS Purge Minimization
Before creating inlay geometry, review [`references/ams-inlay-and-purge-rules.md`](references/ams-inlay-and-purge-rules.md) and confirm with the user:
- Can any color transitions be aligned to **horizontal Z planes** (e.g., hat brims, ventral belly plates) or assigned to **whole discrete segments** (e.g., alternating pink and white tail petals) to eliminate per-layer filament swaps?
- Which features require flush surface inlays (eyes, nose, paw pads, cheek blush) at `0.60–0.80 mm` depth?

### Phase 2: Flush Inlay Boolean Cut + Keep
Use `apply_flush_color_inlay(comp, host_body, inlay_body)` in [`scripts/export_multicolor_assembly.py`](scripts/export_multicolor_assembly.py):
- Cuts the inlay volume out of the host segment while keeping `inlay_body` intact (`isKeepToolBodies = True`) inside the same parent component.
- Verify via `get_screenshot` (`iso-top-right` and close-up on eyes/paws) that inlays sit flush with the outer contour.

### Phase 3: Zero-Overlap Interference & Naming Audit
1. Run `verify_zero_color_overlap(design, comp)` — must return `interference_count == 0`.
2. Run `validate_color_body_names(body_names)` — confirms every body carries a clear color suffix (`_white`, `_black`, `_pink`, etc.) for instant AMS slot assignment.

### Phase 4: Unified Multi-Body STEP & 3MF Export
1. Run `to-fusion-flexi-printability` first (mandatory pre-export gate).
2. Once `PRINT-READY`, run `export_unified_multicolor(design, comp, output_dir, base_name, formats=("step", "3mf"))`:
   - **STEP (`.step`):** Default for Bambu Studio & OrcaSlicer on smooth organic chibi heads (zero mesh faceting + preserved body names).
   - **3MF (`.3mf`):** High-refinement watertight print container for distribution (MakerWorld, Printables, Thangs).
3. Include the AMS slicer handoff notes from [`references/ams-inlay-and-purge-rules.md`](references/ams-inlay-and-purge-rules.md) (asymmetric flushing volumes, prime tower `>= 35 mm`, `Flush into infill` OFF on light shells, print light colors first on Layer 1).

---

## Offloaded References & Scripts
- [`references/ams-inlay-and-purge-rules.md`](references/ams-inlay-and-purge-rules.md) — Flush inlay depth, AMS asymmetric flushing volumes, purge minimization, and STEP vs. 3MF selection guide.
- [`scripts/export_multicolor_assembly.py`](scripts/export_multicolor_assembly.py) — Flush inlay cut+keep helper, zero-overlap interference verifier, naming validator, and unified STEP/3MF `ExportManager` automation.
