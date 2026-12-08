# AMS / MMU Multi-Color Inlay, Purge & Export Rules

## 1. Flush Inlay, Raised Typography & Zero-Overlap Topper Rules
- **Minimum Depth:** `0.60–0.80 mm` (3–4 layers at `0.20 mm` layer height).
  - *Why:* Single-layer (`0.20 mm`) or 2-layer (`0.40 mm`) inlays allow dark backing filaments (black/red/navy) to bleed visually through white or pastel shells.
- **0.4 mm Nozzle Minimum Stroke Floor:** Keep debossed/inlaid text strokes `>= 0.80 mm`, curved parametric ribbon/knot inlays `>= 1.40 mm`, and omit `< 0.40 mm` micro-graduations (unprintable on 0.4 mm FDM nozzles).
- **Boolean Method (Inlays & Embedded Toppers):** Extrude or loft the inlay, ribbon, star topper, or fused pom-pom solid into the host segment to `0.60–0.80 mm` depth (or full embed depth for toppers), then execute `Combine > Cut` with `isKeepToolBodies = True`. Both the host segment and accent remain discrete bodies in the **same parent component**.
- **Raised Multi-Color Plaque Typography:** Extrude letter/logo profiles upward from the base plate's top face using `NewBodyFeatureOperation` so the base plate and every letter import as discrete zero-overlap bodies for instant 1-click AMS slot assignment.
- **Zero-Overlap Requirement:** Always run `design.analyzeInterference()` across all visible bodies in the component. Any non-zero interference volume causes unpredictable color blotches in Bambu Studio and OrcaSlicer.

## 2. Minimizing AMS / MMU Purge Waste & Color Bleed
Single-nozzle multi-color changers purge on **every Z layer** containing multiple colors.

| Strategy | CAD / Slicer Action | Impact |
| :--- | :--- | :--- |
| **Horizontal Z-Plane Splits** | Align color boundaries along flat Z planes where aesthetically viable (e.g., hat brims, belly plates). | Collapses dozens of swaps into 1–2 layer changes. |
| **Structural Bridge Color-Lock Rule** | Place horizontal Z-plane color splits **strictly below or above** load-bearing bridges and joint anchor bars (e.g., split at `Z = 2.60 mm` below `Z = 2.65..5.45 mm` anchor bars). | Prevents weak filament-swap layer interfaces inside load-bearing horizontal bridges or hinge pins. |
| **Whole-Segment Color Alternation** | Assign alternating colors to discrete tail segments (e.g., pink / white chibi fox tail petals) rather than painting stripes across every segment. | Clean edges with fewer per-layer transitions on isolated zones. |
| **Asymmetric Flushing Volumes** | Set **700+ mm³** for hard dark-to-light transitions (`red -> white`, `black -> white/natural`) vs. **100–300 mm³** for easy transitions (`white -> black`). | Eliminates grey/pink tinting on white shells without wasting filament on easy swaps. |
| **Disable "Flush into Infill" on Light Shells** | Keep `Flush into objects' infill` **OFF** whenever outer walls are white, cream, or pastel. | Prevents dark purge material from shadowing through light shells. |
| **Prime Tower Width** | Keep prime tower width `>= 35 mm`. | Stabilizes nozzle pressure after filament swaps so small eyes/paws don't under-extrude. |
| **Layer-1 Color Order** | Print **light colors first** on Layer 1 (e.g., white paws/belly before black paw pads). | Stops dark stray wisps or drags from marking white first-layer surfaces. |

## 3. Unified Multi-Body Export: STEP vs. 3MF vs. STL

| Format | Fusion API Method | When to Use | Verdict |
| :--- | :--- | :--- | :--- |
| **Unified Multi-Body STEP (`.step`)** | `exportMgr.createSTEPExportOptions(filepath, comp)` | **Preferred for Bambu Studio & OrcaSlicer** on smooth curved chibi heads, axolotls, and organic shells. Preserves exact NURBS geometry (no mesh faceting) and retains body names for one-click AMS slot mapping. | **RECOMMENDED** |
| **Unified Multi-Body 3MF (`.3mf`)** | `exportMgr.createC3MFExportOptions(comp, filepath)` | Best for distributing watertight, unit-locked print containers (MakerWorld, Printables, Thangs) with preserved body hierarchy. | **RECOMMENDED FOR DISTRIBUTION** |
| **Separate STLs (`.stl`)** | *(Do not use for multi-color)* | Strips shared origin metadata; elevated eyes, gills, and hat accents drop onto the build plate in slicers. | **FORBIDDEN** |

## 4. Naming Convention for One-Click AMS Mapping
Name every solid body inside the unified parent component with `<zone>_<feature>_<color>`:
- `head_shell_pastelpink`
- `head_eyeL_black`, `head_eyeR_black`
- `head_gillL_magenta`, `head_gillR_magenta`
- `seg01_torso_pastelpink`
- `tail01_petal_white`, `tail02_petal_pink`
