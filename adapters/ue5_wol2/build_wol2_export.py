"""Master 10-Module Designer Export Builder for Wizard of Legend 2 (UE 5.4).

Generates all 10 schema-compliant, 100% zero-code designer JSON modules (m0..m9)
plus updated game_manifest.json from verified extracted media & datasets.
Zero hardcoded personal paths or copyrighted assets in this repository.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from build_m0_m2_m3_m4_m6_m7 import build_m0, build_m2, build_m3, build_m4, build_m6, build_m7
from build_m1_m5 import build_m1, build_m5


def _file_size_dims(fp: Path) -> str:
    try:
        from PIL import Image
        with Image.open(fp) as im:
            return f"{im.width}×{im.height}"
    except Exception:
        return ""


def build_m8(export_dir: Path, media_manifest: dict[str, Any], anim_manifest: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    media = export_dir / "media"

    # 1. Verified Screenshot / Biome Artwork Slots
    banner_meta = [
        ("MainMenu_BG.png", "主菜单核心主视觉", "主视觉", "拉诺瓦浮空试炼场主界面背景原画，奠定高饱和美漫画风基调。"),
        ("Forest2.png", "第一生态群落 · 原始丛林载入原画", "生态群落", "翠绿林海与巨树废墟交织的丛林试炼生态，高对比暖阳光影。"),
        ("Bahadur.png", "丛林霸主 · 巴哈杜尔领地横幅", "首领生态", "暴雨泥沼与巨木图腾环绕的巴哈杜尔终战氛围。"),
        ("Desert.png", "第二生态群落 · 失落沙漠载入原画", "生态群落", "灼热金沙与古老断柱构成的沙漠试炼场。"),
        ("Jabara_Banner_PNG.png", "沙漠霸主 · 贾巴拉流沙神殿横幅", "首领生态", "紫金神秘秘术色调凸显贾巴拉改写地形的沙漠女巫气质。"),
        ("Castle__1_.png", "第三生态群落 · 被遗忘城堡载入原画", "生态群落", "巍峨孤峰之上的哥特石堡，冷青高空云海与宏伟石桥交相辉映。"),
        ("Healing_Room.png", "局内治疗泉休整室横幅", "功能空间", "翠蓝圣水与温暖烛火营造高压推进间的心理喘息安全港。"),
        ("Fire.png", "火元素议会神殿载入横幅", "元素神殿", "烈焰女皇皮拉的炽红熔岩竞技舞台。"),
        ("Water_Loading.png", "水元素议会神殿载入横幅", "元素神殿", "冰霜女王安娜希塔的寒冰晶殿。"),
        ("Earth.png", "土元素议会神殿载入横幅", "元素神殿", "大地领主特鲁斯的磐石裂谷神殿。"),
        ("Wind.png", "风元素议会神殿载入横幅", "元素神殿", "风之主宰弗洛的高空浮石疾风祭坛。"),
        ("Lightning2.png", "雷元素议会神殿载入横幅", "元素神殿", "雷霆王者沃尔特兰的电弧霓虹舞台。"),
    ]
    screenshot_slots = []
    arch_gallery = []
    for fn, title, cat, cap in banner_meta:
        fp = media / "screenshots" / fn
        if fp.exists():
            rel = f"media/screenshots/{fn}"
            screenshot_slots.append({"title": title, "category": cat, "image_url": rel, "caption": cap})
            arch_gallery.append({
                "id": f"env_{fp.stem.lower()}",
                "name": title,
                "tag": cat,
                "image_url": rel,
                "dimensions": _file_size_dims(fp),
                "note": cap,
            })

    # 2. Verified Real Portraits Gallery (all placeholders already removed)
    portraits_gallery = []
    portrait_cn = {
        "Hieronymus_The_Master": ("哲罗姆（试炼大师圆章）", "核心导师/终战"),
        "Ingame_Hiero": ("哲罗姆（游戏内对话立绘）", "核心导师/终战"),
        "Serjik_The_Trainer": ("赛吉克（奥术导师圆章）", "导师团"),
        "Ingame_Serj": ("赛吉克（游戏内对话立绘）", "导师团"),
        "Mulan": ("穆林夫人（遗物学者圆章）", "导师团"),
        "Ingame_Mulin": ("穆林夫人（游戏内对话立绘）", "导师团"),
        "Aletheia_The_Sorcerer": ("阿莱西亚（契约文员圆章）", "导师团"),
        "Ingame_Al": ("阿莱西亚（游戏内对话立绘）", "导师团"),
        "Nazradin_The_Architect": ("纳兹拉丁（监管者圆章）", "导师团"),
        "Ingame_Naz": ("纳兹拉丁（游戏内对话立绘）", "导师团"),
        "Ingame_Nox": ("不幸者诺克斯（诅咒商人）", "商团"),
        "Ingame_Crow": ("混沌渡鸦（门后伙伴）", "伙伴"),
        "Bahadur": ("巴哈杜尔（丛林大首领）", "群落霸主"),
        "Akram": ("阿克兰（巴哈杜尔搭档）", "群落霸主"),
        "Jabara": ("贾巴拉（沙漠大首领）", "群落霸主"),
        "King": ("国王（被遗忘城堡首领）", "群落霸主"),
        "Queen": ("女王（被遗忘城堡首领）", "群落霸主"),
        "FireElemental": ("烈焰女皇皮拉", "元素议会"),
        "WaterElemental": ("冰霜女王安娜希塔", "元素议会"),
        "EarthElemental": ("大地领主特鲁斯", "元素议会"),
        "WindElemental": ("风之主宰弗洛", "元素议会"),
        "LightningElemental": ("雷霆王者沃尔特兰", "元素议会"),
        "Taffy": ("塔菲皮纳塔（庆典木偶）", "营地奇物"),
        "Broomio": ("布鲁姆奥（魔法扫帚）", "营地奇物"),
        "Dastopious": ("达斯托皮乌斯（魔法簸箕）", "营地奇物"),
        "FemaleWizard1": ("试炼女法师（默认）", "主角"),
        "MaleWizardRed": ("试炼男法师（红袍）", "主角"),
        "Ingame_WizardMale": ("试炼男法师（对话头像）", "主角"),
        "Koutool_Violet": ("紫袍学徒库图尔", "见习团"),
        "Ambrogio": ("衣柜威尔伯（外观定制）", "营地奇物"),
    }
    priority_portraits = list(portrait_cn.keys())
    seen_p = set()
    all_p_files = sorted((media / "portraits").glob("*.png"))
    ordered_p = [media / "portraits" / f"{k}.png" for k in priority_portraits if (media / "portraits" / f"{k}.png").exists()]
    ordered_p += [fp for fp in all_p_files if fp.stem not in portrait_cn]
    for fp in ordered_p[:48]:
        if fp.stem in seen_p:
            continue
        seen_p.add(fp.stem)
        nm, tag = portrait_cn.get(fp.stem, (fp.stem.replace("_", " "), "角色差分"))
        portraits_gallery.append({
            "id": f"pt_{fp.stem.lower()}",
            "name": nm,
            "tag": tag,
            "image_url": f"media/portraits/{fp.name}",
            "dimensions": _file_size_dims(fp),
            "note": "官方粗黑描边美漫风格角色立绘/对话头像。",
        })

    # 3. Arcana & Relic Icons Gallery + VFX Element Emblems Gallery
    icons_gallery = []
    vfx_gallery = []
    vfx_keywords = ("Chaos", "Dragon", "Vortex", "Whirl", "Blizzard", "Beam", "Lightning", "Fire", "Flame", "Ice", "Tornado", "Spark", "Nova", "Storm")
    for fp in sorted((media / "icons").glob("*.png")):
        entry = {
            "id": f"ic_{fp.stem.lower()}",
            "name": fp.stem.replace("T_", "").replace("_", " "),
            "tag": "奥术/遗物图标",
            "image_url": f"media/icons/{fp.name}",
            "dimensions": _file_size_dims(fp),
            "note": "高对比手绘黑线稿彩色技能与遗物图标，保证 4 人俯视角战斗栏瞬间辨识。",
        }
        if len(vfx_gallery) < 28 and any(k.lower() in fp.stem.lower() for k in vfx_keywords):
            vfx_entry = dict(entry, id=f"vfx_{fp.stem.lower()}", tag="元素能量与奥术徽章")
            vfx_gallery.append(vfx_entry)
        if len(icons_gallery) < 72:
            icons_gallery.append(entry)

    # 4. UI / HUD / Boss HealthBar & Contract Badges Gallery
    ui_gallery = []
    for fp in sorted((media / "ui").glob("*.png")):
        if fp.stem.startswith("Boss_Hp") or fp.stem.startswith("Boss_Hud"):
            continue
        tag = "首领状态头像" if ("Normal" in fp.stem or "Staggered" in fp.stem) else ("4P 联机色环" if "Player_Avatar" in fp.stem else ("契约成就徽章" if fp.stem.startswith("Contract_") else "战斗 HUD 图标"))
        if len(ui_gallery) < 60:
            ui_gallery.append({
                "id": f"ui_{fp.stem.lower()}",
                "name": fp.stem.replace("Contract_", "契约 · ").replace("T_", "").replace("_", " "),
                "tag": tag,
                "image_url": f"media/ui/{fp.name}",
                "dimensions": _file_size_dims(fp),
                "note": "实机界面视觉元素，支持破韧表情切换、4 色多人辨识与契约弹窗。",
            })

    # 5. All 17 Real Textured 3D .glb Models (Protagonists pinned FIRST, with real skinned animations!)
    stats_by_id = {m["id"]: m for m in media_manifest.get("models_3d", [])}
    anim_by_id = {m["id"]: m for m in (anim_manifest or [])}
    model_roster_meta = [
        ("player_wizard_female", "【主角 ①】试炼女法师（基础法袍版）", "character", "media/portraits/FemaleWizard1.png", "高辨识度兜帽披风剪影，支持衣柜威尔伯自由换色与多饰品定制；配套独立平滑法线反面壳描边。", 160),
        ("player_wizard_male", "【主角 ②】试炼男法师（基础法袍版）", "character", "media/portraits/MaleWizardRed.png", "对应百余套基础/冲刺/标准/绝技施法动作与双鞭、磁力重锤专属兵器骨骼。", 160),
        ("boss_hieronymus", "【最终首领】传说法师哲罗姆（混沌大师）", "boss", "media/portraits/Hieronymus_The_Master.png", "全作规格最高 Boss 模型：紫金长袍配锯齿金边披风，实机驱动 44 项底层技能与 191 条双阶段动画。", 191),
        ("boss_bahador", "【第一大关首领】巴哈杜尔与阿克兰（丛林巨兽）", "boss", "media/portraits/Bahadur.png", "巨型缝合体丛林巨兽配藤蔓护臂，搭档阿克兰同台出镜；实机拥有 P1–P3 三阶段加速共 102 条动画。", 102),
        ("boss_forest_guardian", "【丛林精英】森林守护者", "enemy", "media/ui/Forest_Guardian_Icon_Normal.png", "第一生态群落重装门神，巨木战锤配苔藓护甲，实机驱动 52 条冲锋与震地动画。", 52),
        ("boss_jabaara", "【第二大关首领】贾巴拉（沙漠女巫霸主）", "boss", "media/portraits/Jabara.png", "全作面数最高（44,042 三角面）的精细角色模型：翡翠肌理、银白长发与金纹黑曜长裙，实机驱动 108 条动画。", 108),
        ("boss_king", "【第三大关双子 ①】被遗忘城堡国王", "boss", "media/portraits/King.png", "重甲巨刃君王造型，与女王、魔典、飞剑共享 186 条双人协同战斗动画。", 96),
        ("boss_queen", "【第三大关双子 ②】被遗忘城堡女王", "boss", "media/portraits/Queen.png", "华贵皇冠与长袍造型，操控独立魔典与飞剑器灵，擅长石柱调度与瞬移换位。", 90),
        ("elemental_fire_zeal", "【元素议会 · 火】烈焰女皇皮拉", "boss", "media/portraits/FireElemental.png", "炽红燃发造型致敬前作火系议会首领，实机含 46 条烈焰龙环与陨石施法动画。", 46),
        ("elemental_water_freiya", "【元素议会 · 水】冰霜女王安娜希塔", "boss", "media/portraits/WaterElemental.png", "冰晶冠冕配水蓝战袍，实机含 48 条冰道滑行、高压水柱与暴风雪动画。", 48),
        ("elemental_earth_atlas", "【元素议会 · 土】大地领主特鲁斯", "boss", "media/portraits/EarthElemental.png", "厚重金褐磐石甲胄与重拳护手，实机含 50 条地裂横扫与终极巨钻动画。", 50),
        ("elemental_wind_shuu", "【元素议会 · 风】风之主宰弗洛", "boss", "media/portraits/WindElemental.png", "轻盈白青流风服饰与飘逸披肩，实机含 38 条疾风三连斩与猎隼突袭动画。", 38),
        ("elemental_lightning_suman", "【元素议会 · 雷】雷霆王者沃尔特兰", "boss", "media/portraits/LightningElemental.png", "张扬闪电角冠摇滚风造型，实机含 44 条极速瞬移电闪与电击矩阵动画。", 44),
        ("miniboss_faspear", "【城堡精英】长矛卫士", "enemy", "media/ui/Guardian_Icon_Normal.png", "第三生态群落高机动重甲枪兵，实机含 68 条破阵冲锋、疾风连刺与投矛动画。", 68),
        ("miniboss_sand_mage", "【沙漠精英】沙之法师", "enemy", "media/portraits/Koutool_Brown.png", "第二生态群落召唤型秘术师，实机含 22 条射线、爆裂弹与召唤蛇卵动画。", 22),
        ("miniboss_mace_head", "【沙漠/高阶精英】重锤巨怪", "enemy", "media/ui/Earth_Icon_Normal.png", "铁锤头部与厚重身躯的暴力重坦，实机含 51 条蜷缩铁球狂滚与前后双砸动画。", 51),
        ("prop_arcana_card", "【核心道具】魔法奥术卡 3D 载体", "prop", "media/icons/ChaosBall.png", "迷宫祭坛与掉落悬浮展示的 3D 魔导卡本体，象征全游 95 张可收集奥术。", 4),
    ]
    characters_3d = []
    for mid, name, cat, thumb, note, real_anim_cnt in model_roster_meta:
        am = anim_by_id.get(mid)
        st = am or stats_by_id.get(mid)
        if not st:
            continue
        tex_lbl = "已嵌实机手绘多材质贴图" if st.get("has_texture") else "素模结构预览"
        if am and am.get("animations"):
            bone_str = f" · {am.get('bones', 0)} 骨骼" if am.get("bones") else ""
            mesh_stats = f"{am['verts']:,} 顶点 · {am['tris']:,} 三角面{bone_str} · {len(am['animations'])} 条实解可播骨骼动作（{tex_lbl}）"
            anims_list = am["animations"]
        else:
            mesh_stats = f"{st['verts']:,} 顶点 · {st['tris']:,} 三角面 · {tex_lbl}（静态道具展示）"
            anims_list = [
                {"name": "悬浮展示（正面观察）", "clip_name": "Idle_Showcase", "duration_sec": 2.4, "frame_count": 3, "note": "展示魔导卡正面纹章与轮廓比例。"},
                {"name": "360° 全景转台检视", "clip_name": "Turntable_360", "duration_sec": 6.0, "frame_count": 37, "note": "全方位检视奥术卡双面结构。"},
            ]
        characters_3d.append({
            "id": mid,
            "name": name,
            "category": cat,
            "thumbnail_url": thumb,
            "glb_url": st["file"],
            "mesh_stats": mesh_stats,
            "notes": note,
            "animations": anims_list,
        })

    return {
        "art_direction": {
            "style_summary": "「高饱和美漫画风 × 3D 阶梯卡通渲染 × 粗黑平滑描边」：《传说法师 2》成功把前作的 2D 像素奇幻世界转译为极具辨识度的 3D 美式手绘漫画美学。通过硬朗的暗部色阶断层、手绘感色彩贴图、反面壳平滑法线黑边，以及六大元素高对比色码（炽橙火、冰青水、翠白风、赭金土、明黄雷、深紫混沌），让最多 4 名法师同屏轰炸的混乱战场依然保持干净利落的轮廓层次。",
            "visual_pillars": [
                "双网格平滑法线反面描边：主角与全部核心首领均配备平滑法线外轮廓层，彻底消灭低模硬边描边裂口，令俯视角剪影如漫画书页般锐利",
                "六大元素强色码视觉语法：火（赤橙）、水（冰蓝）、风（翠白）、土（赭石）、雷（电黄）、混沌（星紫），技能一出手玩家 0.1 秒即可预判属性与连锁反应",
                "四大生态群落剧烈色温脚本：浮空岛暖金云海 → 丛林高饱和翡翠绿 → 沙漠灼热琥珀与神秘紫夜 → 古堡冷冽青石高空 → 混沌终殿深紫星渊",
                "4 人联机可读性优先：高饱和红/蓝/绿/紫四色玩家标识环 + 首领正常/破韧双态表情头像 + 粗黑线稿技能图标，极致压缩信息检索耗时"
            ],
            "color_palettes": [
                {"zone": "浮空岛试炼宅邸（Hub）", "mood": "温暖明朗的奇幻学院安全感", "colors": ["#f4c95d", "#3b6ea5", "#e88d67", "#2b3044", "#f8f4e3"]},
                {"zone": "原始丛林（第一群落）", "mood": "生机盎然且暗藏毒沼的冒险感", "colors": ["#2e8b57", "#84c318", "#5c3d2e", "#1e3a2f", "#f2c14e"]},
                {"zone": "失落沙漠（第二群落）", "mood": "炽烈异域与秘术诡谲反差", "colors": ["#e09f3e", "#9e2a2b", "#4a2545", "#f6d8ae", "#2a9d8f"]},
                {"zone": "被遗忘城堡（第三群落）", "mood": "孤峰冷冽与王座庄严压迫", "colors": ["#355070", "#6d597a", "#b56576", "#1d263b", "#e5c158"]},
                {"zone": "五大元素神殿（议会考场）", "mood": "极致纯粹的单一元素视觉轰炸", "colors": ["#ff5400", "#00b4d8", "#70e000", "#c98b32", "#ffd60a"]},
                {"zone": "混沌虚空终殿（哲罗姆终战）", "mood": "跨越维度的深紫史诗压迫", "colors": ["#5a189a", "#9d4edd", "#e0aaff", "#10002b", "#ff007f"]}
            ],
            "vfx_techniques": [
                "卡通阶梯光照查找表配合群落专属后处理，为城堡 Boss 战与混沌终战注入鲜明电影级氛围滤镜",
                "高饱和地面预警几何框与充能指示环优先渲染于友方特效之上，确保 4 人混战下躲招公平可读",
                "奥术卡、遗物气泡与传说遗物收集均配有差异化色阶光柱与粒子爆发，强化战利品开箱正反馈",
                "五元素起始奥术配有实机录制的高清动态演示短片，开局选系零门槛建立震撼第一印象"
            ],
            "screenshot_slots": screenshot_slots,
        },
        "tech_stack_summary": {
            "engine_name": "Unreal Engine 5.4（基于 Lyra 现代动作联机框架与 GAS 能力系统深度定制）",
            "rendering_pipeline": "DirectX 12 / 11 前向与延迟混合渲染管线 + OpenColorIO 色彩管理 + 自定义卡通阶梯光照查找表 + 角色平滑法线反面壳描边方案",
            "animation_approach": "骨骼蒙太奇状态机驱动四槽施法与冲刺早取消（主角及终战哲罗姆、双子君后均拥有 100–191 条精细动作）；首领具备独立的阶段、破韧、力竭与召唤物协同骨骼动画",
            "vfx_pipeline": "GPU 粒子系统构建元素弹幕、燃烧/冻结/骨折/电击体表材质覆层、深坑裂地与全屏终极绝技演出",
            "replication_notes": "Unity 6 URP 与 Unreal Engine 5 均可高保真复刻这套「高可读卡通描边 3D 俯视角 × 事件驱动奥术遗物管线 × 4 人弹性联机」架构，完整工程拆解与二进制取证已存放在隐藏工程仓。",
            "vault_ref": "ue5_lyra_gas_arch",
        },
        "galleries": {
            "portraits": portraits_gallery,
            "items_icons": icons_gallery,
            "ui_hud": ui_gallery,
            "architecture_terrain": arch_gallery,
            "vfx": vfx_gallery,
        },
        "characters_3d": characters_3d,
        "characters_2d": [],
    }


def build_m9(media_manifest: dict[str, Any]) -> dict[str, Any]:
    audio_by_id = {a["id"]: a for a in media_manifest.get("audio", [])}
    track_defs = [
        ("01_main_menu_ftue", "主菜单与初试序曲（85 BPM）", "主界面与浮空岛新手入场", "沉稳神秘的魔法史诗开篇，确立拉诺瓦浮空试炼的宏大格调。", ["b01_arrival"]),
        ("02_hub_floating_lands", "浮空岛试炼宅邸主题（Hub V2）", "浮空岛试炼宅邸大堂", "温暖轻快带奇幻学院气息，迅速抚平玩家阵亡回城的挫败情绪。", ["b03_hub_awakening", "b17_frog_romance"]),
        ("03_hub_plaza", "浮空岛广场变奏（Plaza）", "契约板、商团与演武广场", "更具市井生机与明朗节奏，衬托群像角色日常烟火气。", ["b04_contracts_board"]),
        ("04_forest_explore_99bpm", "原始丛林 · 探索层（99 BPM）", "第一生态群落非战斗探索阶段", "轻盈律动伴林间打击乐，建立张弛有度的开局探索呼吸感。", ["b02_first_run"]),
        ("05_forest_combat_135bpm", "原始丛林 · 高能战斗层（135 BPM）", "第一生态群落遇敌与精英激战", "MetaSounds 垂直切入密集鼓点与弦乐，瞬间点燃 4 人连招节奏。", ["b02_first_run"]),
        ("06_boss_forest_guardian_150bpm", "森林守护者激战（150 BPM）", "丛林精英祭坛小首领战", "急促厚重的铜管与战鼓，第一次将玩家的神经绷至高速反应态。", ["b05_forest_guardian"]),
        ("07_boss_bahador_p1", "巴哈杜尔 · 第一阶段（130 BPM）", "丛林大首领开场试探阶段", "厚重粗犷的部落战鼓，凸显丛林巨兽的力量压迫感。", ["b07_bahador_climax"]),
        ("08_boss_bahador_p2_138bpm", "巴哈杜尔 · 第二阶段加速（138 BPM）", "巴哈杜尔血量低于 70% 狂怒转场", "物理提速至 138 BPM 并加厚打击声部，直接用听觉宣告节奏升级。", ["b07_bahador_climax"]),
        ("09_boss_bahador_p3_146bpm", "巴哈杜尔 · 第三阶段暴雨终局（146 BPM）", "巴哈杜尔残血暴雨雷鸣决战", "飙升至 146 BPM 叠加雷雨环境声，把首个大首领斩杀感推向顶点。", ["b07_bahador_climax"]),
        ("10_desert_explore_95bpm", "失落沙漠 · 探索层（95 BPM）", "第二生态群落沙海与遗迹", "鲜明中东异域调式与拨弦质感，一眼一耳切换全新地域风情。", ["b09_desert_trials"]),
        ("11_boss_jabaara", "沙漠女巫贾巴拉主旋律", "第二大关沙漠首领神殿战", "神秘急促的沙漠秘术旋律（实机破盾时更可无缝切换专属破盾变奏轨）。", ["b10_jabaara_climax"]),
        ("12_castle_combat_153bpm", "被遗忘城堡 · 高廊战曲（153 BPM）", "第三生态群落高空古堡推进", "宏阔冷峻的管弦摇滚融合，奠定决战前夜的高压史诗基调。", ["b12_castle_ascension"]),
        ("13_boss_king_182bpm", "国王与女王 · 国王狂暴主旋律（182 BPM）", "城堡双子首领战 · 国王主导波段", "全作最快 182 BPM 疾风暴雨式重节奏，呼应国王重甲猛攻压迫。", ["b13_king_queen_climax"]),
        ("14_boss_queen_182bpm", "国王与女王 · 女王华丽主旋律（182 BPM）", "城堡双子首领战 · 女王主导波段", "与国王同速 182 BPM 却更显华丽诡谲的弦乐编配，实现双首领焦点无缝切轨。", ["b13_king_queen_climax"]),
        ("15_elemental_fire_164bpm", "火元素议会 · 烈焰圆舞（164 BPM 6/8 拍）", "火元素首领皮拉专属战", "极具张力的 6/8 复合拍烈焰狂舞，听觉记忆点极其炽烈。", ["b08_elemental_council"]),
        ("16_elemental_water", "水元素议会 · 寒冰晶乐", "水元素首领安娜希塔专属战", "冷冽澄澈又杀机暗藏的晶莹音色，精准映射冰霜控场女王气质。", ["b08_elemental_council"]),
        ("17_elemental_earth_162bpm", "土元素议会 · 磐石撼地（162 BPM）", "土元素首领特鲁斯专属战", "沉重有力的低频切分节奏，每一拍都如巨岩砸地般厚重。", ["b08_elemental_council"]),
        ("18_elemental_wind", "风元素议会 · 疾风流云", "风元素首领弗洛专属战", "轻快灵动的高速流转木管与弦乐，完美契合极速拉扯身法。", ["b08_elemental_council"]),
        ("19_elemental_lightning_169bpm", "雷元素议会 · 摇滚舞台（169 BPM 3/4 拍）", "雷元素首领沃尔特兰专属战", "罕见的 169 BPM 3/4 拍狂躁摇滚电音，彻底燃爆沃尔特兰的舞台人设！", ["b08_elemental_council"]),
        ("20_shop_sanctuary", "迷宫商店休憩曲", "地牢商店、画室与诺克斯房间", "轻松慵懒的节奏瞬间卸下战斗紧张，帮玩家静心思考遗物与强化取舍。", ["b06_dungeon_merchants"]),
        ("21_serjik_tournament", "赛吉克地下锦标赛激战", "赛吉克锦标赛特殊斗技场", "热血沸腾的街头竞技场狂欢感，鼓舞玩家连战连胜夺取冠军。", ["b11_serjik_tournament"]),
        ("22_final_boss_hieronymus_p1", "终战 · 哲罗姆第一阶段（五元素宗师）", "混沌终殿 · 哲罗姆一阶段", "庄严威压与磅礴史诗交织，彰显拉诺瓦传说法师的宗师风范。", ["b14_chaos_threshold"]),
        ("23_final_boss_hieronymus_p2", "终战狂潮 · 哲罗姆第二阶段（混沌解放）", "混沌终殿 · 哲罗姆二阶段狂暴", "情绪拉至 100 分顶峰的终极交响电子狂潮，伴随幻影齐发与死神镰刀决出胜负。", ["b15_hieronymus_phase2", "b18_dead_mage_mastery"]),
        ("24_ending_redemption", "终战余韵 · 哲罗姆的解脱", "击败哲罗姆后战后解咒演出", "卸下所有尖锐打击乐，化作温暖释怀的凯旋抒情乐章，给整场试炼画上动人句点。", ["b16_redemption_crown"]),
    ]

    bgm_tracks = []
    for tid, title, usage, role, beats in track_defs:
        item: dict[str, Any] = {
            "id": tid,
            "title": title,
            "scene_usage": usage,
            "emotional_role": role,
            "linked_beat_ids": beats,
        }
        if tid in audio_by_id:
            item["audio_url"] = audio_by_id[tid]["file"]
        bgm_tracks.append(item)

    return {
        "audio_direction": "《传说法师 2》构建了当代独立动作 Roguelite 中极为罕见的「动态垂直分轨 + Boss 阶段 BPM 物理加速 + 奇数拍元素指纹」三层音频导演体系：同一生态群落随遇敌密度在探索/中层/高潮层间精准卡拍切换，并配专属过渡抬升（Riser）与收尾（Finisher）；巴哈杜尔（130→138→146 BPM）、国王与女王（182 BPM 双主旋律）、火系 6/8 拍与雷系 3/4 拍均以鲜明音乐结构直接参与战斗情绪调动，同时借自动音乐闪避混音确保 4 人混战下攻击预警与角色配音始终清晰。",
        "bgm_tracks": bgm_tracks,
        "sfx_layers": [
            {
                "layer": "战斗预警与首领语音提示层",
                "examples": ["巴哈杜尔跃击怒吼与暴雨雷鸣", "贾巴拉深坑撕裂预警音", "雷霆王者电痕充能尖啸", "哲罗姆挥镰/浮空/力竭专属语音台词"],
                "gameplay_function": "在 4 人同屏特效密集时充当超越视觉的第二预警通道，让老手闭眼也能听声辨招。"
            },
            {
                "layer": "命中硬直、破韧与元素反应反馈层",
                "examples": ["三档受击清脆打击音", "冰冻脆裂碎冰爆鸣", "电弧高频滋滋连跳", "敌人撞墙闷响与坠坑尖叫", "首领破盾清脆碎裂音"],
                "gameplay_function": "将 0.35s/0.75s/1.00s 受击硬直与跨元素连锁反应转化为极具快感的听觉正反馈。"
            },
            {
                "layer": "战利品、商店与叙事交互层",
                "examples": ["奥术卡翻转清响", "普通/混沌/传说遗物三级递进拾取音效", "混沌石碎裂叮当声", "契约完成荣耀号角"],
                "gameplay_function": "按稀有度建立阶梯式听觉犒赏，持续刺激局内探索与开箱多巴胺。"
            },
            {
                "layer": "生态声景与自动闪避混音层",
                "examples": ["丛林风声与巴哈杜尔战场暴雨", "沙漠风沙与神殿回响", "绝技释放与 NPC 对话瞬间自动压低背景音乐频段"],
                "gameplay_function": "既拉满四大生态的空间沉浸感，又防止音乐与战斗音效、3,050 句响应式配音互相打架。"
            }
        ],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Assemble all 10 pure designer JSON modules for Wizard of Legend 2.")
    ap.add_argument("--export-dir", required=True, help="Target external GameAnatomy export directory")
    ap.add_argument("--media-manifest", required=True, help="Path to extracted_media_manifest.json")
    ap.add_argument("--anim-manifest", default="", help="Optional path to animated_glb_manifest.json")
    args = ap.parse_args()

    exp = Path(args.export_dir)
    media_manifest = json.loads(Path(args.media_manifest).read_text(encoding="utf-8"))
    anim_manifest = json.loads(Path(args.anim_manifest).read_text(encoding="utf-8")) if args.anim_manifest and Path(args.anim_manifest).exists() else None
    dd = exp / "designer_data"
    dd.mkdir(parents=True, exist_ok=True)

    modules_data = {
        "m0_overview.json": build_m0(),
        "m1_narrative.json": build_m1(exp, media_manifest),
        "m2_progression.json": build_m2(),
        "m3_level_design.json": build_m3(),
        "m4_core_loop_3c.json": build_m4(),
        "m5_combat_skills.json": build_m5(),
        "m6_economy_stats.json": build_m6(),
        "m7_systems_ui.json": build_m7(),
        "m8_art_animation.json": build_m8(exp, media_manifest, anim_manifest),
        "m9_audio_soundscape.json": build_m9(media_manifest),
    }

    for fname, payload in modules_data.items():
        (dd / fname).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[WRITE] designer_data/{fname}")

    manifest_path = exp / "game_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.update({
        "title": "传说法师2",
        "original_title": "Wizard of Legend 2",
        "developer": "Dead Mage / Humble Games",
        "release_year": 2025,
        "genre": "动作 Roguelite / 4人联机俯视角魔法战斗",
        "sub_genres": ["动作 Roguelite", "四槽魔法构筑", "4人合作联机", "美漫卡通3D"],
        "visual_mode": "3d_stylized",
        "combat_paradigm": "realtime_action",
        "estimated_playtime_hours": {"main_story": 8, "main_plus_sides": 16, "completionist": 25},
        "cover_image": "media/screenshots/MainMenu_BG.png",
        "summary": "3D 美漫画风 × 4 人合作联机 × 95 奥术×217 强化×151 遗物构筑 × 3,050 句哈迪斯式中文响应式台词 × 17 尊实机 3D 角色首领与 24 首动态配乐的全栈零代码策划解剖工作台。",
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    })
    for mid in manifest.get("modules", {}):
        manifest["modules"][mid]["status"] = "complete"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[WRITE] game_manifest.json (10/10 modules marked complete!)")


if __name__ == "__main__":
    main()
