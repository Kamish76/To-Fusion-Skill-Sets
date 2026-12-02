# Autodesk Fusion 360 API Guardrails for Articulated Flexis

## 1. Source Geometry Preprocessing Rules
Aligned with `rules/fusion-autonomous-cad-rules.md` (Rule #3: *Parametric BRep Solid Mandate*):

1. **Native Solid / Parametric B-Rep:** Preferred path. Clone via `to-fusion-inspect` (`create_safe_working_copy.py`), then proceed directly to flat-belly slicing and boolean cutter placement.
2. **Fusion T-Spline (Form Workspace):** Sculpt organic chibi heads, chubby torsos, and smooth axolotl limbs symmetrically using Form Quad Balls and Pipes. Keep the Form body a **strictly closed volume** so exiting the Form workspace converts cleanly into a watertight parametric B-Rep solid.
3. **Imported Triangle Meshes (STL/OBJ):**
   - **Hard Policy:** Never blindly convert high-poly triangle meshes to faceted B-Rep.
   - Autodesk flags **10,000 triangles** as the practical upper ceiling for direct Mesh-to-BRep conversion.
   - If a user imports an organic mesh sculpt: repair first (`Mesh > Prepare > Repair > Stitch and Remove`), then convert externally into a clean **Quad Mesh** and import via `Quad Mesh -> T-Spline -> B-Rep`.
   - If a mesh exceeds **50,000 triangles** and cannot be quad-remeshed without losing fur/scale detail, **STOP and warn the user** rather than forcing a direct B-Rep conversion.

## 2. Core `adsk.fusion` API Guardrails

1. **Internal Units Are Centimeters:** Every numeric length passed to `adsk.core.ValueInput.createByReal()` or geometry builders is in **cm** (`10.0 mm = 1.0 cm`). Always convert via `mm(val_mm) = float(val_mm) / 10.0`.
2. **Use `setByPath`, Never `setByDistanceOnPath`:** Autodesk has retired `ConstructionPlaneInput.setByDistanceOnPath`. Always use:
   ```python
   p_in.setByPath(path, adsk.fusion.PathDistanceTypes.PhysicalPathDistanceType, dist_val)
   ```
3. **Loop `SplitBodyFeatures` One Tool at a Time:** `SplitBodyFeatures.createInput()` accepts only **one** splitting tool per invocation. Splitting a spine into $N$ segments requires calling `.add()` inside a loop and re-targeting the remaining tail fragment from `split_feat.bodies` after every cut.
4. **Always Unwrap `findEntityByToken()` as an Array:** Because boolean splits divide single faces or bodies into multiple downstream entities, `design.findEntityByToken(token)` always returns an array/list rather than a single object. Index `[0]` or iterate, and never compare raw token strings for equality across timeline positions.
5. **Never Rely on `sketch.profiles.item(0)` on Multi-Loop Sketches:** Profile ordering in `sketch.profiles` is not guaranteed to match creation order. Match profiles explicitly via `ProfileCurve.sketchEntity` inspection or bounding-box/area filtering.
6. **Defer Bottom Chamfers & Cosmetic Fillets Until Post-Boolean:** Apply `0.5 mm x 45°` bottom-layer chamfers only *after* all `Combine` Cut/Join operations complete. If a multi-edge fillet fails, reduce the radius, apply one edge at a time, or reorder timeline features.
7. **One Atomic Mutation per MCP Call + Visual Verification:** Community Fusion MCP socket bridges can crash when batching many heavy boolean features into one call. Execute discrete phases and verify with `get_screenshot` (`iso-top-right`, `bottom`, and cross-section views) after each phase.
