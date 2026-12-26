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
