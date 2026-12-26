"""Initialize a clean, decoupled external game export folder for GameAnatomy-Studio."""
from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path

FRAMEWORK_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_MODULES = {
    "m0": {"title": "M0 总览与鉴戒录", "status": "planned", "data_file": "designer_data/m0_overview.json"},
    "m1": {"title": "M1 剧情与叙事圣经", "status": "planned", "data_file": "designer_data/m1_narrative.json"},
    "m2": {"title": "M2 游戏流程与推进", "status": "planned", "data_file": "designer_data/m2_progression.json"},
    "m3": {"title": "M3 关卡空间与心流", "status": "planned", "data_file": "designer_data/m3_level_design.json"},
    "m4": {"title": "M4 核心循环与 3C", "status": "planned", "data_file": "designer_data/m4_core_loop_3c.json"},
    "m5": {"title": "M5 技能与战斗设计", "status": "planned", "data_file": "designer_data/m5_combat_skills.json"},
    "m6": {"title": "M6 数值与经济节奏", "status": "planned", "data_file": "designer_data/m6_economy_stats.json"},
    "m7": {"title": "M7 外围系统与 UI/UX", "status": "planned", "data_file": "designer_data/m7_systems_ui.json"},
    "m8": {"title": "M8 美术与动作工作台", "status": "planned", "data_file": "designer_data/m8_art_animation.json"},
    "m9": {"title": "M9 音频声景与情绪", "status": "planned", "data_file": "designer_data/m9_audio_soundscape.json"},
}


def create_export(out_dir: Path, game_id: str, title: str, paradigm: str, genre: str, visual_mode: str) -> None:
    for sub in [
        "designer_data/dialogue_chunks",
        "media/portraits",
        "media/icons",
        "media/ui",
        "media/screenshots",
        "media/vfx",
        "media/models_3d",
        "media/sprites_2d",
        "media/audio",
        "media/clips",
        "markdown_book",
        "_ai_engineering_vault/rea_evidence",
        "_ai_engineering_vault/reports",
        "_ai_engineering_vault/datasets",
        "_ai_engineering_vault/blueprints",
    ]:
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    manifest = {
        "schema_version": "1.0.0",
        "game_id": game_id,
        "title": title,
        "original_title": title,
        "developer": "",
        "release_year": 0,
        "genre": genre,
        "sub_genres": [],
        "visual_mode": visual_mode,
        "combat_paradigm": paradigm,
        "estimated_playtime_hours": {"main_story": 0, "main_plus_sides": 0, "completionist": 0},
        "cover_image": "",
        "summary": "",
        "updated_at": datetime.date.today().isoformat(),
        "modules": DEFAULT_MODULES,
        "vault_index_file": "_ai_engineering_vault/vault_index.json",
    }
    manifest_path = out_dir / "game_manifest.json"
    if not manifest_path.exists():
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # Pure-ASCII relative launcher with CRLF so Windows cmd.exe never trips on UTF-8/GBK Chinese paths
    bat = (
        "@echo off\r\n"
        "setlocal\r\n"
        "set \"SCRIPT_DIR=%~dp0\"\r\n"
        "for %%I in (\"%SCRIPT_DIR%..\") do set \"EXPORTS_DIR=%%~fI\"\r\n"
        "for %%I in (\"%SCRIPT_DIR%..\\..\\GameAnatomy-Studio\\workbench\\server\\serve.py\") do set \"REL_SERVE=%%~fI\"\r\n"
        "set \"SERVE_PY=%GAME_ANATOMY_STUDIO%\\workbench\\server\\serve.py\"\r\n"
        "if not exist \"%SERVE_PY%\" set \"SERVE_PY=%REL_SERVE%\"\r\n"
        "if not exist \"%SERVE_PY%\" (\r\n"
        "  echo [ERROR] Cannot find GameAnatomy-Studio serve.py.\r\n"
        "  echo Expected: %REL_SERVE%\r\n"
        "  echo Or set environment variable GAME_ANATOMY_STUDIO to your framework directory.\r\n"
        "  pause\r\n"
        "  exit /b 1\r\n"
        ")\r\n"
        f"echo Starting GameAnatomy-Studio Workbench for {game_id}...\r\n"
        f"python -u \"%SERVE_PY%\" --library \"%EXPORTS_DIR%\" --default-game \"{game_id}\" --open\r\n"
        "pause\r\n"
    )
    (out_dir / "启动策划工作台.bat").write_bytes(bat.encode("ascii"))
    print(f"[OK] Export skeleton ready at: {out_dir}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Create a decoupled game export directory.")
    ap.add_argument("--out", required=True, help="Output directory for this game export")
    ap.add_argument("--id", required=True, help="Slug ID (lowercase letters, digits, _ or -)")
    ap.add_argument("--title", required=True, help="Display title")
    ap.add_argument(
        "--paradigm",
        default="realtime_action",
        choices=["realtime_action", "turn_based_at", "hybrid_action_turn", "strategy_tactics"],
    )
    ap.add_argument("--genre", default="动作角色扮演 (ARPG)")
    ap.add_argument(
        "--visual-mode",
        default="2.5d_hybrid",
        choices=["2d_sprite", "2.5d_hybrid", "3d_stylized", "3d_pbr_aaa"],
    )
    args = ap.parse_args()
    create_export(Path(args.out), args.id, args.title, args.paradigm, args.genre, args.visual_mode)


if __name__ == "__main__":
    main()
