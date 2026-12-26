# Unity Engine Adapter Guide (Mono & IL2CPP — e.g., Indie ARPG / Trails-like / 3D Action)

## Recommended Read-Only Extraction Pipeline
1. **Code & Combat Logic → `_ai_engineering_vault/`**:
   - Mono (`Managed/Assembly-CSharp.dll`): Use REA `inspect_managed_artifact` + `inventory_managed_features` (or `ilspycmd`).
   - IL2CPP (`GameAssembly.dll` + `global-metadata.dat`): Use REA `inspect_il2cpp_metadata` to recover classes/methods/field offsets.
2. **Narrative & Localization → `designer_data/m1_narrative.json` + `dialogue_chunks/`**:
   - Extract `TextAsset` / `Localization` / `ScriptableObject` dialogue tables via `UnityPy` (Python read-only).
3. **Art & Animations → `media/` + `m8_art_animation.json`**:
   - **3D Characters / Bosses / Props**: Export `SkinnedMeshRenderer` + `AnimationClip` to standard **`.glb`** (AssetStudio CLI / Blender headless FBX→GLB).
   - **2D Sprite Characters**: Export `Sprite` + `AnimationClip` keyframes to `media/sprites_2d/<char>/<anim>/fNNN.png`.
   - **Portraits / Icons / UI**: Export `Texture2D` to `media/portraits/`, `media/icons/`, `media/ui/`.
