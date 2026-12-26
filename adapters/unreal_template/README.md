# Unreal Engine Adapter Guide (UE4 / UE5 — e.g., AAA 3D Action / God of War-like PC Ports)

## Recommended Read-Only Extraction Pipeline
1. **Logic & Formulas → `_ai_engineering_vault/`**:
   - Use REA `open_binary` (Ghidra/IDA) for native gameplay modules; inspect `DataTable` / `CurveTable` assets (JSON export via FModel / CUE4Parse) for skill tables, cooldowns, and stat curves.
2. **Narrative & Full Dialogue → `designer_data/m1_narrative.json` + `dialogue_chunks/`**:
   - Parse `.locres` localization archives & dialogue `DataTable` / `DialogueWave` assets into chapter-chunked JSON.
3. **Art & 3D Skeletal Animations → `media/` + `m8_art_animation.json`**:
   - Export `SkeletalMesh` + `AnimSequence` (`PSK`/`PSA` or direct glTF via FModel / Blender batch script) into web-optimized **`.glb`** under `media/models_3d/` (target `< 15 MB` per character with 1K–2K textures for smooth 60fps browser review).
   - Export UI textures, skill icons, and character portraits to `media/icons/` & `media/portraits/`.
