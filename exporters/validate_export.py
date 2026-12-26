"""Validate an exported game directory against GameAnatomy-Studio schemas and Zero-Code Purity rules."""
from __future__ import annotations

import json
import re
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
