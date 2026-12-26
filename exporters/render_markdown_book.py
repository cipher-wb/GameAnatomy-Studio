"""Render a clean, zero-code Designer Markdown Book from an exported game's designer_data/*.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path


def _read_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def render_book(export_dir: Path) -> None:
    manifest = _read_json(export_dir / "game_manifest.json")
    if not manifest:
        raise SystemExit(f"Missing game_manifest.json in {export_dir}")

    md_dir = export_dir / "markdown_book"
    md_dir.mkdir(parents=True, exist_ok=True)
    title = manifest["title"]

    # Index file
    idx_lines = [
        f"# {title} · 纯策划向全维度拆解全书",
        "",
        f"> **品类**：{manifest.get('genre', '')} · **战斗范式**：`{manifest.get('combat_paradigm', '')}` · **更新日期**：{manifest.get('updated_at', '')}  ",
        "> **阅读说明**：本书面向游戏策划，全程隐藏底层代码、内存地址与二进制术语；需要引擎级复刻蓝图与底层取证时，可打开配套工作台右上角的「工程透视模式」。",
        "",
        "## 模块导航",
        "",
        "| 模块 | 名称 | 当前状态 | 文档链接 |",
        "|---|---|---|---|",
    ]

    mod_files = {
        "m0": "00_总览与鉴戒录.md",
        "m1": "01_剧情与叙事圣经.md",
        "m2": "02_游戏流程与世界推进.md",
        "m3": "03_关卡空间与探索心流.md",
        "m4": "04_核心循环与3C手感.md",
        "m5": "05_技能与战斗设计百科.md",
        "m6": "06_数值与经济节奏.md",
        "m7": "07_外围系统与UIUX.md",
        "m8": "08_美术风格与动作资产.md",
        "m9": "09_音频声景与情绪同步.md",
    }

    for mid in sorted(mod_files):
        minfo = manifest.get("modules", {}).get(mid, {})
        st = minfo.get("status", "planned")
        fname = mod_files[mid]
        idx_lines.append(f"| `{mid.upper()}` | {minfo.get('title', mid)} | {st} | [{fname}](./{fname}) |")

    (md_dir / "00_策划全书目录.md").write_text("\n".join(idx_lines) + "\n", encoding="utf-8")

    # M0
    m0 = _read_json(export_dir / "designer_data/m0_overview.json")
    if m0:
        lines = [f"# {title} · M0 总览与「可抄 vs 时代陷阱」鉴戒录", "", m0["core_pillar_summary"], "", "## MDA 体验漏斗", ""]
        mda = m0["mda_breakdown"]
        lines += ["### 机制层（Mechanics）"] + [f"- {x}" for x in mda["mechanics"]] + [""]
        lines += ["### 动态层（Dynamics）"] + [f"- {x}" for x in mda["dynamics"]] + [""]
        lines += ["### 美学体验层（Aesthetics）"] + [f"- {x}" for x in mda["aesthetics"]] + [""]
        lines += ["## 现代独立游戏借鉴与避坑清单", "", "| 设计项 | 结论 | 分类 | 为何奏效/存在问题 | 现代改编建议 |", "|---|---|---|---|---|"]
        verdict_cn = {"must_adopt": "必抄护城河", "adapt_carefully": "择优改良", "era_trap_avoid": "时代陷阱·避坑"}
        for t in m0["design_takeaways"]:
            lines.append(f"| **{t['title']}** | {verdict_cn.get(t['verdict'], t['verdict'])} | {t['category']} | {t['why_it_works']} | {t['modern_adaptation']} |")
        (md_dir / mod_files["m0"]).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # M1 Narrative Bible
    m1 = _read_json(export_dir / "designer_data/m1_narrative.json")
    if m1:
        ct = m1["core_theme"]
        lines = [
            f"# {title} · M1 剧情与叙事圣经",
            "",
            f"> **一句话主旨**：{ct['logline']}  ",
            f"> **核心思想**：{ct['central_theme']}  ",
            f"> **情感母题**：{ct['emotional_core']}",
            "",
            "## 一、主线纯净版梗概（剥离全部支线）",
            "",
            ct.get("main_story_only_synopsis", ""),
            "",
            "## 二、故事主轴与情绪起伏曲线",
            "",
            "| 顺序 | 章节 | 剧作节拍 | 主/支 | 事件标题 | 情绪分 | 情绪基调 | BGM 切点 | 故事推进与情绪操盘 |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for b in m1["story_beats"]:
            kind = "主线" if b["is_main"] else "支线"
            lines.append(
                f"| {b['order']} | {b['chapter']} | {b['beat_tag']} | {kind} | **{b['title']}** | {b['emotion_score']} | {b.get('emotion_tone', '')} | {b.get('bgm_cue', '')} | {b['summary']}（情绪意图：{b.get('emotional_intent', '')}） |"
            )
        lines += ["", "## 三、主要人物关系清单", "", "| 人物 A | 关系 | 人物 B | 关系说明 |", "|---|---|---|---|"]
        cmap = {c["id"]: c["name"] for c in m1["characters"]}
        for r in m1["relationships"]:
            arrow = "↔" if r.get("bidirectional") else "→"
            lines.append(f"| {cmap.get(r['from_id'], r['from_id'])} | {arrow} **{r['label']}** | {cmap.get(r['to_id'], r['to_id'])} | {r.get('note', '')} |")
        lines += ["", "## 四、人物性格与弧光档案", ""]
        for c in m1["characters"]:
            tags = " / ".join(c.get("personality_tags", []))
            lines += [
                f"### {c['name']}（{c.get('archetype', c['role_tier'])}）",
                f"- **性格标签**：{tags}",
                f"- **性格总结**：{c['personality_summary']}",
                f"- **核心动机**：{c.get('motivation', '')}",
                f"- **人物弧光**：{c.get('character_arc', '')}",
                "",
            ]
        if m1.get("side_quests"):
            lines += ["## 五、支线任务全览（可独立剥离）", "", "| 支线名称 | 开放阶段 | 剧情与世界观价值 | 奖励 |", "|---|---|---|---|"]
            for sq in m1["side_quests"]:
                lines.append(f"| **{sq['title']}** | {sq['available_chapter']} | {sq['summary']}（{sq.get('narrative_value', '')}） | {sq.get('reward', '')} |")
        di = m1.get("dialogue_index", {})
        lines += [
            "",
            "## 六、全量台词库统计",
            f"- 已收录总台词：**{di.get('total_lines', 0)}** 句（主线/关键演出 {di.get('main_lines', 0)} 句，城镇动态对话 {di.get('town_chatter_lines', 0)} 句），按 {len(di.get('chunks', []))} 个章节/场景分片存储，请在离线策划工作台内实时全文检索。",
        ]
        (md_dir / mod_files["m1"]).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # M2 Progression
    m2 = _read_json(export_dir / "designer_data/m2_progression.json")
    if m2:
        lines = [f"# {title} · M2 游戏流程与世界推进", "", m2["progression_summary"], "", "| 序号 | 阶段（耗时） | 抵达地点 | 接触关键 NPC | 当前目标与推进条件 | 阶段高潮 | 解锁与城镇换血 |", "|---|---|---|---|---|---|---|"]
        for ms in m2["milestones"]:
            npcs = "、".join(ms.get("key_npcs", []))
            mins = f"（约{ms['estimated_minutes']}分钟）" if ms.get("estimated_minutes") else ""
            tr = f"；城镇动态：{ms['town_refresh_note']}" if ms.get("town_refresh_note") else ""
            lines.append(f"| {ms['order']} | **{ms['stage_name']}**{mins} | {ms['location']} | {npcs} | {ms['objective']}（触发：{ms['trigger_condition']}） | {ms.get('climax_encounter', '')} | {ms['next_unlock']}{tr} |")
        (md_dir / mod_files["m2"]).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # M3 Level Design
    m3 = _read_json(export_dir / "designer_data/m3_level_design.json")
    if m3:
        lines = [f"# {title} · M3 关卡空间与探索心流", "", m3["design_philosophy"], ""]
        if m3.get("ability_gates"):
            lines += ["## 能力锁钥结构", "", "| 解锁能力 | 获取位置 | 开启的新区域/动线 | 回溯收益 |", "|---|---|---|---|"]
            for g in m3["ability_gates"]:
                lines.append(f"| **{g['ability']}** | {g['acquired_at']} | {g['unlocks']} | {g.get('backtrack_reward', '')} |")
            lines.append("")
        lines += ["## 核心区域空间拓扑与心流", "", "| 区域 | 定位 | 房间/宝箱/存档点 | 空间动线模式 | 标志性机关与节奏 |", "|---|---|---|---|---|"]
        for z in m3["zones"]:
            gims = "、".join(z.get("signature_gimmicks", []))
            lines.append(f"| **{z['name']}** | {z['role']} | {z.get('room_count', '-')}/{z.get('chest_count', '-')}/{z.get('save_points', '-')} | {z['flow_pattern']} | {gims}；{z.get('pacing_notes', '')} |")
        (md_dir / mod_files["m3"]).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # M4 Core Loop & 3C
    m4 = _read_json(export_dir / "designer_data/m4_core_loop_3c.json")
    if m4:
        cl = m4["core_loops"]
        lines = [
            f"# {title} · M4 核心循环与 3C 操作手感",
            "",
            "## 三层核心循环",
            f"- **微观循环（秒级战斗）**：{cl['micro']}",
            f"- **中观循环（迷宫探索）**：{cl['meso']}",
            f"- **宏观循环（章节推进）**：{cl['macro']}",
            "",
            "## 3C 手感拆解",
        ]
        for key, label in [("character", "角色 Character"), ("controls", "操作 Controls"), ("camera", "镜头 Camera")]:
            lines += ["", f"### {label}", "", "| 维度 | 设计规则 | 玩家体感 |", "|---|---|---|"]
            for it in m4["three_c"].get(key, []):
                lines.append(f"| **{it['aspect']}** | {it['design_rule']} | {it['player_feel']} |")
        lines += ["", "## 手感微妙设计精要", ""]
        for fs in m4["feel_secrets"]:
            lines.append(f"- **{fs['name']}**：{fs['mechanism']} → *{fs['why_it_feels_good']}*")
        (md_dir / mod_files["m4"]).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # M5 Combat & Skills
    m5 = _read_json(export_dir / "designer_data/m5_combat_skills.json")
    if m5:
        lines = [f"# {title} · M5 技能与战斗设计百科", "", m5["combat_philosophy"], ""]
        if m5.get("global_rules"):
            lines += ["## 全局战斗铁律", ""]
            for gr in m5["global_rules"]:
                lines.append(f"- **{gr['rule']}**：{gr['explanation']}（设计目的：{gr['design_purpose']}）")
            lines.append("")
        for cb in m5["combatants"]:
            lines += [
                f"## {cb['name']}（{cb.get('subtitle', cb['category'])}）",
                f"- **设计定位**：{cb['role_design_intent']}",
                f"- **基础强度与弱点**：{cb.get('stats_summary', '')} ｜ {cb.get('weaknesses_and_resistances', '')}",
                f"- **AI 行为与阶段逻辑**：{cb.get('ai_behavior_summary', '')}",
                f"- **难度质变**：{cb.get('difficulty_scaling', '')}",
                f"- **核心破解思路**：{cb.get('counterplay_summary', '')}",
                "",
                "| 技能名称 | 类别 | 节奏与范围 | 设计逻辑 | 为什么要这么设计（意图） | 应对策略 |",
                "|---|---|---|---|---|---|",
            ]
            for sk in cb["skills"]:
                m = sk.get("metrics", {})
                fps = m.get("fps", 60) or 60
                timing_parts = []
                if "startup_frames" in m:
                    timing_parts.append(f"前摇 {m['startup_frames']/fps:.2f}s({int(m['startup_frames'])}帧)")
                if "active_frames" in m:
                    timing_parts.append(f"生效 {m['active_frames']/fps:.2f}s({int(m['active_frames'])}帧)")
                if "total_frames" in m:
                    timing_parts.append(f"总长 {m['total_frames']/fps:.2f}s({int(m['total_frames'])}帧)")
                if m.get("range_or_shape"):
                    timing_parts.append(m["range_or_shape"])
                if m.get("damage_rating"):
                    timing_parts.append(f"威力:{m['damage_rating']}")
                timing = " / ".join(timing_parts) or "-"
                lines.append(f"| **{sk['name']}** | {sk['skill_type']} | {timing} | {sk['logic_summary']} | {sk['design_intent']} | {sk.get('counterplay', '')} |")
            lines.append("")
        (md_dir / mod_files["m5"]).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # M6 Economy & Stats
    m6 = _read_json(export_dir / "designer_data/m6_economy_stats.json")
    if m6:
        lines = [f"# {title} · M6 数值与经济节奏", "", m6["pacing_overview"], ""]
        if m6.get("playtime_segments"):
            lines += ["## 全流程推进时长与数值压迫感", "", "| 流程阶段 | 推荐等级 | 累计时长 | 压迫感 | 关键装备/节点 |", "|---|---|---|---|---|"]
            for s in m6["playtime_segments"]:
                lines.append(f"| **{s['stage']}** | {s['target_level']} | {s['cumulative_hours']}h | {s['tension_level']} | {s.get('key_upgrade', '')} |")
            lines.append("")
        if m6.get("progression_curve"):
            lines += ["## Lv 1–60 成长数值里程碑表", "", "| 等级 | 基础 HP | 含武器总攻 | 含盾铠总防 | 升下级需 EXP | 对应流程/Boss 锚点 |", "|---:|---:|---:|---:|---:|---|"]
            for p in m6["progression_curve"]:
                lines.append(f"| Lv {p['level']} | {p['hp']} | {p['atk']} | {p['def']} | {p.get('exp_to_next', '-')} | {p.get('milestone', '')} |")
            lines.append("")
        lines += ["## 通俗数值规则与设计意图", ""]
        for fe in m6["formula_explanations"]:
            lines.append(f"- **{fe['name']}**：`{fe['plain_formula']}` —— {fe['designer_insight']}")
        el = m6["economy_loop"]
        lines += [
            "",
            "## 经济闭环与防逃课设计",
            f"- **核心货币/资源**：{'、'.join(el['currencies'])}",
            "### 主要产出",
        ] + [f"- {x}" for x in el.get("sources", [])] + [
            "### 主要回收",
        ] + [f"- {x}" for x in el.get("sinks", [])] + [
            f"- **防刷防逃课**：{el['anti_exploit_design']}",
        ]
        (md_dir / mod_files["m6"]).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # M7 Systems & UI/UX
    m7 = _read_json(export_dir / "designer_data/m7_systems_ui.json")
    if m7:
        lines = [f"# {title} · M7 外围系统与 UI/UX 信息架构", "", m7["systems_overview"], ""]
        for ms in m7["meta_systems"]:
            lines += [f"### {ms['name']}", f"- **系统目标**：{ms['purpose']}", f"- **核心规则**：{ms['core_rules']}", f"- **驱动钩子**：{ms['progression_hook']}", ""]
        ui = m7.get("ui_ux_architecture", {})
        if ui:
            lines += ["## HUD 信息层级与反馈体验", "### HUD 信息层级"] + [f"- {x}" for x in ui.get("hud_hierarchy", [])] + ["### 视听微反馈（Juice）"] + [f"- {x}" for x in ui.get("feedback_juice", [])]
            if ui.get("menu_flow_notes"):
                lines += ["", f"> **菜单流转与改良建议**：{ui['menu_flow_notes']}"]
        (md_dir / mod_files["m7"]).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # M8 Art & Animation
    m8 = _read_json(export_dir / "designer_data/m8_art_animation.json")
    if m8:
        ad = m8["art_direction"]
        ts = m8["tech_stack_summary"]
        lines = [
            f"# {title} · M8 美术风格、动作特效与技术架构",
            "",
            "## 画风总论",
            ad["style_summary"],
            "",
            "### 视觉支柱",
        ] + [f"- {p}" for p in ad["visual_pillars"]] + [
            "",
            "### 动作与特效表现技法",
        ] + [f"- {v}" for v in ad["vfx_techniques"]] + [
            "",
            "## 技术栈与复刻参考（策划可读版）",
            f"- **渲染与引擎**：{ts['engine_name']} — {ts['rendering_pipeline']}",
            f"- **动作方案**：{ts['animation_approach']}",
            f"- **复刻建议**：{ts['replication_notes']}",
            "",
            f"## 动作资产审查清单（请在离线工作台内交互播放）",
            f"- **3D 模型与骨骼动画**：{len(m8['characters_3d'])} 组",
            f"- **2D 剥离序列帧角色**：{len(m8['characters_2d'])} 组",
        ]
        (md_dir / mod_files["m8"]).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # M9 Audio
    m9 = _read_json(export_dir / "designer_data/m9_audio_soundscape.json")
    if m9:
        lines = [f"# {title} · M9 音频声景与情绪同步", "", m9["audio_direction"], "", "## BGM 情绪切点表", "", "| 曲目 | 出现场景 | 情绪承担职责 |", "|---|---|---|"]
        for t in m9["bgm_tracks"]:
            lines.append(f"| **{t['title']}** | {t['scene_usage']} | {t['emotional_role']} |")
        lines += ["", "## SFX 战斗与交互分层", "", "| 分层 | 代表音效 | 玩法与手感作用 |", "|---|---|---|"]
        for s in m9["sfx_layers"]:
            lines.append(f"| **{s['layer']}** | {'、'.join(s['examples'])} | {s['gameplay_function']} |")
        (md_dir / mod_files["m9"]).write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[OK] Rendered zero-code Designer Markdown Book -> {md_dir}")


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python render_markdown_book.py <export_dir>")
        sys.exit(2)
    render_book(Path(sys.argv[1]))


if __name__ == "__main__":
    main()
