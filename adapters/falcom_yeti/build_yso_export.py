"""Assemble complete, 100% zero-code Ys Origin export package for GameAnatomy-Studio.

Consumes the extracted media manifest from extract_yso_media.py, writes all 10 designer JSONs
(m0..m9), updates game_manifest.json (all 10 modules 'complete') & schema-compliant
_ai_engineering_vault/vault_index.json. Zero personal paths; fully portable via CLI flags.
"""
from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path

from yso_narrative_data import build_yso_m1_narrative
from yso_combat_data import build_yso_m5_combat_skills
from yso_full_modules_data import (
    build_yso_m0_overview,
    build_yso_m2_progression,
    build_yso_m3_level_design,
    build_yso_m4_core_loop_3c,
    build_yso_m6_economy_stats,
    build_yso_m7_systems_ui,
    build_yso_m8_art_animation,
    build_yso_m9_audio_soundscape,
)


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def assemble_yso_export(export_dir: Path) -> None:
    vault_dir = export_dir / "_ai_engineering_vault"
    media_manifest_path = vault_dir / "datasets" / "extracted_media_manifest.json"
    if not media_manifest_path.exists():
        raise FileNotFoundError(f"Run extract_yso_media.py first! Missing {media_manifest_path}")

    media = json.loads(media_manifest_path.read_text(encoding="utf-8"))
    d_chunks = media["dialogue_index"]
    total_lines = sum(c["line_count"] for c in d_chunks)
    main_lines = sum(c["line_count"] for c in d_chunks if c["chapter_type"] == "main")
    side_lines = total_lines - main_lines

    dialogue_index = {
        "total_lines": total_lines,
        "main_lines": main_lines,
        "town_chatter_lines": side_lines,
        "chunks": [
            {
                "id": c["chunk_id"],
                "title": c["title"],
                "category": c["chapter_type"],
                "file": c["file"],
                "line_count": c["line_count"],
            }
            for c in d_chunks
        ],
    }

    ddir = export_dir / "designer_data"
    _write_json(ddir / "m0_overview.json", build_yso_m0_overview())
    _write_json(ddir / "m1_narrative.json", build_yso_m1_narrative(dialogue_index))
    _write_json(ddir / "m2_progression.json", build_yso_m2_progression())
    _write_json(ddir / "m3_level_design.json", build_yso_m3_level_design())
    _write_json(ddir / "m4_core_loop_3c.json", build_yso_m4_core_loop_3c())
    _write_json(ddir / "m5_combat_skills.json", build_yso_m5_combat_skills())
    _write_json(ddir / "m6_economy_stats.json", build_yso_m6_economy_stats())
    _write_json(ddir / "m7_systems_ui.json", build_yso_m7_systems_ui())
    sprites_2d = media["sprites_2d"]
    for sp in sprites_2d:
        if sp.get("category") == "hero":
            sp["category"] = "protagonist"
    _write_json(
        ddir / "m8_art_animation.json",
        build_yso_m8_art_animation(media["galleries"], media["models_3d"], sprites_2d),
    )
    _write_json(ddir / "m9_audio_soundscape.json", build_yso_m9_audio_soundscape(media["bgm_tracks"]))

    # Schema-compliant hidden _ai_engineering_vault/vault_index.json
    vault_index = {
        "vault_version": "1.0.0",
        "target_summary": "Ys Origin (Falcom Yeti Engine v2, PE32 x86, 7,054 Ghidra procedures, 15,945 data.na + 813 data_us.na files, 659 camera zones, 10,576 English dialogue lines)",
        "rea_evidence_ids": [
            "ev_8c26e86ba931722d4b75d2a4119dd32686730b0bb45dcb114cd9ca564ae6a963",
            "ev_90afab9895c79c3b7dc3e1e27ee6a48f713d0e68c6739c3cf0c32ee2498ca2b2",
        ],
        "documents": [
            {"id": "engine_arch_report", "title": "01. Ys Origin 引擎、二进制与 2.5D 渲染架构", "category": "engine", "path": "_ai_engineering_vault/reports/01_engine_and_rendering_arch.md", "summary": "AIA v0x150、XSR v2 字节码、YMO v17 3D 模型、659 镜头区与 DirectX 9 管线实证。"},
            {"id": "three_hero_combat_report", "title": "02. 三主角非对称战斗、动作状态机与 SP 祝福架构", "category": "combat", "path": "_ai_engineering_vault/reports/02_three_hero_combat_and_sp_systems.md", "summary": "优妮卡/雨果/托尔/亚特鲁动作脚本映射、Lv1–60 线性成长与女神像 37 项 SP 商店实证。"},
            {"id": "boss_roster_report", "title": "03. 8 大 3D 巨兽、人形宿敌与达姆之塔 6+1 楼层架构", "category": "boss_ai", "path": "_ai_engineering_vault/reports/03_boss_roster_and_tower_architecture.md", "summary": "EEX 基准 Boss 血攻防表、21 名 Boss 完整清单与 197 间房/143 宝箱/66 神像空间拓扑。"},
            {"id": "rea_overview", "title": "REA Ghidra 二进制全景证据", "category": "rea_evidence", "path": "_ai_engineering_vault/rea_evidence/rea_overview.json", "summary": "7,054 过程、4,819 字符串、SHA-256 哈希与段布局只读取证记录。"},
            {"id": "rea_pe_imports", "title": "REA PE 导入表证据", "category": "rea_evidence", "path": "_ai_engineering_vault/rea_evidence/rea_pe_imports.json", "summary": "19 个系统/图形/音频 DLL 与 350 个导入函数完整清单。"},
        ],
        "replication_blueprints": [
            {
                "id": "bp_three_hero_arpg",
                "system": "三主角非对称动作原型 + 女神像单塔 SP 循环 + 2.5D 巨兽混编架构",
                "target_engines": ["Unity 6 (URP/HDRP)", "Unreal Engine 5 (GAS)"],
                "architecture_notes": "共享零惯性 8 向移动/跳跃/爆气内核，通过数据驱动三套独立战斗原型模块（近战双武器、全向移动射击+浮游炮、极速双爪+变身态）复用单座高塔，辅以 SP 软通货 + 4 矿石硬锁与 2.5D 长焦 30° 混编管线。",
                "reference_path": "_ai_engineering_vault/blueprints/unity_unreal_replication_blueprint.md",
            }
        ],
    }
    _write_json(vault_dir / "vault_index.json", vault_index)

    # Update game_manifest.json with ALL 10 modules complete!
    now_iso = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    manifest = {
        "schema_version": "1.0.0",
        "game_id": "ys_origin",
        "title": "伊苏：起源",
        "original_title": "Ys Origin",
        "release_year": 2006,
        "developer": "Nihon Falcom",
        "genre": "Action RPG / 三主角单塔 2.5D 动作",
        "combat_paradigm": "realtime_action",
        "visual_mode": "2.5d_hybrid",
        "cover_image": "media/screenshots/title_000.png",
        "summary": "《伊苏 I》七百年前的史诗起源：三套彻底非对称战斗主角（优妮卡 / 雨果 / 托尔）× 26 层垂直达姆之塔 × 零城镇女神像 SP 祝福循环 × 15 大巨兽与人形宿敌 Boss 战的全栈零代码策划解剖工作台。",
        "estimated_playtime_hours": {"main_story": 10, "completionist": 25},
        "generated_at": now_iso,
        "vault_index_file": "_ai_engineering_vault/vault_index.json",
        "modules": {
            "m0": {"title": "总览与设计支柱", "status": "complete", "data_file": "designer_data/m0_overview.json"},
            "m1": {"title": "剧情圣经与人物关系", "status": "complete", "data_file": "designer_data/m1_narrative.json"},
            "m2": {"title": "主线推进与流程节奏", "status": "complete", "data_file": "designer_data/m2_progression.json"},
            "m3": {"title": "关卡架构与探索循环", "status": "complete", "data_file": "designer_data/m3_level_design.json"},
            "m4": {"title": "核心循环与3C手感", "status": "complete", "data_file": "designer_data/m4_core_loop_3c.json"},
            "m5": {"title": "战斗体系与技能百科", "status": "complete", "data_file": "designer_data/m5_combat_skills.json"},
            "m6": {"title": "经济数值与成长曲线", "status": "complete", "data_file": "designer_data/m6_economy_stats.json"},
            "m7": {"title": "外围系统与界面交互", "status": "complete", "data_file": "designer_data/m7_systems_ui.json"},
            "m8": {"title": "美术风格与动作工作台", "status": "complete", "data_file": "designer_data/m8_art_animation.json"},
            "m9": {"title": "音频音乐与氛围导演", "status": "complete", "data_file": "designer_data/m9_audio_soundscape.json"},
        },
    }
    _write_json(export_dir / "game_manifest.json", manifest)
    print(f"[OK] Assembled all 10 complete zero-code modules + vault_index + game_manifest -> {export_dir}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--export-dir", required=True)
    args = ap.parse_args()
    assemble_yso_export(Path(args.export_dir))


if __name__ == "__main__":
    main()
