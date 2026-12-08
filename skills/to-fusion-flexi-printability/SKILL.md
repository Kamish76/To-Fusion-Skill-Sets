---
name: to-fusion-flexi-printability
description: Audits articulated print-in-place Fusion 360 B-Rep assemblies to compute a 0-100 Flexi Printability Factor across per-segment bed contact area, tail knock-over stability, internal overhangs/bridges, joint clearances, Silk PLA Z-delamination risk, and keychain loop durability. Use before exporting any flexi STL, 3MF, or STEP for FDM 3D printing.
when_to_use: |
  - User asks to verify printability, check clearances, prevent fused joints, audit Silk PLA strength, or inspect tail-tip bed adhesion on an articulated Fusion 360 model
  - Automatically invoke after to-fusion-flexi-articulator and to-fusion-flexi-multicolor before final export
---

# To-Fusion Flexi Printability: Automated B-Rep Verification & $P_{\text{flexi}}$ Gate

Catches detached tail tips, fused clearances, unsupported internal islands, brittle Silk PLA pins, and weak keychain eyelets **inside Fusion 360 before export**.

Computes a quantitative **0–100 Flexi-Specific Printability Factor ($P_{\text{flexi}}$)** backed by **Hard-Fail Gates** that automatically block export whenever a physical FDM printing limit is breached:

$$P_{\text{flexi}} = 0.25\,S_{\text{adhesion}} + 0.25\,S_{\text{clearance}} + 0.20\,S_{\text{overhang}} + 0.20\,S_{\text{strength}} + 0.10\,S_{\text{hw/color}}$$

*(For single-color models without a keychain eyelet, $S_{\text{hw/color}}$ defaults to `100` so scores remain comparable across archetypes.)*

---

## Quantitative Verification Rubric & Hard-Fail Gates

Machine-readable thresholds live in [`references/flexi-scoring-rubric.json`](references/flexi-scoring-rubric.json) and [`references/material-presets.json`](references/material-presets.json).

| Pillar (Weight) | Automated Fusion B-Rep Audit | Pass / Warn Thresholds | Hard-Fail Gate (Auto-Block Export) |
| :--- | :--- | :--- | :--- |
| **Bed Adhesion & Knock-Over (25%)** | Coplanar bottom faces within `0.05 mm` of `Z_min` -> sum $A_{\text{bed}}$; slenderness $H/B_{\min}$; CoM inside base hull. | **Pass (90–100):** All $A_{\text{bed}} \ge 40\text{ mm}^2$ and $H/B_{\min} \le 2.0$. **Warn (−15 to −40):** `20–39 mm²` or `H/B_min 2.0–3.0` -> output `0.2 mm` mouse ears or outer-only brim (`0.12–0.20 mm` gap). | Any segment $A_{\text{bed}} < 20\text{ mm}^2$, OR $H/B_{\min} > 3.5$, OR CoM outside base convex hull. |
| **Clearance & Zero-Interference (25%)** | `design.analyzeInterference()`; `MeasureManager.measureMinimumDistance()` (`TemporaryBRepManager` sheets for parallel planar walls); inspect `Z_min` for `0.5 mm x 45°` chamfers. | **Pass (90–100):** XY gap `>= 0.30 mm` (PLA) / `>= 0.35 mm` (PETG/Silk); Z bridge gap `>= 0.40 mm`; bottom chamfer present. **Warn (−20 to −30):** Missing bottom chamfer; XY gap `0.20–0.29 mm` (tuned printers only). | Any solid collision (`interferenceResults.count > 0`), OR XY gap `< 0.20 mm` (`< 0.25 mm` PETG/Silk), OR Z bridge gap `< 0.30 mm`. |
| **Internal Overhang & Bridge Audit (20%)** | Sample every `BRepFace` via `SurfaceEvaluator.getNormalsAtParameters()` + `getPointsAtParameters()`; compute $\phi = \arcsin(-n_z)$ above `Z_min`. | **Pass (90–100):** Internal overhangs `<= 45°`; ceiling bridge spans `<= 8–10 mm`. **Warn (−15 to −25):** Overhangs `45°–55°` or bridges `10–15 mm`. | Any unsupported downward horizontal island starting mid-air, OR unsupported internal bridge `> 20 mm`. |
| **Pin Shear & Silk PLA Delamination (20%)** | Inspect minimum link/pin cross-section, axis orientation vs. Z, link wall thickness, and filament Z-derating (`PLA+ ~1.0`, `PLA ~0.80`, `Silk PLA Z ~0.25–0.40`). | **Pass (90–100):** Pin `>= 2.5 mm` (mini `>= 2.2 mm` horizontal), link wall `>= 1.6 mm`, estimated double-shear `>= 80 N`. **Warn (−20 to −35):** Wall `1.2–1.5 mm`, or Silk PLA vertical pin `< 3.0 mm`. | Any structural link wall `< 1.0 mm`, OR Silk PLA vertical Z-pin `< 2.0 mm`. |
| **Keychain Loop & Multi-Color (10%)** | Audit eyelet bore, radial wall, base thickness, flat XY orientation; audit color inlay depth (`>= 0.60 mm`) and zero overlap. | **Pass (90–100):** Bore `4.0–6.0 mm`, wall `>= 2.5–3.0 mm`, base `>= 3.0 mm`, flat XY; inlays `0.60–0.80 mm`. **Warn (−15 to −25):** Bore `3.0–3.9 mm` or inlays `< 0.60 mm`. | Eyelet radial wall `< 1.8 mm`, eyelet printed upright (Z tension), OR overlapping multi-color volumes. |

### Scoring Verdicts
- **`85–100` (Zero Hard-Fails) = `PRINT-READY`** — Proceed to unified STEP/3MF export.
- **`65–84` (Zero Hard-Fails) = `PRINTABLE WITH TUNING`** — Emit targeted slicer fixes (mouse ears, elephant-foot compensation, slowed bridge speeds).
- **`< 65` OR Any Hard-Fail = `REDESIGN REQUIRED`** — Block export and return exact failing segments and parameter adjustments.

---

## Workflow

1. **Run Fusion B-Rep Audit:** Execute `audit_flexi_assembly(design, material=...)` in [`scripts/audit_flexi_printability.py`](scripts/audit_flexi_printability.py).
   - For bounded wall-thickness checks between parallel planar faces on the *same* body, always use `measure_bounded_wall_mm(app, face1, face2)` (copies faces via `TemporaryBRepManager` so Fusion measures bounded geometry instead of infinite planes).
2. **Compute $P_{\text{flexi}}$ Score & Verdict:** Pass the audit metrics into `compute_p_flexi_score(...)`.
3. **Inspect Visual Proof:** Capture `bottom` and `iso-top-right` screenshots via `get_screenshot` to visually confirm tail footprints and chamfer relief.
4. **Physical Calibration (New Filament / Printer Hardware):** Run [`scripts/generate_flexi_clearance_coupon.py`](scripts/generate_flexi_clearance_coupon.py) to generate a 2-segment clearance ladder coupon testing XY gaps (`0.20, 0.25, 0.30, 0.35, 0.40 mm`) and Z bridge gaps (`0.35, 0.40, 0.45 mm`).

---

## Mandatory Print-in-Place Slicer Hygiene Handoff
Always include this slicer checklist alongside every `PRINT-READY` or `PRINTABLE WITH TUNING` export:
- **Supports:** `OFF` (all internal cavities are self-supporting `<= 45°` or bridged `<= 10 mm`).
- **Detect Thin Walls:** `OFF`; **Wall Generator:** `Arachne`; **Wall Loops:** `3–4 perimeters`.
- **Seam Position:** `Aligned` or `Rear` (never `Random` inside joint clearances).
- **Elephant Foot Compensation:** `0.10–0.20 mm` (pairs with CAD `0.5 mm x 45°` bottom chamfer).
- **Bridge Flow Ratio:** `0.95` (`95%`) with max bridge cooling fan.
- **Bed Adhesion:** `Outer brim only` with `0.12–0.20 mm` brim-object gap, or localized `0.2 mm` sacrificial mouse-ear discs on narrow tail tips (never internal brims).
- **Break-Free Procedure:** Let the build plate and print **cool completely to room temperature** before gently rocking each joint free.

---

## Offloaded References & Scripts
- [`references/flexi-scoring-rubric.json`](references/flexi-scoring-rubric.json) — Weights, pillar thresholds, deductions, and hard-fail gate definitions.
- [`references/material-presets.json`](references/material-presets.json) — Filament tolerances, Z-derating factors, and print parameter presets.
- [`scripts/audit_flexi_printability.py`](scripts/audit_flexi_printability.py) — Fusion B-Rep audit + `TemporaryBRepManager` bounded wall helper + pure-Python `compute_p_flexi_score()`.
- [`scripts/generate_flexi_clearance_coupon.py`](scripts/generate_flexi_clearance_coupon.py) — Parametric 2-segment clearance ladder coupon generator for Fusion 360.
