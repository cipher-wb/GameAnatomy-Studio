"""Optional ffmpeg helper: batch-slice a long gameplay recording into standard skill clips under media/clips/."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(description="Slice a gameplay recording into per-skill MP4 clips using ffmpeg.")
    ap.add_argument("--video", required=True, help="Source gameplay video (MP4/MKV/OBS recording)")
    ap.add_argument("--timestamps", required=True, help="JSON list of {clip_name, start, end} (HH:MM:SS.ms or seconds)")
    ap.add_argument("--export-dir", required=True, help="Target game export directory")
    args = ap.parse_args()

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("[ERROR] ffmpeg not found in PATH. Install ffmpeg to enable batch clip slicing.")

    clips_dir = Path(args.export_dir) / "media" / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    items = json.loads(Path(args.timestamps).read_text(encoding="utf-8"))

    for item in items:
        out = clips_dir / f"{item['clip_name']}.mp4"
        cmd = [
            ffmpeg, "-y", "-ss", str(item["start"]), "-to", str(item["end"]),
            "-i", str(args.video),
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-movflags", "+faststart", "-an",
            str(out),
        ]
        subprocess.check_call(cmd)
        print(f"[OK] Sliced clip -> {out}")


if __name__ == "__main__":
    main()
