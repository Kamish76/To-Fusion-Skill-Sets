---
name: to-fusion-flexi-articulator
description: Designs and converts solid, T-Spline Form, or preprocessed models in Autodesk Fusion 360 into articulated print-in-place flexi and wiggler 3D prints (snakes, axolotls, dragons, kawaii chibi animal keychains with petal/fur tails). Enforces a mandatory Pre-CAD Decision Gate and non-destructive sandbox cloning before cutting geometry. Use when the user asks to articulate a model, add flexi joints, build boolean joint cutters, slice a flat belly, or scale a flexi into a mini keychain.
when_to_use: |
  - User asks to make a print-in-place flexi, wiggler, articulated snake, dragon, axolotl, or chibi animal keychain in Fusion 360
  - User wants to convert an existing solid or organic model in Fusion 360 into an articulated print-in-place toy
  - User requests chain-link, Flexi-Rex shackle, floating hidden links, 2-axis universal links, ball-in-socket joints, V-cut segmentation, or overlapping petal tails
  - Do NOT use for elastic living hinges or static mechanical enclosures
---

# To-Fusion Flexi Articulator: Print-in-Place Joint & Spine Pipeline

Designs new articulated print-in-place Flexi/Wiggler models or converts existing Fusion 360 solid/T-Spline models into fluid, support-free articulated prints using a **Parametric Boolean Cutter Architecture**.

Unlike elastic compliant mechanisms, print-in-place flexis achieve slithering, side-to-side wiggling, and gravity drape via discrete rigid segments linked by engineered air gaps.

---

## Strict Engineering Mandates

1. **Inspect & Protect Before Touching CAD:** If converting an existing Fusion 360 model, ALWAYS run `to-fusion-inspect` first (read-only scene census + multi-view screenshots) and clone target bodies into an isolated `<Model>_Flexi_WIP` component. **Never mutate the master component in place.**
2. **Mandatory Pre-CAD Decision Gate:** Do NOT run any Fusion geometry mutations until you have communicated the Pre-CAD Design Brief (Phase 1) and received user sign-off on scale, filament, joint mechanisms, V-cut bevels, and hardware/color strategy.
3. **Non-Linear Scaling Only:** Never shrink a full-size flexi uniformly to make a mini keychain. Scale the outer character shell by $s$, while clamping XY clearance, Z bridge gap, pin diameter, and link wall thickness to fixed FDM floors (via `clamp_scaled_parameters()`).
4. **Modern Fusion API & One Op per MCP Call:** Use `ConstructionPlaneInput.setByPath` (never retired `setByDistanceOnPath`), divide all mm inputs by `10.0` (`cm`), execute one atomic operation per `fusion-mcp` call, and inspect `get_screenshot` (`iso-top-right`, `bottom`, and cross-section views) after major boolean steps.
5. **Parametric B-Rep / Form T-Spline First:** Prefer native B-Rep solids and closed Form T-Spline bodies. Strictly warn/gate raw triangulated meshes (`> 10,000` triangles) per `rules/fusion-autonomous-cad-rules.md`.

---

## Phased Workflow

```mermaid
flowchart TD
    P0["Phase 0: Inspect Active Fusion Model (to-fusion-inspect)"] --> P1["Phase 1: Interactive Pre-CAD Decision Gate"]
    P1 -->|User Confirms Plan| P2["Phase 2: Safe Sandbox Clone & Flat-Belly Cut"]
    P2 --> P3["Phase 3: Spine Planes (setByPath) & Parametric Boolean Cutters"]
    P3 --> P4["Phase 4: Deferred Bottom Chamfers & Multi-View Verification"]
    P4 --> NEXT["Handoff -> to-fusion-flexi-multicolor & to-fusion-flexi-printability"]
```

### Phase 0: Inspect & Protect (Existing Models Only)
- Invoke `to-fusion-inspect` (`scripts/inspect_fusion_scene.py`) to capture exact `L x W x H mm` dimensions, `Z_min`, body type (Solid B-Rep vs. T-Spline vs. Mesh), and timeline health.
- Inspect `iso-top-right` and `bottom` screenshots.
- Branch strictly by source geometry (details in [`references/api-guardrails.md`](references/api-guardrails.md)):
  - **Native Solid B-Rep:** Ready for Phase 1.
  - **Fusion Form (T-Spline):** Confirm closed watertight volume before exiting Form workspace.
  - **Triangle Mesh (STL/OBJ):** Warn user if `> 10,000` triangles; block direct Mesh-to-BRep if `> 50,000` triangles (recommend external quad remesh -> T-Spline -> B-Rep or native parametric remodel).

### Phase 1: Interactive Pre-CAD Decision Gate (MANDATORY Before Touching Fusion)
Before running any CAD mutation, present a concise **Pre-CAD Design Brief** to the user covering every decision and trade-off below, and wait for confirmation:

| Decision Area | What to Communicate & Decide with the User |
| :--- | :--- |
| **1. Scale & Envelope** | Full-size toy vs. mini keychain (e.g., 55 mm chibi). If downscaling `< 80%`, explicitly show the clamped FDM clearance floors from `clamp_scaled_parameters()`. |
| **2. Filament & Nozzle** | Target filament (`PLA+`, `Standard/Matte PLA`, `Silk PLA`, `PETG`) and nozzle (`0.4 mm` default vs. `0.6 mm`). For **Silk PLA**, warn about Z-axis delamination (−68% bending, −81% impact) and require horizontal anchor bars + `pin >= 3.0 mm` + `wall >= 2.0 mm`. |
| **3. Joint Mechanism by Zone** | Recommend hybrid mechanisms by anatomical zone (from [`references/joint-taxonomy.md`](references/joint-taxonomy.md)) — e.g., recessed floating link or vertical T-slot for chunky 2–3 segment chibi torso, overlapping petal-cuff chain links for tail, captured oval-ball for head/limbs. |
| **4. Articulation Kinematics** | Compute and show per-joint stop angle $\theta_{\max}$, centerline bend radius $R_{\text{center}}$, and 180° U-turn segment count $n_{180}$ using `compute_vcut_kinematics()`. Default sweet spot: $\beta = 12^\circ\text{–}15^\circ$ per face (`24°–30°` total V-cut) for snakes/dragons/axolotls; $\beta = 18^\circ\text{–}22.5^\circ$ or concentric curved cuts for 2–3 segment chibi torsos. |
| **5. Bed Adhesion & Taper** | Flat-belly cut height (`cut_height_mm`) and tail taper limit ensuring every discrete segment maintains bed contact area $A_{\text{bed}} \ge 20\text{ mm}^2$ (target $\ge 40\text{ mm}^2$). |
| **6. Hardware & Multi-Color** | Keychain eyelet placement (strictly **flat XY print**, bore `4.0–5.0 mm`, radial wall `>= 2.5 mm`, base `>= 3.0 mm`) and whether to route into `to-fusion-flexi-multicolor` (0.60–0.80 mm flush inlays vs. whole-segment color splits). |

### Phase 2: Safe Sandbox Clone & Flat-Belly Slicing
1. Call `to-fusion-inspect`'s `create_safe_working_copy()` to isolate the target solid into `<Model>_Flexi_WIP` (hiding the untouched master component).
2. Slice the flat ventral bed plane using `slice_flat_belly(root, body, cut_height_mm)` in [`scripts/spine_cutter_pipeline.py`](scripts/spine_cutter_pipeline.py).
3. Verify via `get_screenshot` (`bottom`) that every torso/tail region has a clean coplanar bed footprint.

### Phase 3: Spine Planes (`setByPath`) & Parametric Boolean Cutters
1. Register driving `design.userParameters` (`xy_clearance`, `z_bridge_gap`, `pin_diameter`, `link_wall`, `vcut_bevel_deg`, `segment_pitch`).
2. Create spine-normal construction planes via `create_spine_joint_planes(root, spine_curve, distances_mm)` using `ConstructionPlaneInput.setByPath` + `PhysicalPathDistanceType`.
3. Build or place the Master Joint Cutter Component containing:
   - **Negative Cavity Tool:** Outer V-cut / curved-cut shell splitter + recessed internal pocket (`<= 45°` ceiling, `<= 8–10 mm` bridge span).
   - **Positive Link/Pin Tool:** Horizontal anchor bar, shackle ring, or captive floating link.
4. Execute `apply_boolean_joint_cutter()` across each station:
   - Use `ScaleFeatures` only down to `~0.80` taper; for narrow terminal tail segments below `80%`, instantiate a dedicated clamped mini-cutter preset so XY/Z gaps and pin diameters never collapse below FDM floors.
   - Loop `SplitBodyFeatures` **one tool at a time** when splitting the spine into discrete segments.

### Phase 4: Post-Boolean Finishing & Visual Verification
1. Defer all `0.5 mm x 45°` bottom-layer elephant-foot chamfers and cosmetic fillets until **after** all `Combine` Cut/Join features succeed.
2. Inspect `iso-top-right`, `bottom`, and a mid-spine section view via `get_screenshot`.
3. Hand off to:
   - `to-fusion-flexi-multicolor` (if adding eyes, paw pads, gills, hats, or alternating petal colors), then
   - `to-fusion-flexi-printability` (mandatory 0–100 $P_{\text{flexi}}$ audit before export).

---

## Offloaded References & Scripts
- [`references/joint-taxonomy.md`](references/joint-taxonomy.md) — 8-mechanism table, load paths, failure modes, and anatomical zone hybridization.
- [`references/kinematics-and-scaling.md`](references/kinematics-and-scaling.md) — Baseline 0.4/0.6 mm tolerances, V-cut kinematics formulas, non-linear scaling breakdown, and 4-filament anisotropy matrix.
- [`references/api-guardrails.md`](references/api-guardrails.md) — Defensive `adsk.fusion` patterns and mesh preprocessing rules.
- [`scripts/spine_cutter_pipeline.py`](scripts/spine_cutter_pipeline.py) — Pure-Python kinematics & scaling-floor calculators + Fusion 360 API spine-cutter helpers.
