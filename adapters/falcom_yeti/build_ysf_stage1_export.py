"""Assemble Stage-1 Ys: The Oath in Felghana export package for GameAnatomy-Studio.

Keeps GameAnatomy-Studio 100% portable: accepts --game-dir, --export-dir, and optional --research-vault.
"""
from __future__ import annotations

import argparse
import datetime
import json
import shutil
import struct
from pathlib import Path

from extract_aia_2d_sprites import DEFAULT_SPRITE_ROSTER, DIR_NAMES, extract_all_2d_sprites
from extract_art_galleries import extract_galleries
from extract_audio_bgm import extract_bgm_tracks
from extract_dialogue_cn import REGION_TITLES, extract_all_dialogues
from extract_ymo_3d_glb import DEFAULT_3D_ROSTER, extract_all_3d_models
from ysf_combat_designer_data import build_m5_combat_skills
from ysf_full_modules_data import (
    build_m0_overview_full,
    build_m2_progression_full,
    build_m3_level_design_full,
    build_m4_core_loop_3c_full,
    build_m6_economy_stats_full,
    build_m7_systems_ui_full,
    build_m9_audio_soundscape_full,
)
from ysf_narrative_and_design_data import build_m1_narrative


def _scan_existing_dialogue_index(export_dir: Path) -> dict | None:
    chunks_dir = export_dir / "designer_data" / "dialogue_chunks"
    if not chunks_dir.exists():
        return None
    files = sorted(chunks_dir.glob("*.json"))
    if not files:
        return None
    chunks = []
    total = main_cnt = town_cnt = 0
    for f in files:
        rows = json.loads(f.read_text(encoding="utf-8"))
        reg = f.stem.upper()
        title, cat = REGION_TITLES.get(reg, (f"区域 {reg}", "main"))
        chunks.append({
            "id": f.stem,
            "title": title,
            "category": cat,
            "file": f"designer_data/dialogue_chunks/{f.name}",
            "line_count": len(rows),
        })
        total += len(rows)
        for r in rows:
            if r.get("is_town_chatter"):
                town_cnt += 1
            else:
                main_cnt += 1
    return {"total_lines": total, "main_lines": main_cnt, "town_chatter_lines": town_cnt, "chunks": chunks}


def _scan_existing_2d(export_dir: Path) -> list[dict]:
    out = []
    sp_root = export_dir / "media" / "sprites_2d"
    for cid, name, cat, _, anim_names, dirs_pref in DEFAULT_SPRITE_ROSTER:
        cdir = sp_root / cid
        if not cdir.exists():
            continue
        order_map = {aid: idx for idx, aid in enumerate(anim_names.keys())}
        dir_rank = {d: idx for idx, d in enumerate(dirs_pref)}
        parsed_dirs = []
        for adir in cdir.iterdir():
            if not adir.is_dir():
                continue
            pngs = sorted(adir.glob("f*.png"))
            if not pngs:
                continue
            parts = adir.name.split("_d")
            aid = int(parts[0][1:]) if parts[0].startswith("a") and parts[0][1:].isdigit() else 0
            d_idx = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
            parsed_dirs.append((order_map.get(aid, 10000), aid, dir_rank.get(d_idx, 99), d_idx, adir, pngs))
        parsed_dirs.sort(key=lambda x: (x[0], x[1], x[2], x[3]))

        anims = []
        thumb = ""
        fw, fh = 128, 128
        for _, aid, _, d_idx, adir, pngs in parsed_dirs:
            dir_lbl = DIR_NAMES[d_idx % 8]
            rel0 = f"media/sprites_2d/{cid}/{adir.name}/{pngs[0].name}"
            if aid == 0 and d_idx == (dirs_pref[0] if dirs_pref else 6):
                thumb = rel0
                from PIL import Image
                with Image.open(pngs[0]) as im:
                    fw, fh = im.size
            elif not thumb:
                thumb = rel0
                from PIL import Image
                with Image.open(pngs[0]) as im:
                    fw, fh = im.size
            anims.append({
                "id": adir.name,
                "name": anim_names.get(aid, f"动作序列 #{aid}"),
                "direction": dir_lbl,
                "fps": 15 if aid >= 256 else 12,
                "loop": aid in (0, 1, 2),
                "frames": [{"url": f"media/sprites_2d/{cid}/{adir.name}/{p.name}", "duration_ticks": 4 if aid >= 256 else 5, "tag": f"动作#{aid} · 帧 {i+1}/{len(pngs)}"} for i, p in enumerate(pngs)],
            })
        if anims:
            out.append({
                "id": cid,
                "name": name,
                "category": cat,
                "thumbnail_url": thumb,
                "frame_width": fw,
                "frame_height": fh,
                "notes": f"严格对照原版动作脚本全量剥离（共 {len(anims)} 条可逐帧播停序列）",
                "animations": anims,
            })
    return out


def _read_glb_stats(glb_path: Path) -> tuple[int, int, list[dict]]:
    raw = glb_path.read_bytes()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    verts = 0
    tris = 0
    for m in gltf.get("meshes", []):
        for p in m.get("primitives", []):
            pa = p.get("attributes", {}).get("POSITION")
            ia = p.get("indices")
            if pa is not None:
                verts += gltf["accessors"][pa]["count"]
            if ia is not None:
                tris += gltf["accessors"][ia]["count"] // 3
    anims = []
    for a in gltf.get("animations", []):
        aname = a.get("name", "Anim")
        anims.append({"name": aname, "clip_name": aname})
    return verts, tris, anims


def _scan_existing_3d(export_dir: Path) -> list[dict]:
    out = []
    m_root = export_dir / "media" / "models_3d"
    for mid, name, cat, _, _, notes in DEFAULT_3D_ROSTER:
        fp = m_root / f"{mid}.glb"
        if not fp.exists():
            continue
        verts, tris, anims = _read_glb_stats(fp)
        out.append({
            "id": mid,
            "name": name,
            "category": cat,
            "glb_url": f"media/models_3d/{mid}.glb",
            "mesh_stats": f"{verts} 顶点 · {tris} 三角面 · {len(anims)} 条可播动作轨道",
            "notes": notes,
            "animations": anims,
        })
    return out


def build_m8_art_animation(galleries: dict, chars_3d: list[dict], chars_2d: list[dict]) -> dict:
    return {
        "art_direction": {
            "style_summary": "「明快古典奇幻 × 2.5D 立体融合美学」：以高饱和度温暖阳光城镇与高对比度魔幻地牢交替塑形；场景、建筑与巨型 Boss 采用低多边形手绘贴图 3D 展现空间纵深，主角与人形角色采用精细预渲染 8 向 2D 精灵保证高速动作轮廓的极致清晰度。",
            "visual_pillars": [
                "2.5D 融合魔术：2D 角色实时采样 3D 场景烘焙光照贴图，并配合遮挡半暗剪影与动态血/湿脚印彻底消除贴片违和感",
                "高对比轮廓可读性：无论场景多华丽，主角红发白披风与敌方高饱和弹幕永远拥有最高视觉优先级",
                "鲜明区域色彩剧本（Color Script）：翠绿阳光小镇 → 土黄采石场 → 炽红熔岩 → 冰蓝雪山 → 暗紫哥特城堡，每进入新区域一眼切换心理基调",
            ],
            "color_palettes": [
                {"zone": "雷德蒙特镇（安全温暖）", "mood": "田园阳光与木石烟火气", "colors": ["#5da354", "#e3c07d", "#8d5b3e", "#4b90c8", "#f5ebd3"]},
                {"zone": "提格雷采石场 & 遗迹", "mood": "幽深矿道与古文明神秘感", "colors": ["#6e5c47", "#3d352e", "#d48a3b", "#4f7a8a", "#c4b092"]},
                {"zone": "熔岩地带（绝境压迫）", "mood": "炽热高温与岩浆警示", "colors": ["#d9381e", "#ff9124", "#3b1d1a", "#782b23", "#ffd261"]},
                {"zone": "艾尔达姆雪山与冰穴", "mood": "凛冽清冷与晶莹透光", "colors": ["#cfe9f7", "#5aa0d6", "#23395d", "#87c4e8", "#f4f9fc"]},
                {"zone": "巴雷斯坦城 & 杰诺斯岛", "mood": "恢弘哥特悲壮与暗黑魔神", "colors": ["#3c2a4d", "#8c2d5c", "#1b1624", "#d9a441", "#7c65a8"]},
            ],
            "vfx_techniques": [
                "丝带轨迹刀光：沿剑尖实时生成平滑渐变拖尾，将高速挥剑的节奏与攻击范围直观留在视网膜上",
                "预警优先的光效层级：Boss 蓄力先出高亮度中心聚光/地面阴影圈，再爆发实心判定体，确保 0.3 秒内读懂威胁",
                "非对称打击反馈：受击方微卡顿 + 爆发火花 + 轻震屏，无需复杂粒子堆砌即可做出极脆的刀刀入肉感",
            ],
        },
        "tech_stack_summary": {
            "engine_name": "Falcom 自研 2.5D 动作引擎（固定 60Hz 逻辑帧）",
            "rendering_pipeline": "采用 14 桶分层渲染架构，将 3D 场景静态烘焙光照、透明水体、3D 巨型 Boss 骨骼网格与 2D 精灵实体无缝合批，并通过 26° 窄视场长焦镜头消除边缘畸变。",
            "animation_approach": "双轨动作体系：巨型 Boss 与建筑机关采用 3D 骨骼关键帧网格驱动；主角与人形 Boss 采用 8 方向 2D 序列帧图集配合脚本时间轴精准驱动每一帧的移动、刀光、音效与伤害判定。",
            "vfx_pipeline": "独立粒子/投射物特效容器统一管理生命周期、球形/胶囊攻击范围、追踪拐角与命中即消规则，所有 Boss 复杂弹幕均复用同一套轻量驱动器。",
            "replication_notes": "在现代 Unity 6 (URP) / Unreal 5 中复刻时，强烈建议用固定 60Hz 物理步进 + 3D 低模/风格化 PBR 场景 + 自定义 Trail 刀光 + 统一投射物状态机还原核心手感；若是纯 3D 动作游戏（如战神/黎轨），可将 2D 序列帧轨替换为 3D Animator + 动画事件帧表，完全沿用同一套时间轴设计理念。",
            "vault_ref": "engine_arch_report",
        },
        "galleries": galleries,
        "characters_3d": chars_3d,
        "characters_2d": chars_2d,
    }


def sync_hidden_engineering_vault(export_dir: Path, research_vault: Path | None) -> None:
    vault_dir = export_dir / "_ai_engineering_vault"
    rep_dir = vault_dir / "reports"
    ds_dir = vault_dir / "datasets"
    bp_dir = vault_dir / "blueprints"
    for d in (rep_dir, ds_dir, bp_dir):
        d.mkdir(parents=True, exist_ok=True)

    docs_index = []
    if research_vault and research_vault.exists():
        # Copy engineering markdown reports & boss volumes cleanly into hidden vault
        copy_docs = [
            ("engine_arch_report", "01 引擎底层与 2.5D 渲染镜头碰撞架构", "引擎架构", research_vault / "docs/01_引擎底层与2.5D渲染镜头碰撞架构.md", "60Hz 主循环、14 桶渲染、2.5D 融合技与碰撞拓扑实证"),
            ("combat_feel_report", "02 战斗手感与微妙设计代码级拆解", "战斗底层", research_vault / "docs/02_战斗手感与微妙设计代码级拆解.md", "二次跳跃、3D 空间土狼、非对称顿帧、爆气双分支与六档难度汇编核验"),
            ("boss_ai_overview", "03 Boss 与小怪 AI 状态机总论", "AI 状态机", research_vault / "docs/03_Boss与小怪AI状态机拆解.md", "18 Boss 双轨架构、伤害公式、DDA 怜悯与 68 种小怪追踪"),
            ("economy_report", "04 数值装备成长与投放全表拆解", "数值公式", research_vault / "docs/04_数值装备成长与投放全表拆解.md", "精确 x87 伤害公式、橡皮筋 EXP、90 道具与 1,514 刷怪实例"),
            ("level_script_report", "05 关卡拓扑与剧情 Flag 状态机拆解", "关卡与脚本", research_vault / "docs/05_关卡拓扑与剧情Flag状态机拆解.md", "145 指令协程 VM、512 Flag 总线与 231 房间拓扑"),
            ("unity6_replication", "06 Unity 6 独立游戏复刻架构对照", "引擎复刻", research_vault / "docs/06_Unity6独立游戏复刻架构对照.md", "Yeti 引擎到 Unity 6.7 LTS URP 的模块映射与原型工程说明"),
            ("boss_vol1", "全 Boss 代码级拆解 · 卷一（杜兰1/艾尔菲尔/切斯特1&2）", "Boss 代码拆解", research_vault / "docs/bosses/01_序章与采石场_杜兰1_艾尔菲尔_切斯特1与2.md", "845 行逐帧 ASO/EF2/x86 核验"),
            ("boss_vol2", "全 Boss 代码级拆解 · 卷二（基伦/加尔瓦/伊斯特西瓦）", "Boss 代码拆解", research_vault / "docs/bosses/02_矿山与废墟_基伦_加尔瓦_伊斯特西瓦.md", "534 行含 32 块翻转石桥与三线并发拆解"),
            ("boss_vol3", "全 Boss 代码级拆解 · 卷三（里加提/吉尔迪亚斯/死神法雷昂）", "Boss 代码拆解", research_vault / "docs/bosses/03_雪山与神殿_里加提三连星_吉尔迪亚斯_死神法雷昂.md", "579 行含三连星战术寄存器与冰龙 9 部位铠甲"),
            ("boss_vol4", "全 Boss 代码级拆解 · 卷四（舒蒂尔格/吉尔杜罗斯/加兰德1&2）", "Boss 代码拆解", research_vault / "docs/bosses/04_巴雷斯坦城_舒蒂尔格_吉尔杜罗斯_加兰德1与2.md", "552 行含 240° 巨盾与双层反制护盾真相"),
            ("boss_vol5", "全 Boss 代码级拆解 · 卷五（杜兰2/加尔巴兰）", "Boss 代码拆解", research_vault / "docs/bosses/05_杰诺斯岛与终战_杜兰2_加尔巴兰.md", "637 行含 35 子部位、浮游炮与三阶段双臂并发"),
            ("boss_vol6", "全 Boss 代码级拆解 · 卷六（贝尔哈特/黑皮卡多）", "Boss 代码拆解", research_vault / "docs/bosses/06_隐藏Boss_贝尔哈特_黑皮卡多.md", "447 行含剑圣双轨 Boost 与黑皮卡多四大偷师原型"),
        ]
        for did, title, cat, src, summary in copy_docs:
            if src.exists():
                dst = rep_dir / src.name
                shutil.copy2(src, dst)
                docs_index.append({"id": did, "title": title, "category": cat, "path": f"reports/{src.name}", "summary": summary})

        for ds_name in ["combat_constants.json", "boss_catalog.json", "ef2_hitbox_catalog.json", "progression_curve.json", "world_topology.json", "story_flags.json"]:
            src = research_vault / "extracted_data" / ds_name
            if src.exists():
                shutil.copy2(src, ds_dir / ds_name)

    # Write AI-focused combat replication blueprint
    bp_file = bp_dir / "combat_replication_blueprint.md"
    bp_file.write_text(
        """# Combat & 3C Replication Blueprint (For AI & Gameplay Programmers)

## 1. Fixed 60Hz Core Simulation
- Lock `Time.fixedDeltaTime = 1f / 60f` (Unity) or fixed 60Hz substep (Unreal/Godot).
- Separate visual interpolation from deterministic 60Hz hitbox/animation ticks.

## 2. Player 3C & Game Feel Implementation
- **Zero-Inertia Ground Movement**: Instant velocity assignment on input, ±68° corner micro-slide sweep.
- **Quadratic Non-Linear Jump**: `vy_eff = max(-0.65, 0.5 * (vy + 4.905 * |vy| * vy))` with trapezoidal integration.
- **3D Spatial Coyote Ellipsoid**: Allow jump when `dx^2 + (2*dy)^2 + dz^2 < 0.4725^2` + `< 0.4u` pre-land jump buffer.
- **Asymmetric Hitstop**: 0f attacker pause, +1f target pause + sword trail + micro screen shake.
- **Magic Afterimage Cooldown**: Instant 3f invincibility on cast; drain MP bar first, begin MP regeneration only after afterimage bar finishes decaying.
- **Hurtbox Generosity**: Shrink player hurtbox radius to ~67% of terrain collision capsule for crisp bullet grazing.

## 3. Boss Architecture (Dual-Track)
- **Humanoid / Mobile Bosses**: Data-driven frame script (Startup → Telegraph → Active Hitbox/Projectile → Recovery) + hit-count circuit breaker (e.g., 3-hit teleport / 6-hit guard counter) to eliminate stun-lock cheese.
- **Giant / Multi-Part Bosses**: Concurrent sub-FSMs (e.g., Left Arm / Right Arm / Body) + independent part resistance tables + arena state machines (flippable bridge tiles / destructible ice floor).
- **Projectile Driver**: Unified parameterized driver supporting straight, accelerating, gravity-bouncing (reflectable by sword!), horizontal-locked homing vs 3D homing, and radial rings.

## 4. Verified Data Reference
- See `datasets/combat_constants.json`, `datasets/boss_catalog.json`, and `datasets/ef2_hitbox_catalog.json` inside this hidden vault for exact verified constants.
""",
        encoding="utf-8",
    )
    docs_index.insert(0, {"id": "combat_blueprint", "title": "核心战斗与 3C 复刻架构蓝图（供 AI / 程序直接实现）", "category": "复刻蓝图", "path": "blueprints/combat_replication_blueprint.md", "summary": "面向 Unity 6 / Unreal / Godot 的 1:1 手感与 Boss 状态机复刻规范"})

    vault_index = {
        "vault_version": "1.0.0",
        "target_summary": "《伊苏：菲尔盖纳之誓约》Steam DX9 原版全量只读静态取证仓（3,359 反编译函数 + 400 EF2 碰撞目录 + 14 套 Boss ASO 反汇编 + 完整 18 Boss 代码级专题报告 + Unity 6 复刻蓝图）。",
        "rea_evidence_ids": ["ev_f6fbe3324379e8682af397d9a92f27e4945ad8349b044e426549d76fd57e4664"],
        "documents": docs_index,
        "replication_blueprints": [
            {
                "id": "bp_combat_3c",
                "system": "高速 3C 移动、二次跳跃、非对称顿帧与爆气战斗核心",
                "target_engines": ["Unity 6 (URP)", "Unreal Engine 5", "Godot 4"],
                "architecture_notes": "60Hz 确定性帧时钟 + 二次曲线跳跃 + 3D 空间土狼椭球 + 残影冷却魔法 + 爆气招式表切换，所有数值可直接读取 datasets/combat_constants.json。",
                "reference_path": "blueprints/combat_replication_blueprint.md",
            },
            {
                "id": "bp_boss_fsm",
                "system": "双轨 Boss 状态机、受击计数熔断与统一弹幕驱动器",
                "target_engines": ["Unity 6 (URP)", "Unreal Engine 5", "Godot 4"],
                "architecture_notes": "拆分为人形时间轴脚本轨与巨型多部位并发状态机轨，搭配参数化弹幕驱动与可弹反投射物接口，完整案例见 reports/ 下 6 卷 Boss 拆解。",
                "reference_path": "reports/03_Boss与小怪AI状态机拆解.md",
            },
        ],
    }
    (vault_dir / "vault_index.json").write_text(json.dumps(vault_index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Synced hidden _ai_engineering_vault ({len(docs_index)} archived engineering docs & blueprints)")


def assemble_stage1(game_dir: Path, export_dir: Path, research_vault: Path | None, re_extract: bool = False) -> None:
    d_idx = None if re_extract else _scan_existing_dialogue_index(export_dir)
    if not d_idx:
        d_idx = extract_all_dialogues(game_dir, export_dir)

    galleries = extract_galleries(game_dir, export_dir) if re_extract or not (export_dir / "media/portraits/t_200a.png").exists() else extract_galleries(game_dir, export_dir)
    chars_2d = extract_all_2d_sprites(game_dir, export_dir) if re_extract else _scan_existing_2d(export_dir)
    chars_3d = extract_all_3d_models(game_dir, export_dir) if re_extract else _scan_existing_3d(export_dir)
    bgm_tracks = extract_bgm_tracks(game_dir, export_dir)

    ddir = export_dir / "designer_data"
    ddir.mkdir(parents=True, exist_ok=True)

    # Write ALL 10 complete zero-code designer modules
    m0 = build_m0_overview_full()
    m1 = build_m1_narrative(d_idx)
    m2 = build_m2_progression_full()
    m3 = build_m3_level_design_full()
    m4 = build_m4_core_loop_3c_full()
    m5 = build_m5_combat_skills()
    m6 = build_m6_economy_stats_full()
    m7 = build_m7_systems_ui_full()
    m8 = build_m8_art_animation(galleries, chars_3d, chars_2d)
    m9 = build_m9_audio_soundscape_full(bgm_tracks)

    module_payloads = {
        "m0_overview.json": m0,
        "m1_narrative.json": m1,
        "m2_progression.json": m2,
        "m3_level_design.json": m3,
        "m4_core_loop_3c.json": m4,
        "m5_combat_skills.json": m5,
        "m6_economy_stats.json": m6,
        "m7_systems_ui.json": m7,
        "m8_art_animation.json": m8,
        "m9_audio_soundscape.json": m9,
    }
    for fname, payload in module_payloads.items():
        (ddir / fname).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # Sync hidden vault
    sync_hidden_engineering_vault(export_dir, research_vault)

    # Update manifest (ALL 10 MODULES COMPLETE!)
    manifest = {
        "schema_version": "1.0.0",
        "game_id": "ys_oath_in_felghana",
        "title": "伊苏：菲尔盖纳之誓约",
        "original_title": "Ys: The Oath in Felghana",
        "developer": "Nihon Falcom",
        "release_year": 2005,
        "genre": "高速动作角色扮演 (ARPG)",
        "sub_genres": ["2.5D 动作", "微银河城探索", "节奏型 Boss 战"],
        "visual_mode": "2.5d_hybrid",
        "combat_paradigm": "realtime_action",
        "estimated_playtime_hours": {"main_story": 11.7, "main_plus_sides": 14.0, "completionist": 26.0},
        "cover_image": "media/screenshots/title_000.png",
        "summary": "全 10 大策划模块 100% 完备典藏导出包：涵盖 M0 现代立项 14 条鉴戒、M1 16 角色 46 表情 / 22 关系网 / 22 幕剧本直连与 3,784 句中文台词、M2 14 阶段推进链、M3 12 项能力锁与 231 房拓扑、M4 3C 与 10 大手感精要、M5 主角+18 Boss 共 73 项技能一键播招、M6 全 60 级成长曲线与 94.8% 矿石经济账、M7 8 大外围系统、M8 14 位 2D + 21 组 3D 模型与 5 大实景地形、M9 20 首无缝循环实机 BGM 试听，以及物理隔离的隐藏复刻仓。",
        "updated_at": datetime.date.today().isoformat(),
        "modules": {
            "m0": {"title": "M0 总览与鉴戒录", "status": "complete", "data_file": "designer_data/m0_overview.json", "highlight": f"MDA 全解 + {len(m0['design_takeaways'])} 条必抄与避坑立项定论"},
            "m1": {"title": "M1 剧情与叙事圣经", "status": "complete", "data_file": "designer_data/m1_narrative.json", "highlight": f"16 角色 46 表情差分 + 22 关系连线 + 22 幕情绪轴（直连剧本）+ {d_idx['total_lines']} 句台词"},
            "m2": {"title": "M2 游戏流程与推进", "status": "complete", "data_file": "designer_data/m2_progression.json", "highlight": f"{len(m2['milestones'])} 阶段全流程推进链 + 每阶段城镇动态换血"},
            "m3": {"title": "M3 关卡空间与心流", "status": "complete", "data_file": "designer_data/m3_level_design.json", "highlight": f"{len(m3['ability_gates'])} 组能力锁钥 + {len(m3['zones'])} 大区域 231 房空间拓扑图"},
            "m4": {"title": "M4 核心循环与 3C", "status": "complete", "data_file": "designer_data/m4_core_loop_3c.json", "highlight": f"三层循环 + 446 镜头区黄金参数 + {len(m4['feel_secrets'])} 项手感精要"},
            "m5": {"title": "M5 技能与战斗设计", "status": "complete", "data_file": "designer_data/m5_combat_skills.json", "highlight": f"主角 9 大核心招式 + 18 Boss 共 {sum(len(c['skills']) for c in m5['combatants'])} 项技能（一键播真实动作）"},
            "m6": {"title": "M6 数值与经济节奏", "status": "complete", "data_file": "designer_data/m6_economy_stats.json", "highlight": "10 段时长压迫表 + Lv1–60 互动曲线 + 94.8% 矿石与翻倍通胀账"},
            "m7": {"title": "M7 外围系统与 UI/UX", "status": "complete", "data_file": "designer_data/m7_systems_ui.json", "highlight": f"{len(m7['meta_systems'])} 大外围系统全解 + HUD 布局蓝图与 Juice"},
            "m8": {"title": "M8 美术与动作工作台", "status": "complete", "data_file": "designer_data/m8_art_animation.json", "highlight": f"主角置顶 · {len(chars_2d)} 位核验 2D 角色 + {len(chars_3d)} 组 3D 模型与 5 大实景地形"},
            "m9": {"title": "M9 音频声景与情绪", "status": "complete", "data_file": "designer_data/m9_audio_soundscape.json", "highlight": f"{len(bgm_tracks)} 首原声 BGM 实机试听（含无缝循环点）+ {len(m9['sfx_layers'])} 层 SFX"},
        },
        "vault_index_file": "_ai_engineering_vault/vault_index.json",
    }
    (export_dir / "game_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Assembled complete Stage-1 YsF export -> {export_dir}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game-dir", required=True)
    ap.add_argument("--export-dir", required=True)
    ap.add_argument("--research-vault", default="")
    ap.add_argument("--re-extract", action="store_true")
    args = ap.parse_args()
    rv = Path(args.research_vault) if args.research_vault else None
    assemble_stage1(Path(args.game_dir), Path(args.export_dir), rv, args.re_extract)


if __name__ == "__main__":
    main()
