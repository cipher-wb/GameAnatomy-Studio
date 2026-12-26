"""Zero-dependency binary glTF (.glb) animation duration auditor.

Reads the embedded JSON chunk of one or more .glb files and prints every animation track's
exact binary duration (accessor.max[0]) to catch FPS scaling mistakes (e.g., 60fps exported at 30fps).

Usage:
    python adapters/common/glb_fps_audit.py <dir_or_glb_file> [--warn-over 20.0]
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path


def read_glb_durations(glb_path: Path) -> list[tuple[str, float]]:
    raw = glb_path.read_bytes()
    if len(raw) < 20:
        return []
    magic, _ver, _total = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF":
        return []
    chunk_len, chunk_type = struct.unpack_from("<I4s", raw, 12)
    if chunk_type != b"JSON":
        return []
    doc = json.loads(raw[20 : 20 + chunk_len].decode("utf-8"))
    accessors = doc.get("accessors", [])
    out: list[tuple[str, float]] = []
    for anim in doc.get("animations", []):
        max_t = 0.0
        for smp in anim.get("samplers", []):
            acc = accessors[smp["input"]]
            if "max" in acc and acc["max"]:
                max_t = max(max_t, float(acc["max"][0]))
        out.append((anim.get("name", "(unnamed)"), round(max_t, 2)))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit actual binary playback durations of GLB animation tracks.")
    ap.add_argument("target", help="Path to a .glb file or a directory of .glb files")
    ap.add_argument("--warn-over", type=float, default=20.0, help="Flag tracks longer than N seconds (default 20.0)")
    ap.add_argument("--max-clips", type=int, default=6, help="Sample clips shown per file (default 6)")
    args = ap.parse_args()

    p = Path(args.target)
    files = [p] if p.is_file() else sorted(p.glob("*.glb"))
    total_clips = 0
    flagged = 0
    for f in files:
        durs = read_glb_durations(f)
        total_clips += len(durs)
        sample = ", ".join(f"{n}={t}s" for n, t in durs[: args.max_clips])
        print(f"  {f.name:36s} | {f.stat().st_size // 1024:5d}KB | {len(durs):3d} clips | {sample}")
        for n, t in durs:
            if t > args.warn_over:
                flagged += 1
                print(f"    [WARN] Long track (> {args.warn_over}s, check FPS scaling): {f.name} :: {n} = {t}s")
    print(f"[AUDIT] Checked {len(files)} GLB file(s), {total_clips} animation track(s), {flagged} warning(s).")


if __name__ == "__main__":
    main()
