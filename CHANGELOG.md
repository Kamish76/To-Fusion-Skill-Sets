# Changelog

All notable changes to the `To-Fusion-Skill-Sets` repository will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]


### Added
- **[to-fusion-flexi-multicolor]**: Add Structural Bridge Color-Lock Rule, raised plaque typography pattern, and 0.4 mm nozzle stroke floor (Models 04-12)
- **[3mf-to-fusion]**: Add 45-deg PIP double-cone hinges and PLA anti-racking boat-tail slider DFM upgrades (Model 05) to feature-reconstruction-recipes.md
- **[to-fusion-flexi-articulator]**: Add print-tested Tall-Fin + 45-deg Bed Ramp + Full-360-deg Bell-Cup hinge (Model 06) and 2-DOF Radial Loop-and-Bar tentacle joint (Model 09) to joint-taxonomy.md
- **[text-to-fusion]**: Add Cherry MX clicker/keycap patterns, Option B 45-deg stem reinforcement, base-mounted keychain lug, and C2 scalloped loft formula plus CHERRY_MX_CLICKER_SPEC in shared/hardware_library.py
- **[media-to-fusion]**: Add Fusion API gotchas #16-#20 (setSymmetricExtent, loft Runge overshoot, OTF fontTools extraction, participantBodies, V1 polish copy) and Cherry MX clicker/keycap tolerances (Models 06-13)
- **[to-fusion-flexi-printability]**: Added automated B-Rep P_flexi printability auditor, Hard-Fail Gates, material presets, and clearance ladder coupon generator
- **[to-fusion-flexi-multicolor]**: Added AMS/MMU multi-color flush inlay and unified STEP/3MF export skill
- **[to-fusion-flexi-articulator]**: Added print-in-place flexi articulator skill with mandatory Pre-CAD Decision Gate, 8-mechanism taxonomy, V-cut kinematics, non-linear scaling clamps, and setByPath spine cutter pipeline
- **[to-fusion-inspect]**: Added read-only Fusion 360 scene census and non-destructive working-copy sandbox cloner
- **[text-to-fusion]**: Codified 45-deg crowned DFM hexagons, isotropic lattice strut formulas, internal partition auditing, and profile filtering
---

## [1.1.0] - 2026-11-08

### Fixed
- **[to-fusion-sync]**: support directory copy mode on Windows to ensure Antigravity skill discovery
- **[3mf-to-fusion]**: Fix extraction staging order, single MeshBody binding, component opacity, and multi-part handover cleanup
### Changed
- **[core]**: Harden CI workflow with unit test execution, 3MF pipeline tests, dev branch trigger, and update packaging to v1.1.0
- **[3mf-to-fusion]**: Restructure pipeline into per-part phased feature ledger, batched X/Y/Z section packs, in-CAD isolated staging, and quantitative slice diffs
- **[3mf-to-fusion]**: Establish In-CAD Mesh-First Staging & Multi-Perspective Metrology protocol with marketing photo ban and ghost overlay verification
### Added
- **[to-fusion-animate]**: Add to-fusion-animate skill for scene-graph animation, ephemeral Kinematic_Stage collision checks, and ping-pong GIF compilation
- **[to-fusion-dev-sync]**: Dedicated developer and beta-skills sync engine for dev branch laptop handoffs
- **[to-fusion-sync]**: Universal repository and agent runtime sync engine across workstations
- **[text-to-fusion]**: Added kinematic-linkages.md reference, Maker's Supply M3 BOM synthesis, ephemeral Kinematic_Stage 3D BRep collision sweep, and zero-dependency PowerShell .NET GIF89a compiler fallback
- **[media-to-fusion]**: Added Archetype 4 (Burmester 2-position 4-bar 90-deg vertical stow linkage with hyperplane separation), 2-column U-cradle routing, and Maker's Supply M3 hardware stack-up
- **[media-to-fusion]**: Harvest stepped orthogonal linkages (FTO archetype #3) and Fusion API gotchas #5-#8 (BRep dissociation, extrude cut negation, golden translation, screenshot halos)
- **[text-to-fusion]**: add tools/fusion_editor/ in-place editing suite and Model-Level CAD-ICM context scaffolding
- **[3mf-to-fusion]**: add conical PIP hinge calculator, kinematic subassembly grouping, idempotent occurrence scoping rule, and pure cylindrical modeling mandate
- **[core]**: Initialized public git repository with multi-agent support (Antigravity, Claude, Cursor)
- Staging area for upcoming changes, improvements, and fixes.

---


## [1.0.0] - 2026-11-03

### Added
- **Initial Public Release of To-Fusion Skill Suite**:
  - `skills/3mf-to-fusion`: Advanced CAD reverse-engineering engine for `.3mf` and `.stl` files.
    - Slice-and-dice metrology engine (`inspect_3mf.py`) detecting planar tiers, turned profiles, obround slots, hex pockets, and pattern arrays.
    - 95th-percentile circumscribed circle radius calculation to compensate for tessellation chord errors.
    - Strict avoidance of `bRepBodies.addByMesh` / `MeshToBREP` in favor of 100% native parametric timeline sketches, driving user parameters, extrusions, and revolves.
    - Reference theory: `references/mesh-to-cad-theory.md` and `references/feature-reconstruction-recipes.md`.
  - `skills/media-to-fusion`: Computer vision metrology & kinematic synthesis from photos, technical drawings, and videos.
    - Multimodal frame extraction and contour analysis engine (`process_media.py`) with calibrated dual-contrast pixel grids and Canny edge detection.
    - Multi-tier scale calibration ("Golden Datum") supporting IKEA Skådis patterns (40mm pitch, 5x15mm slots), DIN fasteners, USB-C ports, and ergonomic references.
    - Coplanar echelon multi-pin parallelogram kinematic synthesis for multi-tier cantilever mechanisms.
    - Reference theory: `references/kinematic-archetypes.md`, `references/fdm-hardware-tolerances.md`, and `references/fusion-api-gotchas.md`.
  - `skills/text-to-fusion`: Natural language to parametric CAD assemblies.
    - Parametric specification engine with envelope constraints, wall thicknesses, and user parameter bindings.
