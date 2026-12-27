"""Validate an exported game directory against GameAnatomy-Studio schemas and Zero-Code Purity rules."""
from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path

import jsonschema

FRAMEWORK_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = FRAMEWORK_ROOT / "schemas"

SCHEMA_MAP = {
    "m0": "m0_overview.schema.json",
    "m1": "m1_narrative.schema.json",
    "m2": "m2_progression.schema.json",
    "m3": "m3_level_design.schema.json",
    "m4": "m4_core_loop_3c.schema.json",
    "m5": "m5_combat_skills.schema.json",
    "m6": "m6_economy_stats.schema.json",
    "m7": "m7_systems_ui.schema.json",
    "m8": "m8_art_animation.schema.json",
    "m9": "m9_audio_soundscape.schema.json",
}

# Strict Zero-Code Purity patterns forbidden inside designer-facing JSON & Markdown
FORBIDDEN_CODE_PATTERNS = [
    (re.compile(r"\b0x[0-9a-fA-F]{4,8}\b"), "hex address/constant"),
    (re.compile(r"\bFUN_[0-9a-fA-F]{6,8}\b"), "Ghidra function symbol"),
    (re.compile(r"\bDAT_[0-9a-fA-F]{6,8}\b"), "Ghidra global symbol"),
    (re.compile(r"\+0x[0-9a-fA-F]+\b"), "struct byte offset"),
    (re.compile(r"\b(?:GoActor|GoBoss\d*|GoXx|GoScript|GoLocusSword)\b"), "internal C++ class name"),
    (re.compile(r"\.(?:aso|ef2|ymo|aia|xso|yco|sen|sct|sob)\b", re.I), "raw internal binary extension"),
]


def _scan_zero_code(obj: object, file_label: str, path: str = "", issues: list[str] | None = None) -> list[str]:
    if issues is None:
        issues = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            # Allow vault_ref and media URLs to carry filenames cleanly
            if k in ("vault_ref", "url", "image_url", "avatar_url", "glb_url", "thumbnail_url", "video_clip_url", "audio_url", "file", "data_file"):
                continue
            _scan_zero_code(v, file_label, f"{path}.{k}" if path else k, issues)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _scan_zero_code(item, file_label, f"{path}[{idx}]", issues)
    elif isinstance(obj, str):
        for rx, reason in FORBIDDEN_CODE_PATTERNS:
            m = rx.search(obj)
            if m:
                issues.append(f"[ZERO-CODE VIOLATION] {file_label} @ {path}: found {reason} '{m.group(0)}'")
    return issues


def _collect_media_refs(obj: object, refs: set[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("avatar_url", "image_url", "glb_url", "thumbnail_url", "video_clip_url", "audio_url", "url") and isinstance(v, str) and v.startswith("media/"):
                refs.add(v)
            elif k == "portrait_urls" and isinstance(v, list):
                for p in v:
                    if isinstance(p, str) and p.startswith("media/"):
                        refs.add(p)
            else:
                _collect_media_refs(v, refs)
    elif isinstance(obj, list):
        for item in obj:
            _collect_media_refs(item, refs)


def _inspect_glb_quick(glb_path: Path) -> dict:
    """Read glTF 2.0 GLB binary header for fast animation count & skin joint budget checks."""
    data = glb_path.read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        return {"valid": False, "anims": 0, "skin_joints": 0, "size_kb": 0}
    jlen = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20 : 20 + jlen].decode("utf-8"))
    skin_joints = sum(len(s.get("joints", [])) for s in j.get("skins", []))
    return {
        "valid": True,
        "anims": len(j.get("animations", [])),
        "skin_joints": skin_joints,
        "size_kb": len(data) // 1024,
    }


def _validate_moveset_coverage(export_dir: Path, m5_data: dict | None, m8_data: dict | None, errors: list[str], warnings: list[str]) -> None:
    """Enforce multi-weapon / multi-stance moveset completeness gate when weapon_moveset_inventory.json exists."""
    inv_path = export_dir / "_ai_engineering_vault" / "datasets" / "weapon_moveset_inventory.json"
    if not inv_path.exists():
        return
    inv = json.loads(inv_path.read_text(encoding="utf-8-sig"))
    expected = inv.get("expected_movesets") or []
    if not expected:
        return

    min_cov = float(inv.get("min_coverage_ratio", 0.90))
    m5_combatants = (m5_data or {}).get("combatants", [])
    m8_chars = (m8_data or {}).get("characters_3d", [])

    m5_by_id = {c.get("id", ""): c for c in m5_combatants}
    m8_by_id = {c.get("id", ""): c for c in m8_chars}

    m5_hit, m8_hit = 0, 0
    m5_missing, m8_missing = [], []
    for item in expected:
        mid = item["id"]
        name = item.get("name", mid)
        min_skills = int(item.get("min_skills", 4))
        min_anims = int(item.get("min_anims", 6))
        require_mesh = bool(item.get("require_weapon_mesh", True))

        c5 = m5_by_id.get(mid) or next((c for c in m5_combatants if name in c.get("name", "")), None)
        if c5 and len(c5.get("skills", [])) >= min_skills:
            m5_hit += 1
        else:
            m5_missing.append(f"{name}({mid})")

        c8 = m8_by_id.get(mid) or next((c for c in m8_chars if name in c.get("name", "")), None)
        if c8:
            glb_rel = c8.get("glb_url", "")
            glb_fp = export_dir / glb_rel if glb_rel else None
            if glb_fp and glb_fp.exists():
                info = _inspect_glb_quick(glb_fp)
                if info["valid"] and info["anims"] >= min_anims:
                    m8_hit += 1
                else:
                    m8_missing.append(f"{name}(anims={info['anims']}<{min_anims})")
                if info["skin_joints"] > 1800:
                    warnings.append(f"[3D BLOAT] {glb_rel}: {info['skin_joints']} skin joints (>1800; merge skins & prune facial/static bones)")
                if require_mesh and c8.get("category") == "weapon_moveset" and c8.get("weapon_mesh_attached") is False:
                    errors.append(f"[MOVESET GATE] {mid} ({name}) missing attached 3D weapon mesh in M8 GLB")
            else:
                m8_missing.append(f"{name}(missing GLB)")
        else:
            m8_missing.append(f"{name}({mid})")

    cov5 = m5_hit / len(expected)
    cov8 = m8_hit / len(expected)
    if cov5 < min_cov:
        errors.append(f"[MOVESET GATE] M5 weapon moveset coverage {m5_hit}/{len(expected)} ({cov5:.0%}) < {min_cov:.0%}; missing/thin: {m5_missing[:10]}")
    else:
        print(f"[PASS] M5 weapon moveset coverage: {m5_hit}/{len(expected)} ({cov5:.0%})")

    if cov8 < min_cov:
        errors.append(f"[MOVESET GATE] M8 3D weapon moveset coverage {m8_hit}/{len(expected)} ({cov8:.0%}) < {min_cov:.0%}; missing/thin: {m8_missing[:10]}")
    else:
        print(f"[PASS] M8 3D weapon moveset coverage: {m8_hit}/{len(expected)} ({cov8:.0%})")


def validate_export(export_dir: Path) -> int:
    errors: list[str] = []
    warnings: list[str] = []
    media_refs: set[str] = set()

    manifest_path = export_dir / "game_manifest.json"
    if not manifest_path.exists():
        print(f"[FAIL] Missing {manifest_path}")
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    m_schema = json.loads((SCHEMA_DIR / "game_manifest.schema.json").read_text(encoding="utf-8"))
    try:
        jsonschema.validate(manifest, m_schema)
        print(f"[PASS] game_manifest.json ({manifest['title']} | {manifest['combat_paradigm']})")
    except jsonschema.ValidationError as e:
        errors.append(f"game_manifest.json schema error: {e.message}")

    for mid, minfo in sorted(manifest.get("modules", {}).items()):
        data_file = export_dir / minfo["data_file"]
        status = minfo["status"]
        if status == "planned" and not data_file.exists():
            print(f"[SKIP] {mid} ({status})")
            continue
        if not data_file.exists():
            errors.append(f"{mid}: marked '{status}' but missing {minfo['data_file']}")
            continue
        data = json.loads(data_file.read_text(encoding="utf-8"))
        schema = json.loads((SCHEMA_DIR / SCHEMA_MAP[mid]).read_text(encoding="utf-8"))
        try:
            jsonschema.validate(data, schema)
            print(f"[PASS] {mid} ({status}) -> {minfo['data_file']}")
        except jsonschema.ValidationError as e:
            errors.append(f"{mid} schema error at {list(e.path)}: {e.message}")

        zc_issues = _scan_zero_code(data, minfo["data_file"])
        errors.extend(zc_issues)
        _collect_media_refs(data, media_refs)

    # Validate dialogue chunks exist
    m1_path = export_dir / "designer_data" / "m1_narrative.json"
    if m1_path.exists():
        m1 = json.loads(m1_path.read_text(encoding="utf-8"))
        for ch in m1.get("dialogue_index", {}).get("chunks", []):
            cp = export_dir / ch["file"]
            if not cp.exists():
                errors.append(f"Missing dialogue chunk: {ch['file']}")

    # Validate vault index if present
    vrel = manifest.get("vault_index_file")
    if vrel:
        vp = export_dir / vrel
        if vp.exists():
            vdata = json.loads(vp.read_text(encoding="utf-8"))
            vschema = json.loads((SCHEMA_DIR / "engineering_vault.schema.json").read_text(encoding="utf-8"))
            try:
                jsonschema.validate(vdata, vschema)
                print(f"[PASS] hidden vault -> {vrel} ({len(vdata.get('documents', []))} docs, {len(vdata.get('replication_blueprints', []))} blueprints)")
            except jsonschema.ValidationError as e:
                errors.append(f"vault_index schema error: {e.message}")
        else:
            warnings.append(f"Vault index not found at {vrel}")

    # Validate all referenced media files exist and are non-empty
    missing_media = []
    for rel in sorted(media_refs):
        fp = export_dir / rel
        if not fp.exists() or fp.stat().st_size == 0:
            missing_media.append(rel)
    if missing_media:
        errors.append(f"Missing or empty media files ({len(missing_media)}): {missing_media[:10]}")
    else:
        print(f"[PASS] Media integrity: {len(media_refs)} referenced media assets verified on disk")

    # Validate multi-weapon / multi-stance moveset completeness gate (if inventory exists)
    m5_p = export_dir / "designer_data" / "m5_combat_skills.json"
    m8_p = export_dir / "designer_data" / "m8_art_animation.json"
    m5_obj = json.loads(m5_p.read_text(encoding="utf-8")) if m5_p.exists() else None
    m8_obj = json.loads(m8_p.read_text(encoding="utf-8")) if m8_p.exists() else None
    _validate_moveset_coverage(export_dir, m5_obj, m8_obj, errors, warnings)

    # Scan markdown_book for zero-code purity
    md_dir = export_dir / "markdown_book"
    if md_dir.exists():
        md_leaks = 0
        for md in sorted(md_dir.glob("*.md")):
            txt = md.read_text(encoding="utf-8")
            for rx, reason in FORBIDDEN_CODE_PATTERNS:
                for m in rx.finditer(txt):
                    errors.append(f"[ZERO-CODE VIOLATION] markdown_book/{md.name}: {reason} '{m.group(0)}'")
                    md_leaks += 1
                    if md_leaks > 20:
                        break
        if md_leaks == 0:
            print(f"[PASS] markdown_book zero-code purity ({len(list(md_dir.glob('*.md')))} files)")

    for w in warnings:
        print(f"[WARN] {w}")
    for e in errors[:40]:
        print(f"[FAIL] {e}")
    if len(errors) > 40:
        print(f"... and {len(errors) - 40} more errors.")

    if errors:
        print(f"\nVALIDATION FAILED with {len(errors)} error(s).")
        return 1
    print("\nALL CHECKS PASSED: Schema valid + Zero-Code Purity verified + Media verified!")
    return 0


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python validate_export.py <export_dir>")
        sys.exit(2)
    sys.exit(validate_export(Path(sys.argv[1])))


if __name__ == "__main__":
    main()
