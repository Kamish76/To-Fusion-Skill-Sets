# FDM Mechanical Clearances & Fastener Tolerances

Ground-truth mechanical fits for FDM 3D printing (0.4mm nozzle, PLA/PETG) used across `media-to-fusion` builds.

---

## 1. Fastener Stack-Ups & Counterbores

### Standard Maker's Supply M3 Revolute Joint Stack-Up
Standardized non-printed hardware joint replacing fragile printed pins with off-the-shelf fasteners:
- **Compatible Fasteners:** Maker's Supply `AA172` (M3 × 10 mm BHCS), `AA159` (M3 × 10 mm SHCS), and `AB005` (DIN 934 M3 Hex Nut).
- **Bar Web Thickness:** $5.00\text{ mm}$ flat linkage web.
- **Outer Screw Counterbore:** $\varnothing 6.20\text{ mm} \times 1.50\text{ mm}$ deep cylindrical counterbore on outer face allowing screw heads to seat flush.
- **Inner Captive Hex Pocket:** Regular hexagon across flats modeled at **`5.70 mm`** (`+0.20 mm` clearance for layer bulging over `5.50 mm` nut) $\times 2.40\text{ mm}$ depth on the inner face.
- **Clearance Through-Bore:** $\varnothing 3.30\text{ mm}$ clearance hole for smooth M3 shank pass.
- **Standoff Shoulder:** $0.25\text{ mm}$ proud circular shoulder ($\varnothing 9.50\text{ mm}$) centered on each pivot hole on the bar inner face to prevent broad-area friction against tray walls.
- **Retaining Washer:** 3D-printed washer ($\varnothing 9.50\text{ mm}$ OD $\times \varnothing 3.20\text{ mm}$ ID $\times 1.80\text{ mm}$ thick) clamping the joint pivot tip.

### DIN 7991 M3 Countersunk Socket Head Screw
- **Nominal Dimensions:** Shank $\varnothing 3.0\text{ mm}$, Head $\varnothing 6.0\text{ mm}$, Head Height $k = 1.7\text{ mm}$, 90° countersink angle.
- **Clearance Hole (Bore):** $\varnothing 3.20 - 3.40\text{ mm}$ for smooth through-pass.
- **Pilot Hole (Self-Tapping into Plastic):** $\varnothing 2.70 - 2.80\text{ mm}$.

### DIN 934 M3 Hex Nut
- **Nominal Dimensions:** Across Flats (AF) $s = 5.50\text{ mm}$, Height $m = 2.40\text{ mm}$.
- **Captive Hex Pocket (Press-Fit / Friction Lock):**
  - Modeled AF: **`5.70 mm`** (`+0.20 mm` clearance for layer bulging).
  - Modeled Depth: **`2.40 - 2.60 mm`** (`+0.00 - 0.20 mm` clearance).
  - Corner Radii: $0.20\text{ mm}$ dog-bone relief or sharp hex.

---

## 2. Dynamic Mechanical Fits (FDM Clearances)

| Fit Class | Application | Clearance (Diametral / Total) | Notes |
| :--- | :--- | :---: | :--- |
| **Rotating Pivot** | Linkage bar over tray boss | **`0.50 mm` diametral** (`0.25 mm` per side) | Lubricate with synthetic grease / PTFE |
| **Sliding Fit** | Removable organizer trays | **`0.40 mm` total** (`0.20 mm` per side) | Prevents binding in deep tray pockets |
| **Snap-Fit / Interlock** | Latch tongues, H-clips | **`0.30 mm` total** (`0.15 mm` per side) | Snap cantilever beam thickness $1.2 - 1.6\text{ mm}$ |
| **Press-Fit** | Captive hex nuts, magnets | **`0.15 - 0.20 mm` total** | Snug friction lock without splitting layers |

---

## 3. Surface Detailing & Micro-Engraving Printability Thresholds

Fine engraved cosmetic and functional markings must be evaluated against additive manufacturing process limits (0.4mm nozzle FDM and standard SLA/DLP resin):

| Feature Type | Modeled Geometry | Printability Verdict | Engineering Recommendation |
| :--- | :--- | :---: | :--- |
| **Micro-Graduations / Ruler Ticks** | $0.10\text{–}0.15\text{ mm}$ width, $0.12\text{ mm}$ depth | **FAIL (FDM & Resin)** | **Omit from 3D-printable geometry.** Micro-ticks fall below $0.40\text{ mm}$ nozzle resolution, triggering slicing anomalies, layer gaps, and nozzle stringing on FDM, and capillary resin pooling in DLP. Use post-print laser marking or pad printing. |
| **Tactile Grip Flutes / Stadium Ribs** | $0.80\text{–}1.00\text{ mm}$ width, $0.25\text{–}0.35\text{ mm}$ depth | **PASS** | Excellent for ergonomics and grip. Prints cleanly as a single or double perimeter stroke without retractions. |
| **Debossed Numerals & Cartouche Badges** | $1.4\text{–}2.5\text{ mm}$ height, $\ge 0.25\text{ mm}$ stroke width, $0.18\text{ mm}$ depth | **PASS** | Legible on both FDM (0.12mm layer height) and SLA/Resin. Ensure stroke thickness $\ge 0.25\text{ mm}$. |
| **Ground Cutting Edge Relief Facets** | $0.10\text{–}0.15\text{ mm}$ bevel relief | **PASS** | Facet creates a distinct visual reflect line in CAD and slicers. Knife edges should terminate with at least $0.20\text{ mm}$ edge flat for FDM durability. |

---

## 4. Cherry MX Switch Clickers & 1u Artisan Keycaps (0.4 mm Nozzle)

Empirically verified across Models 07 (`07_Christmas-Tree-Clicker`), 10 (`10_Gift-Box-Keycap`), 11 (`11_Gift-Box-Clicker` V1/V2), and 12 (`12_Santa-Hat-Clicker`):

| Feature | Verified FDM Spec | Rationale |
| :--- | :--- | :--- |
| **MX Snap-In Plate Cutout** | **`14.00 × 14.00 mm`** × **`1.50 mm`** plate thick (`14.00 × 15.60 mm` N/S clip chamber) | Exact nominal cutout gives a tight, zero-wiggle snap-fit on calibrated FDM printers (prefer `14.00 mm` over loose `14.15 mm`). |
| **Unclipped Pin Chamber** | **`>= 8.80 mm`** below plate (`>= 11.50 mm` total base with `1.20 mm` closed floor) | Fits standard 3-pin & 5-pin Cherry MX / Gateron / Kailh switches with zero pin clipping and a flat, desk-safe bottom. |
| **Telescoping Skirt Clearance** | **`>= 0.40 mm`/side** over base or proud ribbon (`-4.00 mm` stroke) | Smooth zero-snag click travel; verify `0.0000 mm³` interference at `0.0`, `-2.0`, and `-4.0 mm`. |
| **Bottom-Out Overhang Guard** | **`>= 1.00 mm`** clearance at `-4.00 mm` compression | Prevents overhanging cap features (e.g., Santa hat pom-pom) from colliding with a wider base brim at bottom-out. |
| **1u Keycap Female MX Stem** | `Ø 5.60 mm` boss, **`4.20 × 1.35 × 6.00 mm`** cross-slot, `14.10 mm` switch cavity, `<= 18.40 mm` 1u span | Snug friction fit on MX cross stems while maintaining `>= 0.65 mm` clearance on a `19.05 mm` keyboard grid. |
| **Option B Stem Reinforcement** | `360°` **`45°` conical root collar** (`1.20 mm` tall, `Ø 5.60 → Ø 8.00 mm`) + **`4 × 45°`-ramped gussets** (`1.60 mm` thick) | Eliminates `90°` internal overhangs under the keycap ceiling and prevents stem shear under desk or pocket click loads. |
| **Keychain Clicker Lug** | `Ø 4.00 mm` bore, `>= 2.60 mm` radial wall on **base housing** (never on keycap) | Pulling keys from a pocket never pops the pressable keycap off the MX switch stem. |
