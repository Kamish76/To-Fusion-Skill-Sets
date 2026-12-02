# FDM Clearances, V-Cut Kinematics, Non-Linear Scaling & Filament Matrix

## 1. Baseline Print-in-Place Dimensional Rules (0.4 mm Nozzle / 0.20 mm Layer)

> If slicing with a **0.6 mm nozzle**, bump XY radial clearance by `+0.10 mm` (e.g., `0.30 mm -> 0.40 mm` in PLA) and avoid sub-0.30 mm gaps.

| Design Parameter | Tuned Printer (Bambu X1C/P1S, Prusa MK4) | Universal Distribution Target | PETG Adjustment | Silk PLA Adjustment | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **XY Radial Clearance (per side)** | `0.20–0.25 mm` | **`0.30–0.35 mm`** (`0.60–0.70 mm` total gap) | `+0.05 to +0.10 mm` (`0.35–0.45 mm`) | `+0.05 mm` (`0.35–0.40 mm`) | Offsets PETG stringing/tackiness and Silk PLA die swell. |
| **Z Vertical / Bridge Gap** | `0.30–0.40 mm` (1.5–2 layers) | **`0.40–0.45 mm`** (`>= 2` full layers) | `0.45–0.50 mm` | `0.45–0.50 mm` | Horizontal roofs over links are bridges that droop; Silk PLA cools slower and sags more. |
| **Bottom-Layer Elephant-Foot Relief** | `0.4 mm x 45°` chamfer | **`0.5 mm x 45°` bottom chamfer** (or `0.2–0.4 mm` link Z lift) | `0.5 mm x 45°` chamfer | `0.5 mm x 45°` chamfer | Prevents first-layer squish from welding sub-0.4 mm gaps at `Z = 0`. |
| **Min Pin / Anchor Bar Diameter** | `2.2 mm` (mini) / `3.0 mm` (full) | **`2.5–3.5 mm`** (mini `>= 2.2 mm`; full `3.5–5.0 mm`) | `>= 2.5 mm` | **`>= 3.0 mm`** (avoid vertical Z-pins `< 2.5 mm`) | Ensures continuous concentric perimeters; pins `< 2.0 mm` snap during break-free flexing. |
| **Min Link / Shackle Wall Thickness** | `1.2 mm` (3 walls) | **`1.6–2.4 mm`** (3–4 walls around stressed joints) | `>= 1.6 mm` | **`>= 2.0 mm`** (no thin hollow shells) | Prevents Silk PLA delamination under hand flexing. |
| **Internal Overhang Ceiling Angle** | `<= 50°` from vertical | **`<= 45°` from vertical** (45° teardrop / diamond crown) | `<= 45°` | `<= 45°` | Replaces flat 90° roofs in horizontal holes (`>= 4 mm`) and chain pockets with self-supporting peaks. |
| **Max Unsupported Internal Bridge Span** | `<= 10 mm` | **`<= 8–10 mm`** (prefer `<= 6 mm` inside tight pockets) | `<= 8 mm` | `<= 8 mm` | Internal joint cavities tolerate less bridge droop than open exteriors. |
| **Keychain Loop Bore & Wall** | Bore `4.0 mm`; Wall `2.5 mm`; Base `3.0 mm` | **Bore `4.0–5.0 mm`; Wall `>= 2.5–3.0 mm`; Base `>= 3.0–4.0 mm`** | Same (preferred for EDC/car heat) | Wall `>= 3.0 mm`; **strictly flat XY print** | Accounts for doubled split-ring wire: `(2 x 1.2 mm) + ~1 mm clearance ≈ 3.4 mm -> 4.0 mm` (`5.0 mm` for heavy rings). |

**Perimeter Count Calibration Trade-Off:** Pair `1.6–2.4 mm` CAD wall thickness (3–4 solid concentric perimeters) with calibrated flow, **Arachne** wall generation, **Detect Thin Walls OFF**, and **Aligned or Rear Z-seams** so seam blobs never deposit inside joint clearances.

---

## 2. Analytical V-Cut Articulation Kinematics

For a straight articulated body of width $W$, segment pitch $P$, centerline spine root gap $g_{\text{root}}$, and symmetric V-cut bevel angle $\beta$ per face (total V-opening $2\beta$):

- Outer skin gap at $y = W/2$: $g_{\text{edge}} = g_{\text{root}} + W \tan\beta$
- Single-side stop angle: $\theta_{\max} = 2 \arctan\!\left(\frac{g_{\text{root}}}{W} + \tan\beta\right)$
- Centerline bend radius: $R_{\text{center}} = \frac{P}{2 \sin(\theta_{\max}/2)}$
- Inner coil radius: $R_{\text{inner}} = \max\!\left(0,\, R_{\text{center}} - \frac{W}{2}\right)$
- Minimum segments for a 180° U-turn: $n_{180} = \left\lceil \frac{180^\circ}{\theta_{\max}} \right\rceil$

### Practical Rules
- **Parallel cuts ($\beta = 0^\circ$):** Stiff (`3.4°` stop on a 20 mm snake with `0.6 mm` gap -> `200 mm` coil radius) unless the internal link provides large axial telescoping play.
- **Standard sweet spot ($\beta = 12^\circ\text{–}15^\circ$ per face, `24°–30°` total V-cut):** Yields `~28°–35°` per joint (`6`-segment U-turn) with tidy outer skin gaps (`3.8–6.0 mm` on `12–20 mm` bodies) for snakes, axolotls, and dragons.
- **Ultra-short 2–3 segment chibi torsos (polar bears, cats):** Increase to $\beta = 18^\circ\text{–}22.5^\circ$ or use concentric curved cuts with a floating link providing `0.8–1.5 mm` axial play.

---

## 3. Non-Linear Scaling Laws (Why Uniform Downscaling Fails)

When scaling linearly by $s$: linear dimensions scale by $s$, bed contact area shrinks by $s^2$, and volume shrinks by $s^3$ — while nozzle diameter (`0.4 mm`), layer height (`0.20 mm`), and bridging sag remain **fixed**.

Example baseline (`24 mm` body, `3.5 mm` pin, `2.4 mm` link wall, `0.35 mm` XY gap, `0.45 mm` Z gap, `80 mm²` tail footprint):
- **75% uniform scale:** Z bridge gap drops to `0.338 mm` (fusion risk).
- **50% uniform scale (mini keychain):** 4 simultaneous failures — XY gap `0.175 mm` (fused), Z gap `0.225 mm` (~1 layer, fused), pin `1.75 mm` (snaps), tail bed area `20 mm²` (knock-over limit).

**Rule:** Scale the character shell by $s$, and **clamp** XY clearance, Z bridge gap, pin diameter, and link wall thickness to their material-specific FDM floors (`spine_cutter_pipeline.py:clamp_scaled_parameters()`).

---

## 4. Filament-Specific Flexi Design & Printing Matrix

| Filament | XY Tensile / Toughness | Z-Axis Behavior & Thermal Limit | Target XY / Z Gap (0.4 mm Nozzle) | Slicer & CAD Guardrails |
| :--- | :--- | :--- | :--- | :--- |
| **PLA+ (Default for Keychains & Toys)** | `~60–65 MPa` tensile; tougher than standard PLA | Good Z adhesion; HDT `~53–55°C` (softens in hot cars) | `0.25–0.30 mm` XY / `0.40 mm` Z | Best balance of crisp break-free gaps and impact survival; print `195–205°C`. |
| **Standard / Matte PLA (Multi-Color & Display)** | `50–60 MPa` tensile; brittle (Izod `3–5 kJ/m²`, `3–6%` elong.) | `70–90%` XY retention when tuned; Tg `55–60°C` | `0.25–0.35 mm` XY / `0.40 mm` Z | Print `~15°C` cooler (`190–200°C`) for crisp clearances; avoid thin brittle tail tips. |
| **Silk PLA (Display Dragons Only)** | `27–55 MPa` XY tensile; `2.8–3.5%` elong. | **Severe Z drop:** `18–25 MPa` Z tensile; Z bending **−68%** (`66 -> 21 MPa`) & Z impact **−81%** (`24.5 -> 4.6 kJ/m²`, Bambu Dual-Color TDS); HDT `50–60°C` | `0.35–0.40 mm` XY / `0.45–0.50 mm` Z (die swell margin) | Print hotter (`210–230°C`) & slower (`30–45 mm/s` outer walls), `50–70%` cooling on vertical links; enforce `pin >= 3.0 mm`, `wall >= 2.0 mm`, prefer horizontal anchor bars over vertical Z-pins. |
| **PETG (EDC Keychains & Warm Climates)** | `40–55 MPa` tensile; ductile (Izod `8–12 kJ/m²`, `15–25%` elong.) | Strong Z adhesion (`75–85%` XY); Tg `80–85°C` / HDT `~70–75°C` | `0.35–0.45 mm` XY / `0.45–0.50 mm` Z (`+0.05–0.10 mm` vs PLA) | Dry thoroughly (`60–65°C`, 4–6 h); fine strings inside `0.20 mm` gaps act as weld fibers; tune retraction & `50–70%` cooling. |
