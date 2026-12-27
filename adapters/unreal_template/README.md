# Unreal Engine Adapter Guide (UE4 / UE5 — AAA 3D Action / ARPG)

## Recommended Read-Only Extraction Pipeline

### 1. Logic, Tables & Frame Timelines → `_ai_engineering_vault/`
- Use REA (`open_binary`) for native gameplay modules; use `CUE4Parse` (`.usmap` mappings) to deserialize `DataTable`, `CurveTable`, `Protobuf/DataAsset`, and `AnimMontage` (`AM_*`) into JSON so every skill records exact 60fps hit/sweep/super-armor/cancel/VFX notify frames.
- Parse `.locres` localization archives into chapter-chunked JSON for `designer_data/m1_narrative.json` & `dialogue_chunks/`.

### 2. Full 3D Skeletal Animation Pipeline (60fps True-Speed + Modular Rigging)
Use **`adapters/common/blender_ueformat_pro.py`** (Blender 4.x / 5.x + `io_scene_ueformat`) and audit results with **`adapters/common/glb_fps_audit.py`**:
- **True FPS Normalization (No 2x Slow-Motion Bugs)**: Reads each `.ueanim`'s `dto.metadata.frames_per_second` (24/30/60/120fps) and rescales keyframes onto a unified 60fps Blender timeline before glTF export.
- **Full Protagonist Coverage via Bundled GLBs**: Never cherry-pick only 8–14 animations when a protagonist has hundreds of `AS_*` assets. Split into clean, fast-loading themed bundles (e.g., *Locomotion/Run/Jump/Dodge/Climb/Interact*, *Combat Stances & Weapons*, *Spells/Mounts/Transforms/BeHit*), and separately scan all **animal morphs & playable transformations**.
- **Modular Armor Merging & Root Motion Clamping**: Automatically remaps dangling cloth/hair/physics bone weights of modular armor pieces (`head/arm/foot`) onto the master skeleton, clamps horizontal Root Motion XY, and renders bounding-box-centered QA poses.

```powershell
# Compile .uemodel + .ueanim jobs into true-60fps .glb models
blender -b -P adapters/common/blender_ueformat_pro.py -- `
  --jobs jobs.json --ueformat-dir path/to/UEFormat/plugins/blender `
  --out-dir "<EXPORT>/media/models_3d" --manifest models_manifest.json --qa-dir qa_shots

# Verify exact binary playback durations in every exported .glb
python adapters/common/glb_fps_audit.py "<EXPORT>/media/models_3d"
```

### 3. UE5 Niagara VFX Prefabs & Live 3D Slash Studio (`extract_ue5_vfx_prefabs.py`)
UE5 does not store VFX in single-file prefabs; instead, use **`adapters/unreal_template/extract_ue5_vfx_prefabs.py`** to recursively unpack the complete 4-layer VFX tree:
`DBC / Montage Notify -> NiagaraSystem (NG_/NS_) -> MaterialInstance (MI_) -> 3D VFX StaticMesh (SM_ -> .glb) + Textures/Flipbooks (T_ -> .png)`.

```powershell
# 1) Recursively unpack Niagara systems, materials, textures & 3D slash/shockwave meshes
python adapters/unreal_template/extract_ue5_vfx_prefabs.py `
  --spec-json vfx_spec.json --vfs-index vfs_all_paths.txt `
  --exporter-cli path/to/CUE4ParseCLI.exe --export-dir "<EXPORT>" --work-dir work_vfx

# 2) Compile extracted 3D VFX meshes (.uemodel) with emissive alpha materials into .glb
blender -b -P adapters/common/blender_ueformat_pro.py -- `
  --jobs work_vfx/vfx_blender_jobs.json --ueformat-dir path/to/UEFormat/plugins/blender `
  --out-dir "<EXPORT>/media/models_3d" --manifest work_vfx/vfx_meshes_manifest.json
```

Once `<EXPORT>/vfx_prefabs/vfx_studio_catalog.json` is generated, the GameAnatomy-Studio M8 workbench automatically displays the **「打开 3D 实时特效与刀光预制体预览台 ↗」** button pointing to the built-in universal `/vfx_studio.html?game=<game_id>` studio, and every `<EXPORT>/vfx_prefabs/<id>/` folder is self-contained for direct reuse in UE5 Niagara or Unity VFX/Shader Graph.

### 4. UE5 High-Fidelity Character & MetaHuman LookDev Rules (Zero-Hole Cloth, True Face & Hair)
UE5 AAA titles heavily rely on Material Layers (`MAI_Cloth`, `MAI_Skin`, `MAI_Equipment_Mask`), `MA_HairSheet`, `MA_EyeRefractive`, and MetaHuman multi-part `SkinParts` + Chaos Cloth (`CA_*`). Generic glTF exporters break all five unless these exact safeguards are enforced:
1. **Never Inherit Template Placeholder Alpha Masks (`Zero-Hole Cloth Rule`)**:
   - Parent templates such as `MAI_Cloth` commonly bind engine test textures (`/Engine/.../Plane002AlphaMap`, `GreyPlaceholder`, `Placeholder_Mask_VT`) to `OpacityMask` behind a disabled static switch. Always blacklist `/Engine/`, `Placeholder*`, `Plane002AlphaMap`, `MaterialIcon_*`, and `AkashaEffects/.../Hair/alpha`.
   - Solid cloth, armor, and skin instances without an explicit child-level non-placeholder alpha texture **must export as `AlphaMode.OPAQUE`**, preventing 50%+ cloth/leg punch-through holes. Also skip unbound/physics proxy sections (`Material == null`, `/Engine/EngineMaterials/WorldGridMaterial` on `*_sim` cloth proxies) and MetaHuman eye shadow shells (`EyeOcclusion`, `LacrimalFluid`).
2. **Detect & Crop `2:1` Dual-State Merged Head Textures (`HeadMerged` / `HealthPercentage`)**:
   - Many UE5 titles pack clean (healthy) and injured/bloodied facial textures side-by-side in a `2:1` atlas (`Width == 2 * Height`, e.g., `HeadMerged/T_*_Head_D` & `_N`). Exporting the raw `2:1` image onto `[0..1]` UV squeezes two faces onto one head! Auto-crop the left half `[0 .. W/2]` for both BaseColor and Normal.
3. **Hair, Eyebrow & Eyelash Cards (`MA_HairSheet` Dyeing + `1:1` Sibling Alpha + Density Compensation)**:
   - Prefer `Alpha(NoVT)` over placeholder `Alpha`. When a hair instance uses a grayscale `Diffuse` (`*_BC`) with a placeholder `Alpha`, resolve the `1:1` UV-aligned sibling `*_Alpha` / `*_Alpha_NonVT` in the same texture folder, apply power-curve density compensation (`alpha^0.48`, `alphaCutoff ~0.22`) to replace UE5's `DensityOffsetPower` + Dithered TAA, and dye the grayscale strands using the instance's `RootColor` / `TipColor` (linear→sRGB) + `Root` gradient map so black hair stays lush and deep instead of thinning or turning grey.
4. **MetaHuman Refractive Eyes & Complete Appearance Assembly**:
   - For `MA_EyeRefractive` materials (`IrisBaseColor`, `ScleraBaseColor`, `IrisUVRadius`), composite the iris cleanly centered at `(0.5, 0.5)` onto the sclera texture with low roughness (`~0.08`) instead of leaving eyeballs untextured.
   - Always cross-check the game's appearance/outfit DataTable (e.g., `DT_*AppearanceTable`) so every exported skin includes **all** official components: body, Chaos Cloth `*_render` outer robes/skirts/capes, **neck scarf**, **head**, **eyebrow/eyelash cards (`*BrowLashCard*`)**, hair, and hairband.
5. **Part-Weighted LOD Budgets (Never Drop Hero Head/Hair to Distant LOD4)**:
   - Dividing a low total triangle budget evenly across 7–9 parts crushes `Head` and `Hair` down to 5K-tri distant `LOD4`. Always weight budgets by part importance (Head `38K–50K` LOD1/2, Hair `26K–42K` LOD2/3, outer cloths/scarf/brow-lash full `LOD0`), and pair with GameAnatomy-Studio's built-in offline **Studio PMREM IBL + ACESFilmic Tone Mapping** in `m8_art_studio.js`.
