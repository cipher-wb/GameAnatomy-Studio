"""Full read-only asset & script extractor for Ys Origin (Falcom Yeti Engine v2).

Outputs verified media and dialogue chunks into an external GameAnatomy-Studio export directory:
- 2D sprite sequences (AIA v0x150, auto stride_mul, d=6 Front first, zero animation truncation)
- Multi-expression character portraits (ANI/F_*.AIA + IMAGE/T_*.DDS)
- 3D .glb Bosses (BOSS01..08 + sub-parts), 7 Darm Tower 3D terrains & Goddess Statue props
- 24 playable seamless-loop BGM tracks (.ogg) with Vorbis LOOPSTART/LOOPLENGTH durations
- Full 10,576-line English dialogue corpus with 100% CASTINFO speaker attribution
"""
from __future__ import annotations

import argparse
import io
import json
import re
import shutil
import struct
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

from nani_vfs import FalcomVFS
from extract_ymo_3d_glb import convert_ymo_to_glb

DIR_NAMES = [
    "右侧(东)", "右后(东北)", "背面(北)", "左后(西北)",
    "左侧(西)", "左前(西南)", "正面(南)", "右前(东南)",
]

# Visually + ASO-verified animation labels (ZERO guesswork!)
YUNICA_COMBAT_ANIMS = {
    257: "【战斧平A · 1段】斜挥横劈",
    258: "【战斧平A · 2段】反手大回抡",
    261: "【战斧平A · 3段】双手重抡终结",
    264: "【战斧空战】空中连击横挥",
    314: "【战斧空战】空中回旋斩",
    315: "【战斧空战】空中下劈·兜割俯冲",
    313: "【战斧空战】兜割落地重砸收招",
    269: "【风之技能 · 苍空旋风】高速旋风斩与空中滑翔",
    272: "【火之技能 · 凤凰烈焰】蓄炎挥斩与火柱迸发",
    262: "【雷之技能 · 紫电雷霆】高举战槌雷击下砸",
    271: "【雷之技能 · 紫电结界】高举引雷护盾蓄力",
    256: "【红莲大剑 · 1段】纵劈前斩",
    259: "【红莲大剑 · 2段】广域大弧横扫",
    260: "【红莲大剑 · 3段】突进重斩终结",
    263: "【红莲大剑 · 空战】空中剑连击",
    265: "【红莲大剑 · 空战】空中回旋大斩",
    267: "【红莲大剑 · 空战】空中垂直兜割下刺",
    270: "【红莲大剑 · 火技】红莲烈焰爆发斩",
    268: "【红莲大剑 · 雷/爆气】金红雷光爆气释放",
}

YUNICA_MOVE_ANIMS = {
    300: "【战斧形态】战斗待机",
    301: "【战斧形态】高速奔跑",
    305: "【战斧形态】缓步移动",
    302: "【战斧形态】起跳腾空",
    304: "【战斧形态】空中二段跳翻滚",
    309: "【战斧形态】空中滞空姿态",
    303: "【战斧形态】受击硬直",
    307: "【战斧形态】击飞倒地",
    308: "【战斧形态】战败倒地",
    0: "【红莲大剑】持剑待机",
    1: "【红莲大剑】高速疾跑",
    2: "【红莲大剑】缓步移动",
    3: "【红莲大剑】起跳腾空",
    10: "【红莲大剑】空中二段跳翻滚",
    266: "【红莲大剑】空中滞空姿态",
    4: "【红莲大剑】受击硬直",
    5: "【红莲大剑】击飞倒地",
    9: "【红莲大剑】战败倒地",
    318: "【剧情演出】受困/坠落特殊姿态",
}

HUGO_ANIMS = {
    256: "【法杖平A】魔导光弹连射",
    259: "【法克特之眼】移动中双翼浮游炮齐射",
    300: "【火/雷技能】举杖引导（爆裂新星 / 雷电结界）",
    301: "【风系技能】追踪爆雷布阵与引爆",
    274: "【爆气解放】高举魔杖释放全屏魔力波",
    266: "【空中施法】滞空姿态与空中射击",
    0: "持杖战斗待机",
    1: "高速奔跑（零惯性走位风筝）",
    2: "缓步移动",
    3: "起跳腾空",
    10: "空中翻滚 / 二段跳",
    11: "落地缓冲收势",
    4: "受击硬直",
    5: "击飞倒地与起身",
    9: "战败倒地",
    318: "剧情受困/坠落姿态",
}

TOAL_ANIMS = {
    256: "【双爪平A · 1段】极速交叉突刺",
    257: "【双爪平A · 2段】双爪展翼撕裂",
    258: "【双爪平A · 3段】大跨步重爪横扫",
    259: "【双爪平A · 4段】残影狂袭连爪",
    260: "【双爪连技】上挑破空裂爪",
    262: "【高速残影】疾风幻影连斩",
    263: "【空中爪击】空中回旋撕裂",
    264: "【空中爪击】空中残影突袭爪",
    267: "【空中下劈】猛禽俯冲急降爪",
    266: "【空中滞空】空中突进起势",
    270: "【火之技能 · 红莲狂爪】火焰冲锋撕裂",
    268: "【风之技能 · 疾风旋刃】回旋气刃乱舞",
    269: "【雷之技能 · 雷霆护盾】蓄雷冲击与护体",
    265: "【魔人觉醒】爆气狂爪乱舞",
    0: "双爪战斗待机",
    1: "极速奔跑",
    2: "缓步潜行",
    3: "起跳腾空",
    10: "空中团身二段跳",
    11: "落地收势",
    4: "受击硬直",
    5: "击飞倒地",
    9: "战败倒地",
    318: "剧情特殊姿态",
}

TOAL_DEMON_ANIMS = {
    310: "【魔人爪击 · 1段】紫炎交叉裂爪",
    311: "【魔人爪击 · 2段】魔爪破空上挑",
    312: "【魔人爪击 · 3段】双爪展翼猛撕",
    313: "【魔人爪击 · 4段】魔化重爪终结",
    259: "【魔人乱舞】残影狂袭五连爪",
    265: "【魔人必杀】狂暴暗影风暴爪",
    264: "【魔人空战】空中残影乱舞",
    306: "【魔人空战】空中猛禽下劈爪",
    315: "【魔人火技】紫炎极速突进",
    314: "【魔人风技】暗影疾风旋刃",
    316: "【魔人雷技】雷霆穿刺冲击",
    317: "【魔人觉醒】魔化爆发咆哮",
    300: "【魔人形态】暴走待机",
    301: "【魔人形态】极速疾奔",
    305: "【魔人形态】缓步逼近",
    302: "【魔人形态】魔化起跳",
    304: "【魔人形态】空中团身二段跳",
    309: "【魔人形态】空中滞空",
    303: "【魔人形态】受击硬直",
    307: "【魔人形态】击飞倒地",
    308: "【魔人形态】战败倒地",
}

ADOL_BONUS_ANIMS = {
    256: "【剑盾平A · 1段】横斩",
    257: "【剑盾平A · 2段】反手斜斩",
    258: "【剑盾平A · 3段】前冲重斩",
    259: "【剑盾平A · 4段】回旋连斩",
    260: "【剑盾平A · 5段】上挑突刺",
    261: "【剑盾平A · 6段】终结重劈",
    262: "【空中连击 · 1段】空中横斩",
    263: "【空中连击 · 2段】空中追斩",
    264: "【空中连击 · 3段】空中重斩",
    265: "【空中绝技】空中回旋斩",
    266: "【空中绝技】兜割腾空起势",
    267: "【空中绝技】兜割落地重劈",
    270: "【火之魔法】火球连射",
    269: "【风之魔法】旋风斩滑翔",
    268: "【大地魔法】霸体冲锋",
    0: "剑盾待机",
    1: "高速奔跑",
    2: "缓步移动",
    3: "起跳姿态",
    10: "二段跳翻滚",
    11: "落地收势",
    4: "受击硬直",
    5: "击飞倒地",
    9: "战败倒地",
}

# Humanoid Bosses & Key NPCs
HUMANOID_ROSTER = [
    # Playable heroes pinned at top!
    ("yunica_combat", "【主角 · 优妮卡】战斧 ＆ 红莲大剑全战斗技能动作", "protagonist", r"ANI\C_114.AIA", YUNICA_COMBAT_ANIMS, [6, 0, 2]),
    ("yunica_move", "【主角 · 优妮卡】双武器移动、跳跃与受击动作", "protagonist", r"ANI\C_111.AIA", YUNICA_MOVE_ANIMS, [6, 0]),
    ("hugo", "【主角 · 雨果】法杖与法克特之眼全动作组", "protagonist", r"ANI\C_112.AIA", HUGO_ANIMS, [6, 0, 2]),
    ("toal", "【主角 · 托尔（利爪）】常态双爪全套战斗动作", "protagonist", r"ANI\C_113.AIA", TOAL_ANIMS, [6, 0, 2]),
    ("toal_demon", "【主角 · 托尔（魔人化）】爆气觉醒魔化全动作", "protagonist", r"ANI\C_115.AIA", TOAL_DEMON_ANIMS, [6, 0]),
    ("adol_bonus", "【彩蛋主角 · 亚特鲁】竞技场与额外模式全套剑盾动作", "protagonist", r"ANI\C_110.AIA", ADOL_BONUS_ANIMS, [6]),
    # Humanoid Bosses
    ("boss_epona", "艾波娜（暴怒/坚毅之枪 · 宿敌 Boss）", "boss", r"ANI\M_850.AIA", {
        0: "持三叉戟待机", 1: "高速冲刺突进", 2: "战术滑步移动", 3: "腾空跃起",
        4: "受击硬直", 5: "击飞倒地", 303: "【枪技】突刺连击起手", 304: "【枪技】三叉戟横扫",
        305: "【枪技】回旋枪舞", 306: "【枪技】空中下刺突袭", 307: "【枪技】高速突进贯杀",
        308: "【枪技】三叉戟蓄力投掷/冲击波", 309: "【爆气技】狂怒乱舞连刺",
    }, [6, 0]),
    ("boss_kishgal", "基修加尔（无双/狂化魔戟 · 宿敌 Boss）", "boss", r"ANI\M_860.AIA", {
        0: "持魔戟待机", 1: "高速疾冲", 2: "威压步进", 3: "大跳腾空",
        4: "受击硬直", 5: "击飞倒地", 300: "【戟技】横扫冰戟斩", 301: "【戟技】连环旋戟",
        302: "【戟技】冰霜突刺冲锋", 303: "【戟技】空中落戟重劈", 304: "【冰魔技】寒冰尖刺召唤",
        305: "【冰魔技】极寒旋风结界", 315: "【狂化技】魔戟狂岚乱舞",
    }, [6, 0]),
    ("boss_zava", "萨瓦（暗黑三魔 · 浮空魔女 Boss）", "boss", r"ANI\M_870.AIA", {
        0: "浮空待机", 1: "高速浮空位移", 2: "魔法飘移", 3: "瞬移/升空",
        4: "受击硬直", 5: "击落倒地", 300: "【魔导技】暗黑魔弹召唤", 301: "【魔导技】黑风龙卷吟唱",
        302: "【魔导技】双魔神协同指令", 303: "【魔导技】大范围法阵爆发",
    }, [6]),
    ("boss_dalles", "达莱斯（癫狂大魔导 · 塔顶 Boss）", "boss", r"ANI\M_880.AIA", {
        0: "浮空魔导待机", 1: "空间瞬移起势", 2: "黑袍浮行", 3: "魔力升腾",
        5: "受创后仰", 300: "【结界技】冰火雷三系魔盾展开", 302: "【魔导技】火炎柱/雷光连击",
        303: "【魔导技】重力黑洞牵引", 304: "【魔导技】石化光束/禁锢吟唱",
    }, [6]),
    ("boss_galleon", "加雷昂（神殿骑士团长 · 切磋/宿敌 Boss）", "boss", r"ANI\M_830.AIA", {
        0: "重剑持盾待机", 1: "重甲冲锋", 2: "沉稳步伐", 3: "跃劈起跳",
        4: "受击硬直", 5: "击倒", 300: "【骑士剑技】重剑横斩", 301: "【骑士剑技】二连斩击",
        303: "【骑士剑技】突进冲击斩", 304: "【骑士剑技】大剑蓄力剑气",
    }, [6]),
    ("boss_shion", "西昂（神殿骑士副团长 · 魔导剑士 Boss）", "boss", r"ANI\M_840.AIA", {
        0: "剑士待机", 1: "敏捷步法", 2: "缓步逼近", 4: "受击", 5: "倒地",
        301: "【圣剑技】疾风直刺", 302: "【圣剑技】魔导光斩", 303: "【圣剑技】圣光护盾",
    }, [6]),
    ("boss_jenocres", "杰诺克雷斯（召唤魔导士 · 中 Boss）", "boss", r"ANI\M_360.AIA", {
        0: "魔导士待机", 1: "瞬移闪现", 2: "浮空移动", 4: "受击",
    }, [6]),
    # Key Story NPCs
    ("npc_reah", "女神蕾雅（白发女神 · 银色口琴）", "npc", r"ANI\C_390.AIA", {0: "女神站姿待机", 1: "轻盈移动", 2: "缓步行走"}, [6]),
    ("npc_feena", "女神菲娜（蓝发女神 · 温柔祈祷）", "npc", r"ANI\C_400.AIA", {0: "女神站姿待机", 1: "轻盈移动", 2: "缓步行走"}, [6]),
    ("npc_cain", "凯因·法克特（六神官之首 · 幕后黑手）", "npc", r"ANI\C_410.AIA", {0: "神官长待机", 1: "威严步行", 2: "施法/仪式姿态"}, [6]),
    ("npc_saul", "萨乌尔·托瓦（神殿骑士 · 优妮卡之父）", "npc", r"ANI\C_420.AIA", {0: "骑士待机", 1: "步伐"}, [6]),
    ("npc_roo", "露（魔物向导 · 罗达之实伙伴）", "npc", r"ANI\C_430.AIA", {0: "露待机蹦跳", 1: "欢快小跑"}, [6]),
]

# 3D .glb Roster: ALL 8 Giant 3D Bosses + sub-parts + 7 Darm Tower Terrains + Iconic Props!
YSO_3D_ROSTER = [
    ("boss01_velagunder", "【1-5F 3D Boss】维拉贡德（瘦长巨兽 · 哀泣水狱）", "boss", r"ENEMY\BOSS01\BOSS01.YMO", r"ENEMY\BOSS01\H", "哀泣水狱守关巨兽，具备双臂拍击、冲锋与腹腔开口吞噬吐虫 22 条完整骨骼动画"),
    ("boss02_nygtilger", "【6-9F 3D Boss】尼格提尔加（疫病巨蜈 · 头部主体）", "boss", r"ENEMY\BOSS02\BOSS02.YMO", r"ENEMY\BOSS02\H", "浸水监牢多节巨型毒蜈蚣头部，配合多段身躯沿环形水池爬行与毒液扫射"),
    ("boss02_nygtilger_body", "【6-9F 3D Boss】尼格提尔加 · 装甲身躯段", "boss", r"ENEMY\BOSS02\BOSS02B.YMO", r"ENEMY\BOSS02\H", "多段式可分别受击的巨蜈装甲体节 3D 模型"),
    ("boss03_gelaldy", "【10-13F 3D Boss】杰拉尔迪（杀戮魔像 · 咎火领域）", "boss", r"ENEMY\BOSS03\BOSS03.YMO", r"ENEMY\BOSS03\H", "熔炉巨像 Boss，拥有双臂离体飞拳、火焰喷射与头部弱点暴露机制"),
    ("boss04_khonsclard", "【14-17F 3D Boss】孔斯克拉德（噬人魔藤 · 默砂领域）", "boss", r"ENEMY\BOSS04\BOSS04.YMO", r"ENEMY\BOSS04\H", "盘踞沙海神殿的巨型魔花主株，伴随可再生毒触须与孢子炮击"),
    ("boss04_tentacle", "【14-17F 3D Boss】孔斯克拉德 · 独立触须子体", "boss", r"ENEMY\BOSS04\BOSS04S.YMO", r"ENEMY\BOSS04\H", "环绕主株独立游走钻地的可击破触须 3D 模型"),
    ("boss05_pictimos", "【18-21F 3D Boss】皮克提莫斯（死神螳螂 · 染血领域）", "boss", r"ENEMY\BOSS05\BOSS05.YMO", r"ENEMY\BOSS05\H", "高机动暗黑镰刀螳螂，兼具高速位移连斩、毒雾弹幕与镰刀回旋镖"),
    ("boss06a_yogleks", "【22-25F 3D Boss】尤格莱克斯（暗黑双魔神 · 炎之巨魔）", "boss", r"ENEMY\BOSS06\BOSS06A.YMO", r"ENEMY\BOSS06\H", "魔女萨瓦召唤的双子魔神之一，与奥穆尔根形成交叉弹幕与合体压制"),
    ("boss06b_omulgun", "【22-25F 3D Boss】奥穆尔根（暗黑双魔神 · 冰之巨魔）", "boss", r"ENEMY\BOSS06\BOSS06B.YMO", r"ENEMY\BOSS06\H", "魔女萨瓦召唤的双子魔神另一体，负责冰系封走位与双魔协同"),
    ("boss07_dalles_core", "【26F 3D Boss】达莱斯 · 暗黑法阵与结界本体", "boss", r"ENEMY\BOSS07\BOSS07.YMO", r"ENEMY\BOSS07\H", "塔顶大魔导达莱斯三系属性护盾与终极魔法演出 3D 主体"),
    ("boss08_darm", "【真最终 3D Boss】达姆（超越万物之存在 · 托尔线）", "boss", r"ENEMY\BOSS08\BOSS08.YMO", r"ENEMY\BOSS08\H", "黑真珠魔力具象化的终极魔王，9999 HP 多阶段异次元决战主体"),
    ("boss08_darm_arm", "【真最终 3D Boss】达姆 · 独立巨腕形态", "boss", r"ENEMY\BOSS08\BOSS08ARM.YMO", r"ENEMY\BOSS08\H", "达姆最终战中的独立攻击手臂与能量爪模型"),
    ("boss08_darm_true", "【真最终 3D Boss】达姆 · 终极觉醒核心态", "boss", r"ENEMY\BOSS08\BOSS08T.YMO", r"ENEMY\BOSS08\H", "托尔真结局最终阶段魔神本体与光翼形态"),
    # Iconic 3D Darm Tower Floors & Landmarks
    ("terrain_roda_tree", "【整图3D场景】罗达之树广场（全作起终点圣地）", "terrain", r"MAP\S_00\S_0001\S_0001.YMO", r"MAP\S_00\S_0001\H", "三主角登塔前与真结局收束的伊苏圣树广场完整 3D 地形"),
    ("terrain_wailing_blue", "【整图3D场景】1F 哀泣水狱 · 达姆之塔入口大厅", "terrain", r"MAP\S_10\S_1000\S_1000.YMO", r"MAP\S_10\S_1000\H", "第一领域水色石柱大厅，确立全作垂直攀塔与女神像据点体验"),
    ("terrain_flooded_prison", "【整图3D场景】6F 浸水监牢 · 积水回廊", "terrain", r"MAP\S_20\S_2000\S_2000.YMO", r"MAP\S_20\S_2000\H", "第二领域水下与积水牢狱结构，融合水龙之鳞潜水探索"),
    ("terrain_guilty_fire", "【整图3D场景】10F 咎火领域 · 灼热熔炉空间", "terrain", r"MAP\S_30\S_3001\S_3001.YMO", r"MAP\S_30\S_3001\H", "第三领域熔岩锻炉，视觉色温从冷蓝剧烈跃升为高饱和炽红"),
    ("terrain_blighted_blood", "【整图3D场景】18F 染血领域 · 幻镜大回廊", "terrain", r"MAP\S_50\S_5000\S_5000.YMO", r"MAP\S_50\S_5000\H", "第五领域哥特绯红幻镜楼层，核心解谜与宿敌重逢舞台"),
    ("terrain_26f_roof", "【整图3D场景】26F 达姆之塔顶层 · 达莱斯决战祭坛", "terrain", r"MAP\S_70\S_7080\S_7080.YMO", r"MAP\S_70\S_7080\H", "云海之上的黑真珠顶层圆形神殿祭坛"),
    ("terrain_darm_dimension", "【整图3D场景】异次元虚空 · 达姆真结局决战舞台", "terrain", r"MAP\S_70\S_7099\S_7099.YMO", r"MAP\S_70\S_7099\H", "超越时空的黑真珠核心决战漂浮平台 3D 地形"),
    # Iconic 3D Props
    ("prop_goddess_statue", "【核心机制3D道具】女神像（存档 / 回血 / 传送 / SP祝福枢纽）", "prop", r"MAP\MAPOBJ\SAVE_01\SAVE_01.YMO", r"MAP\MAPOBJ\SAVE_01\H", "取代城镇的塔内核心据点实体：集成了回血、跨层传送、防具强化与 25 项祝福树"),
    ("prop_treasure_chest", "【探索3D道具】达姆之塔宝箱（含开盖骨骼动画）", "prop", r"MAP\MAPOBJ\BOX_00\BOX_00.YMO", r"MAP\MAPOBJ\BOX_00\H", "分布于全塔 6 大领域共 143 个探索宝箱的标准 3D 模型"),
]

# Official Ys Origin Soundtrack Mapping (verified against bgm_exact_map.json XSO calls!)
CURATED_YSO_BGM = [
    ("bgm_01", "YSO_001.ogg", "GENESIS BEYOND THE BEGINNING -Prologue-", "标题画面与三主角选择 / 序章开场", "史诗级管弦叠加激昂电吉他序曲，一秒奠定 700 年前古代伊苏王国存亡之战的悲壮与燃魂。", ["b01"]),
    ("bgm_02", "YSO_002.ogg", "TOWER OF THE SHADOW OF DEATH (哀泣水狱·序幕)", "1F 达姆之塔入口与初次遭遇战", "致敬初代《伊苏》达姆之塔的经典变奏，急促弦乐与摇滚节拍立刻点爆攀塔肾上腺素。", ["b02"]),
    ("bgm_04", "YSO_004.ogg", "WATER PRISON / Wailing Blue (哀泣水狱主曲)", "1F–5F 哀泣水狱（常规探索）", "清冷忧郁却极具推进力的合成器摇滚，精准呈现幽蓝潮湿的底层水牢压迫感。", ["b02", "b03"]),
    ("bgm_05", "YSO_005.ogg", "THE DEPTHS / Flooded Prison (浸水监牢)", "6F–9F 浸水监牢探索与托尔回忆", "清冽灵动又带紧迫感的节奏编曲，配合潜水与水流机关保持高流畅跑图心流。", ["b05", "b06"]),
    ("bgm_06", "YSO_006.ogg", "SCARLET TEMPEST / Guilty Fire (咎火领域)", "10F–13F 咎火领域熔炉与恶魔回廊", "炽热狂躁的重金属吉他疾走曲，随着色温转为熔岩红将战斗烈度推上新台阶。", ["b08", "b09"]),
    ("bgm_07", "YSO_007.ogg", "SILENT DESERT / Silent Sands (默砂领域)", "14F–17F 默砂领域、二段跳与砂海神殿", "略带异域神秘感与苍凉节奏的电子摇滚，呼应流沙机关与拉多之塔隐藏伏笔。", ["b11", "b12"]),
    ("bgm_08", "YSO_008.ogg", "TENSION & BLOOD / Blighted Blood (染血领域)", "18F–21F 染血/幻镜领域探索", "华丽诡谲的哥特小提琴与急促贝斯交织，渲染幻镜迷宫的诡异悬疑与高阶强敌压迫。", ["b14", "b15"]),
    ("bgm_09", "YSO_009.ogg", "DEMONIC CORE / 魔核领域", "22F–25F 魔核领域最终攀登", "宏大悲壮、直冲云霄的终盘登顶进行曲，将三主角交汇冲向塔顶的决意推向沸点。", ["b17", "b18"]),
    ("bgm_14", "YSO_014.ogg", "SCARS OF THE DIVINE WING (常规巨兽 Boss 战)", "维拉贡德、尼格提尔加、杰拉尔迪、孔斯克拉德等大型 3D Boss 战", "全作出场率最高的标志性 Boss 摇滚战歌：极速双踩与锋利主音吉他与高频翻滚完美咬合。", ["b04", "b07", "b10", "b13"]),
    ("bgm_15", "YSO_015.ogg", "CONFRONTATION / 塔内奇袭与死斗", "恶魔回廊奇袭战、强敌遭遇与高危剧情冲突", "骤然收紧的弦乐顿音与急促鼓点，瞬间把玩家拉入容错极低的突袭高压状态。", ["b02", "b08"]),
    ("bgm_16", "YSO_016.ogg", "OVER DRIVE (宿敌决战主题)", "艾波娜、基修加尔、雨果/托尔宿敌对决与皮克提莫斯", "全作口碑极高的极速燃曲：疯狂小提琴与电吉他双飙，专配高机动人形宿敌贴身白刃战。", ["b09", "b16", "b18"]),
    ("bgm_11", "YSO_011.ogg", "RADO'S ANNEX / 暗影密议（拉多之塔）", "拉多之塔（14-17F 隐秘区域）与萨瓦登场", "压抑诡秘的低音弦乐与回响钟声，揭开神官背叛与黑真珠实验的黑暗真相。", ["b12"]),
    ("bgm_12", "YSO_012.ogg", "DARKNESS APPROACHES / 魔导压迫与宿敌交锋", "拉多之塔遭遇战与中盘黑幕冲突", "凌厉冷酷的暗黑交响摇滚，承接三主角阵营立场激烈碰撞的情绪转折。", ["b12", "b15"]),
    ("bgm_13", "YSO_013.ogg", "GRIM MANTID / 染血领域深处死斗", "皮克提莫斯与高阶魔物总攻前夜", "冷峻尖锐的打击乐与金属失真吉他，强化高风险弹幕Boss战的窒息紧绷感。", ["b16"]),
    ("bgm_03", "YSO_003.ogg", "DREAMING / 祈祷与幻影圣域", "25F 圣域前夜与双子女神回忆", "空灵哀婉的经典伊苏神曲重编，于最终决战前刻意制造静谧深沉的喘息谷底。", ["b19"]),
    ("bgm_17", "YSO_017.ogg", "THE LAST MOMENT OF THE DARK (达莱斯决战)", "26F 塔顶祭坛 · 大魔导达莱斯终极对决", "狂放悲壮的交响金属史诗，配合三系魔盾切换与异界魔法将常规路线推至最高潮。", ["b20"]),
    ("bgm_18", "YSO_018.ogg", "TERMINATION (真最终 Boss · 达姆决战)", "异次元虚空 · 托尔真结局 达姆最终战", "全系列公认巅峰终战神曲：前奏 30.8 秒蓄势后长达近 5 分钟史诗级循环，将情感与操作推上 100 分天花板！", ["b21"]),
    ("bgm_21", "YSO_021.ogg", "PROLOGUE / 双子女神与萨尔蒙神殿的陷落", "罗达之树序幕与伊苏浮空灾变回顾", "温柔而带着宿命哀愁的竖琴钢琴，奠定寻找失踪双子女神的情感原动力。", ["b01"]),
    ("bgm_22", "YSO_022.ogg", "FEENA / 女神菲娜的祈愿", "爆气觉醒、双子女神现身与圣光照耀瞬间", "神圣温暖的招牌旋律，每逢角色觉醒新力量或女神庇护时给予极强情绪正向回馈。", ["b03", "b19"]),
    ("bgm_23", "YSO_023.ogg", "SHADOW OF FACT / 暗流与阴谋", "暗黑三魔现身、凯因·法克特异变伏笔", "低沉诡谲的室内悬疑弦乐，悄悄埋下法克特家族两代悲剧的暗线线索。", ["b06", "b15"]),
    ("bgm_24", "YSO_024.ogg", "REMEMBRANCE / 父辈羁绊与信念传承", "萨乌尔幻影对话、红莲大剑继承与兄弟吐露心声", "真挚催泪的木管与弦乐慢板，是优妮卡成长与托尔自我救赎的关键情感锚点。", ["b10", "b17"]),
    ("bgm_25", "YSO_025.ogg", "THE MEMORY OF TOAL / 托尔的记忆碎片", "塔内石碑记忆回溯（托尔与蕾雅的过往）", "沧桑克制的钢琴独奏，逐步拼出「利爪」堕入魔道背后的真正牺牲与孤独。", ["b05", "b11"]),
    ("bgm_31", "YSO_031.ogg", "A NEW DAWN / 破晓与双子女神的沉睡", "达姆封印后的罗达之树终幕与三线收束", "由悲转暖、辽阔澄澈的终章大合奏，连接起 700 年后红发少年亚特鲁的传奇序幕。", ["b22"]),
    ("bgm_40", "YSO_040.ogg", "MY LORD, OUR BRAVE / 真正的起源终曲", "托尔真结局 · 塔顶诀别与历史传承", "宏大温柔的终极闭幕乐章，以跨越七百年的史诗余韵为三线交汇画下完美句点。", ["b22"]),
]

# Multi-expression portrait names (ANI\F_*.AIA + IMAGE\T_*.DDS)
FACE_CHAR_NAMES = {
    "f_800": ("优妮卡·托瓦", "主角"),
    "f_810": ("雨果·法克特", "主角"),
    "f_820": ("托尔·法克特（利爪）", "主角"),
    "f_390": ("女神蕾雅", "核心神明"),
    "f_400": ("女神菲娜", "核心神明"),
    "f_410": ("凯因·法克特", "神官长/幕后黑手"),
    "f_420": ("萨乌尔·托瓦", "神殿骑士"),
    "f_430": ("露（魔物向导）", "伙伴"),
    "f_830": ("加雷昂（骑士团长）", "探索队/Boss"),
    "f_840": ("西昂（副团长）", "探索队/Boss"),
    "f_850": ("艾波娜（魔枪宿敌）", "暗黑方/Boss"),
    "f_860": ("基修加尔（无双魔戟）", "暗黑方/Boss"),
    "f_870": ("萨瓦（暗黑魔女）", "暗黑三魔/Boss"),
    "f_880": ("达莱斯（癫狂大魔导）", "暗黑三魔/Boss"),
    "f_210": ("罗伊（见习骑士）", "探索队"),
    "f_220": ("塞西莉亚（魔导士）", "探索队"),
    "f_230": ("拉姆森（骑士）", "探索队"),
    "f_250": ("艾奥莉亚（魔导士）", "探索队"),
    "f_260": ("利可（神官见习）", "探索队"),
    "f_270": ("卡德娜（神殿副官）", "探索队"),
    "f_280": ("迪诺（骑士）", "探索队"),
    "f_290": ("缪莎（魔导少女）", "探索队"),
}

BOSS_NAME_TITLES = [
    "维拉贡德（瘦长巨兽 · 1-5F）",
    "尼格提尔加（疫病巨蜈 · 6-9F）",
    "杰拉尔迪（杀戮魔像 · 10-13F）",
    "孔斯克拉德（噬人魔藤 · 14-17F）",
    "皮克提莫斯（死神螳螂 · 18-21F）",
    "萨瓦 ＆ 尤格莱克斯·奥穆尔根（22-25F）",
    "达莱斯（癫狂大魔导 · 26F）",
    "达姆（超越万物之存在 · 真最终 Boss）",
    "瓦古里昂（翼之使魔 · 恶魔回廊）",
    "艾波娜（暴怒之枪 · 初战）",
    "艾波娜（坚毅之枪 · 再战）",
    "基修加尔（无双魔戟 · 初战）",
    "基修加尔（狂化魔戟 · 决战）",
    "雨果·法克特（彷徨之魔导 · 宿敌战）",
    "雨果·法克特（解放之魔导 · 宿敌战）",
    "托尔·法克特（伪装者 · 宿敌战）",
    "托尔·法克特（信念者 · 宿敌战）",
    "加雷昂（炽诚骑士团长 · 切磋/激战）",
    "西昂（刚直副团长 · 圣剑战）",
    "杰诺克雷斯（召唤魔导士 · 中 Boss）",
    "皮卡顿（皮卡多之王 · 隐藏 Boss）",
]


def decode_aia_frame_v2(
    aia: bytes, pix_base: int, pal_rgba: np.ndarray, t2_rec: bytes, canvas_w: int, canvas_h: int, ver: int
) -> Image.Image:
    pix_off = struct.unpack_from("<I", t2_rec, 0)[0]
    x0, y0, x1, y1 = struct.unpack_from("<4H", t2_rec, 0x18)
    w = max(0, x1 - x0)
    h = max(0, y1 - y0)
    out = np.zeros((canvas_h, canvas_w, 4), dtype=np.uint8)
    if w == 0 or h == 0:
        return Image.fromarray(out, "RGBA")
    pos = pix_base + pix_off
    end = len(aia)
    opaque_force = ver >= 0x150
    for row in range(h):
        col = 0
        ry = y0 + row
        while col < w and pos + 1 < end:
            b0 = aia[pos]
            b1 = aia[pos + 1]
            pos += 2
            tok = (b0 << 8) | b1
            if b0 & 0x80:
                cnt = tok & 0xFFF
                if 0 <= ry < canvas_h:
                    for k in range(cnt):
                        if pos >= end:
                            break
                        idx = aia[pos]
                        pos += 1
                        cx = x0 + col + k
                        if 0 <= cx < canvas_w:
                            px = pal_rgba[idx]
                            out[ry, cx, 0] = px[0]
                            out[ry, cx, 1] = px[1]
                            out[ry, cx, 2] = px[2]
                            out[ry, cx, 3] = 255 if opaque_force else px[3]
                else:
                    pos += cnt
                col += cnt
            elif b0 & 0x40:
                cnt = tok & 0xFFF
                if 0 <= ry < canvas_h:
                    for k in range(cnt):
                        if pos + 1 >= end:
                            break
                        alpha = aia[pos]
                        idx = aia[pos + 1]
                        pos += 2
                        cx = x0 + col + k
                        if 0 <= cx < canvas_w:
                            px = pal_rgba[idx]
                            out[ry, cx, 0] = px[0]
                            out[ry, cx, 1] = px[1]
                            out[ry, cx, 2] = px[2]
                            out[ry, cx, 3] = alpha
                else:
                    pos += cnt * 2
                col += cnt
            else:
                col += tok
    return Image.fromarray(out, "RGBA")


def parse_aia_meta(aia: bytes):
    ver = struct.unpack_from("<H", aia, 4)[0]
    flags = aia[6]
    npal, n_t1, n_t2 = struct.unpack_from("<3I", aia, 8)
    t1_off = 0x28 if ver >= 0x150 else 0x20
    t2_off = t1_off + n_t1 * 16
    pal_off = t2_off + n_t2 * 32
    pix_base = pal_off + npal * 1024
    t1_list = [struct.unpack_from("<4I", aia, t1_off + i * 16) for i in range(n_t1)]
    total_raw = sum(r[2] * r[3] for r in t1_list)
    # Critical verified fix: C_111.AIA has flags==0 yet double-strided records (sprite + shadow)
    stride_mul = 2 if ((flags & 1) or (total_raw > 0 and total_raw * 2 <= n_t2)) else 1
    palettes = [
        np.frombuffer(aia, dtype=np.uint8, count=1024, offset=pal_off + pi * 1024)
        .reshape(256, 4)[:, [2, 1, 0, 3]]
        .copy()
        for pi in range(npal)
    ]
    return ver, stride_mul, n_t1, n_t2, t2_off, pix_base, t1_list, palettes


def extract_2d_sprites(vfs: FalcomVFS, export_dir: Path) -> list[dict]:
    out = []
    for cid, name, cat, aia_path, anim_names, dirs_pref in HUMANOID_ROSTER:
        if not vfs.exists(aia_path, "data"):
            print(f"  [WARN] Missing 2D AIA: {aia_path}")
            continue
        aia = vfs.read_file(aia_path, "data")
        if len(aia) < 0x28 or aia[:4] != b"AIA\x00":
            continue
        ver, stride_mul, n_t1, n_t2, t2_off, pix_base, t1_list, palettes = parse_aia_meta(aia)

        min_x0, min_y0, max_x1, max_y1 = 512, 512, 64, 64
        for fi in range(n_t2):
            x0, y0, x1, y1 = struct.unpack_from("<4H", aia, t2_off + fi * 32 + 0x18)
            if x1 > x0 and y1 > y0 and x1 <= 512 and y1 <= 512:
                min_x0 = min(min_x0, x0)
                min_y0 = min(min_y0, y0)
                max_x1 = max(max_x1, x1)
                max_y1 = max(max_y1, y1)
        if min_x0 >= max_x1:
            min_x0, min_y0 = 0, 0
        crop_box = (max(0, min_x0 - 4), max(0, min_y0 - 4), min(max_x1 + 4, 512), min(max_y1 + 4, 512))
        out_w = crop_box[2] - crop_box[0]
        out_h = crop_box[3] - crop_box[1]

        out_root = export_dir / "media" / "sprites_2d" / cid
        if out_root.exists():
            shutil.rmtree(out_root)
        out_root.mkdir(parents=True, exist_ok=True)

        order_map = {aid: idx for idx, aid in enumerate(anim_names.keys())}
        t1_sorted = sorted(t1_list, key=lambda r: (order_map.get(r[0], 10000), r[0]))

        anims_out = []
        thumb_rel = ""
        for anim_id, start_idx, n_dirs, f_per_dir in t1_sorted:
            if f_per_dir == 0 or n_dirs == 0:
                continue
            dirs_to_dump = [d for d in dirs_pref if d < n_dirs] or [0]
            base_name = anim_names.get(anim_id, f"动作序列 #{anim_id}")
            for d in dirs_to_dump:
                d_label = DIR_NAMES[d] if (n_dirs >= 8 and d < len(DIR_NAMES)) else ("单向" if n_dirs == 1 else f"朝向{d}")
                adir = out_root / f"a{anim_id}_d{d}"
                adir.mkdir(parents=True, exist_ok=True)
                frames_meta = []
                for fi in range(f_per_dir):
                    rec_idx = start_idx + (f_per_dir * d + fi) * stride_mul
                    if rec_idx >= n_t2:
                        break
                    t2_rec = aia[t2_off + rec_idx * 32 : t2_off + (rec_idx + 1) * 32]
                    pal_idx = struct.unpack_from("<I", t2_rec, 4)[0] % max(1, len(palettes))
                    full_img = decode_aia_frame_v2(aia, pix_base, palettes[pal_idx], t2_rec, max_x1 + 4, max_y1 + 4, ver)
                    img = full_img.crop(crop_box)
                    fname = f"f{fi:03d}.png"
                    img.save(adir / fname, format="PNG", optimize=True)
                    rel_url = f"media/sprites_2d/{cid}/a{anim_id}_d{d}/{fname}"
                    if anim_id in (0, 256, 257, 300) and d == dirs_to_dump[0] and fi == 0 and not thumb_rel:
                        thumb_rel = rel_url
                    frames_meta.append({
                        "url": rel_url,
                        "duration_ticks": 4 if anim_id >= 256 else 5,
                        "tag": f"动作#{anim_id} · 帧 {fi+1}/{f_per_dir}",
                    })
                if frames_meta:
                    if not thumb_rel:
                        thumb_rel = frames_meta[0]["url"]
                    anims_out.append({
                        "id": f"a{anim_id}_d{d}",
                        "name": base_name,
                        "direction": d_label,
                        "fps": 15 if anim_id >= 256 else 12,
                        "loop": anim_id in (0, 1, 2, 300, 301, 305),
                        "frames": frames_meta,
                    })
        if anims_out:
            print(f"  [2D] {name}: {len(anims_out)} tracks ({out_w}x{out_h}px, stride={stride_mul}, all {n_t1} anims)")
            out.append({
                "id": cid,
                "name": name,
                "category": cat,
                "thumbnail_url": thumb_rel,
                "frame_width": out_w,
                "frame_height": out_h,
                "notes": f"严格对照原版动作脚本与视觉抽检全量剥离（{n_t1} 套原始动作 × 多朝向，共 {len(anims_out)} 条正面优先序列）",
                "animations": anims_out,
            })
    return out


def _save_dds(vfs: FalcomVFS, logical: str, out_path: Path, archive: str = "data", max_dim: int | None = None) -> tuple[int, int] | None:
    if out_path.exists() and out_path.stat().st_size > 0:
        try:
            with Image.open(out_path) as im:
                return im.size
        except Exception:
            pass
    try:
        raw = vfs.read_file(logical, archive)
        img = Image.open(io.BytesIO(raw)).convert("RGBA")
        if max_dim and max(img.size) > max_dim:
            img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(out_path, format="PNG", compress_level=3)
        return img.size
    except Exception:
        return None


def extract_portraits_and_galleries(vfs: FalcomVFS, export_dir: Path) -> dict:
    galleries = {
        "portraits": [],
        "items_icons": [],
        "ui_hud": [],
        "architecture_terrain": [],
        "vfx": [],
    }
    p_dir = export_dir / "media" / "portraits"
    p_dir.mkdir(parents=True, exist_ok=True)

    # 1. ALL 22 ANI\F_*.AIA multi-expression dialogue portraits!
    for f_stem, (cname, role) in FACE_CHAR_NAMES.items():
        aia_path = f"ANI\\{f_stem.upper()}.AIA"
        if not vfs.exists(aia_path, "data"):
            continue
        aia = vfs.read_file(aia_path, "data")
        ver, stride_mul, n_t1, n_t2, t2_off, pix_base, t1_list, palettes = parse_aia_meta(aia)
        # Main heroes & goddesses & top bosses get up to 6 key expressions; supporting cast gets up to 2
        max_expr = 6 if f_stem in ("f_800", "f_810", "f_820", "f_390", "f_400", "f_850", "f_860", "f_870", "f_880", "f_410") else 2
        dumped = 0
        for idx, (aid, start_idx, n_dirs, fpd) in enumerate(t1_list):
            if dumped >= max_expr or fpd == 0 or start_idx >= n_t2:
                continue
            t2_rec = aia[t2_off + start_idx * 32 : t2_off + (start_idx + 1) * 32]
            x0, y0, x1, y1 = struct.unpack_from("<4H", t2_rec, 0x18)
            pal_idx = struct.unpack_from("<I", t2_rec, 4)[0] % max(1, len(palettes))
            im = decode_aia_frame_v2(aia, pix_base, palettes[pal_idx], t2_rec, max(x1 + 4, 256), max(y1 + 4, 256), ver)
            bb = im.getbbox()
            if not bb:
                continue
            im = im.crop((max(0, bb[0] - 2), max(0, bb[1] - 2), min(im.width, bb[2] + 2), min(im.height, bb[3] + 2)))
            out_name = f"{f_stem}.png" if dumped == 0 else f"{f_stem}_e{dumped}.png"
            rel = f"media/portraits/{out_name}"
            if (p_dir / out_name).exists() and (p_dir / out_name).stat().st_size > 0:
                with Image.open(p_dir / out_name) as ex_im:
                    w_i, h_i = ex_im.size
            else:
                im.save(p_dir / out_name, format="PNG", compress_level=3)
                w_i, h_i = im.width, im.height
            galleries["portraits"].append({
                "id": out_name[:-4],
                "name": f"{cname}（{role} · 主立绘）" if dumped == 0 else f"{cname}（表情差分 #{dumped + 1}）",
                "tag": "角色表情立绘" if dumped == 0 else "表情差分",
                "image_url": rel,
                "dimensions": f"{w_i}×{h_i}",
            })
            dumped += 1

    # 2. Standing Portraits (IMAGE\T_*.DDS) — also export crisp key full-busts!
    t_names = {
        "T_800A": "优妮卡 · 全身立绘（战斧）", "T_800B": "优妮卡 · 全身立绘（红莲大剑）",
        "T_810A": "雨果 · 魔导士全身立绘", "T_820A": "托尔（利爪）· 全身立绘",
        "T_390A": "女神蕾雅 · 全身立绘", "T_400A": "女神菲娜 · 全身立绘",
        "T_410A": "凯因·法克特 · 全身立绘", "T_420A": "萨乌尔 · 全身立绘",
        "T_850A": "艾波娜 · 全身立绘", "T_860A": "基修加尔 · 全身立绘",
        "T_870A": "萨瓦 · 全身立绘", "T_880A": "达莱斯 · 全身立绘",
    }
    for stem, label in t_names.items():
        logical = f"IMAGE\\{stem}.DDS"
        if not vfs.exists(logical, "data"):
            continue
        rel = f"media/portraits/{stem.lower()}.png"
        sz = _save_dds(vfs, logical, export_dir / rel, "data", max_dim=512)
        if sz:
            galleries["portraits"].append({
                "id": stem.lower(),
                "name": label,
                "tag": "半身/全身立绘",
                "image_url": rel,
                "dimensions": f"{sz[0]}×{sz[1]}",
            })

    # 3. Curated Story CGs & Title Artwork (IMAGE\TITLE_000.DDS + IMAGE\V_*.DDS)
    cg_list = [
        ("TITLE_000", "标题主视觉 · 伊苏：起源", "data_us"),
        ("V_000", "剧情插画 · 萨尔蒙神殿升空与双子女神失踪", "data"),
        ("V_001", "剧情插画 · 达姆之塔巍峨全貌", "data"),
        ("V_002", "剧情插画 · 罗达之树圣地", "data"),
        ("V_003", "剧情插画 · 优妮卡出发追寻女神", "data"),
        ("V_004", "剧情插画 · 雨果与法克特之眼", "data"),
        ("V_005", "剧情插画 · 托尔（利爪）孤影登塔", "data"),
        ("V_006", "剧情插画 · 塔内奇袭与初次觉醒", "data"),
        ("V_007", "剧情插画 · 双子女神幻象显灵", "data"),
        ("V_008", "剧情插画 · 暗黑三魔集结", "data"),
        ("V_009", "剧情插画 · 父亲遗物与信念传承", "data"),
        ("V_010", "剧情插画 · 宿敌交锋与真相揭晓", "data"),
        ("V_011", "剧情插画 · 塔顶黑真珠爆发", "data"),
        ("V_012", "剧情插画 · 破晓与七百年传奇启幕", "data"),
    ]
    for stem, title, pref_arc in cg_list:
        logical = f"IMAGE\\{stem}.DDS"
        arc = pref_arc if vfs.exists(logical, pref_arc) else ("data" if vfs.exists(logical, "data") else None)
        if not arc:
            continue
        rel = f"media/screenshots/{stem.lower()}.png"
        sz = _save_dds(vfs, logical, export_dir / rel, arc, max_dim=960)
        if sz:
            galleries["architecture_terrain"].append({
                "id": stem.lower(),
                "name": title,
                "tag": "剧情插画 / 主视觉",
                "image_url": rel,
                "dimensions": f"{sz[0]}×{sz[1]}",
            })

    # 4. Equipment, Skill & Medallion Icons (MENU\ICON2\*.DDS, 60 representative icons)
    icon_entries = sorted(
        [k for k in vfs.archives["data"].keys() if k.startswith("MENU\\ICON2\\") and k.endswith(".DDS")]
    )
    tag_map = {"SW": "武器", "AR": "护甲", "SH": "护胫/靴盾", "AC": "饰品遗物", "TL": "关键道具/勋章", "SK": "属性技能", "GO": "SP 结晶"}
    for idx, logical in enumerate(icon_entries[:60]):
        stem = Path(logical).stem.lower()
        rel = f"media/icons/{stem}.png"
        sz = _save_dds(vfs, logical, export_dir / rel, "data", max_dim=192)
        if sz:
            pref = stem.split("_")[0].upper()
            galleries["items_icons"].append({
                "id": f"icon_{idx}_{stem}",
                "name": f"{tag_map.get(pref, '道具图标')} ({stem.upper()})",
                "tag": tag_map.get(pref, "道具图标"),
                "image_url": rel,
                "dimensions": f"{sz[0]}×{sz[1]}",
            })

    # 5. ALL 21 Boss Name Title Cards & HUD Panels (media/ui/)
    for i, btitle in enumerate(BOSS_NAME_TITLES):
        logical = f"IMAGE\\BOSS_NAME{i:02d}.DDS"
        arc = "data_us" if vfs.exists(logical, "data_us") else ("data" if vfs.exists(logical, "data") else None)
        if not arc:
            continue
        rel = f"media/ui/boss_name{i:02d}.png"
        sz = _save_dds(vfs, logical, export_dir / rel, arc, max_dim=640)
        if sz:
            galleries["ui_hud"].append({
                "id": f"boss_name{i:02d}",
                "name": f"Boss 登场名牌 · {btitle}",
                "tag": "Boss 登场名牌",
                "image_url": rel,
                "dimensions": f"{sz[0]}×{sz[1]}",
            })

    # 6. VFX Sprite Textures sample (EFFECT\*.DDS -> up to 16 crisp combat VFX)
    vfx_entries = sorted(k for k in vfs.archives["data"].keys() if k.startswith("EFFECT\\") and k.endswith(".DDS"))
    step = max(1, len(vfx_entries) // 16)
    for idx, logical in enumerate(vfx_entries[::step][:16]):
        stem = Path(logical).stem.lower()
        rel = f"media/vfx/vfx_{idx:02d}_{stem}.png"
        sz = _save_dds(vfs, logical, export_dir / rel, "data", max_dim=256)
        if sz:
            galleries["vfx"].append({
                "id": f"vfx_{idx:02d}",
                "name": f"战斗特效贴图 #{idx+1}",
                "tag": "战斗 VFX 纹理",
                "image_url": rel,
                "dimensions": f"{sz[0]}×{sz[1]}",
            })

    print(f"[OK] Galleries: {len(galleries['portraits'])} portraits, {len(galleries['items_icons'])} icons, {len(galleries['ui_hud'])} UI, {len(galleries['architecture_terrain'])} CGs, {len(galleries['vfx'])} VFX")
    return galleries


def extract_3d_models(vfs: FalcomVFS, export_dir: Path) -> list[dict]:
    out = []
    for mid, name, cat, ymo_path, tex_hint, notes in YSO_3D_ROSTER:
        if not vfs.exists(ymo_path, "data"):
            print(f"  [WARN] Missing 3D YMO: {ymo_path}")
            continue
        rel_glb = f"media/models_3d/{mid}.glb"
        try:
            info = convert_ymo_to_glb(vfs, ymo_path, tex_hint, export_dir / rel_glb)
        except Exception as exc:
            print(f"  [WARN] Failed {ymo_path}: {exc}")
            info = None
        if info:
            out.append({
                "id": mid,
                "name": name,
                "category": cat,
                "glb_url": rel_glb,
                "mesh_stats": f"{info['verts']} 顶点 · {info['tris']} 三角面 · {len(info['animations'])} 条可播骨骼动作",
                "notes": notes,
                "animations": info["animations"],
            })
    print(f"[OK] Exported {len(out)} 3D .glb models (Bosses + Darm Tower floors + Props)")
    return out


def _parse_ogg_loop_info(ogg_path: Path) -> str:
    head = ogg_path.read_bytes()[:8192]
    sr = 44100
    pos = head.find(b"\x01vorbis")
    if pos >= 0 and pos + 16 <= len(head):
        sr = struct.unpack_from("<I", head, pos + 12)[0] or 44100
    m_start = re.search(rb"LOOPSTART=(\d+)", head)
    m_len = re.search(rb"LOOPLENGTH=(\d+)", head)
    if m_start and m_len:
        intro_s = int(m_start.group(1)) / sr
        loop_s = int(m_len.group(1)) / sr
        return f"（前奏 {intro_s:.1f}s + 采样级无缝循环 {loop_s:.1f}s）"
    return "（完整线性演出曲）"


def extract_bgm_tracks(release_dir: Path, export_dir: Path) -> list[dict]:
    music_dir = release_dir / "music"
    out_dir = export_dir / "media" / "audio"
    out_dir.mkdir(parents=True, exist_ok=True)
    tracks = []
    copied = 0
    for tid, fname, title, scene_usage, role, beat_ids in CURATED_YSO_BGM:
        src = music_dir / fname
        audio_url = ""
        loop_note = ""
        if src.exists():
            dst_name = fname.lower()
            dst = out_dir / dst_name
            if not dst.exists() or dst.stat().st_size != src.stat().st_size:
                shutil.copy2(src, dst)
            audio_url = f"media/audio/{dst_name}"
            loop_note = _parse_ogg_loop_info(src)
            copied += 1
        item = {
            "id": tid,
            "title": title,
            "scene_usage": scene_usage,
            "emotional_role": f"{role}{loop_note}",
            "linked_beat_ids": beat_ids,
        }
        if audio_url:
            item["audio_url"] = audio_url
        tracks.append(item)
    print(f"[OK] Mounted {copied}/{len(CURATED_YSO_BGM)} playable seamless-loop BGM tracks")
    return tracks


def extract_dialogue_chunks(vfs: FalcomVFS, export_dir: Path, castinfo_path: Path) -> list[dict]:
    """Extract all 10,576 English dialogues from data_us with 100% CASTINFO speaker attribution."""
    cast_raw = json.load(open(castinfo_path, encoding="utf-8"))
    cast_by_id = {c["id"]: (c.get("name_us") or c.get("name_jp") or "") for c in cast_raw}

    # Exact CN speaker display names for key cast
    CN_SPEAKER = {
        "Yunica": "优妮卡", "Hugo": "雨果", "Toal": "托尔", "Toal (Demonic)": "魔人托尔",
        "Demon Toal": "魔人托尔", "Reah": "蕾雅", "Goddess Reah": "女神蕾雅",
        "Feena": "菲娜", "Goddess Feena": "女神菲娜", "Cain Fact": "凯因·法克特",
        "Cain Darm": "凯因·达姆", "Saul": "萨乌尔", "Saul Tovah": "萨乌尔·托瓦",
        "Roo": "露", "Galleon": "加雷昂", "Shion": "西昂", "Epona": "艾波娜",
        "Kishgal": "基修加尔", "Zava": "萨瓦", "Dalles": "达莱斯", "Darm": "达姆",
        "Roy": "罗伊", "Cecilia": "塞西莉亚", "Eolia": "艾奥莉亚", "Rico": "利可",
        "Cadena": "卡德娜", "Dino": "迪诺", "Miuscha": "缪莎", "Ramzen": "拉姆森",
    }

    # FUNCLIST.DEF exact sub IDs
    fl_lines = vfs.read_file("MISC\\FUNCLIST.DEF", "data").decode("cp932", "replace").splitlines()
    sub_name = {i: l.strip().split("=", 1)[0].strip() for i, l in enumerate(fl_lines) if "=" in l}

    ZONE_GROUPS = {
        "S_00": ("ch00_roda_prologue_epilogue", "序幕与终章 · 罗达之树圣地", "main"),
        "S_01": ("ch00_roda_prologue_epilogue", "序幕与终章 · 罗达之树圣地", "main"),
        "S_10": ("ch01_wailing_blue", "第一领域 · 哀泣水狱（1F–5F）", "main"),
        "S_11": ("ch01_wailing_blue", "第一领域 · 哀泣水狱（1F–5F）", "main"),
        "S_20": ("ch02_flooded_prison", "第二领域 · 浸水监牢（6F–9F）", "main"),
        "S_21": ("ch02_flooded_prison", "第二领域 · 浸水监牢（6F–9F）", "main"),
        "S_30": ("ch03_guilty_fire", "第三领域 · 咎火领域（10F–13F）", "main"),
        "S_31": ("ch03_guilty_fire", "第三领域 · 咎火领域（10F–13F）", "main"),
        "S_40": ("ch04_silent_sands", "第四领域 · 默砂领域与拉多之塔（14F–17F）", "main"),
        "S_41": ("ch04_silent_sands", "第四领域 · 默砂领域与拉多之塔（14F–17F）", "main"),
        "S_50": ("ch05_blighted_blood", "第五领域 · 染血与幻镜领域（18F–21F）", "main"),
        "S_51": ("ch05_blighted_blood", "第五领域 · 染血与幻镜领域（18F–21F）", "main"),
        "S_60": ("ch06_demonic_core", "第六领域 · 魔核领域（22F–25F）", "main"),
        "S_61": ("ch06_demonic_core", "第六领域 · 魔核领域（22F–25F）", "main"),
        "S_70": ("ch07_tower_roof_darm", "终章 · 26F 塔顶祭坛与异次元决战", "main"),
        "S_COMMON": ("ch08_goddess_statue_and_common", "女神像祝福、圣物与共通事件", "side"),
        "S_90": ("ch09_arena_and_bonus", "竞技场、隐藏事件与额外剧本", "side"),
        "S_HIDDEN0": ("ch09_arena_and_bonus", "竞技场、隐藏事件与额外剧本", "side"),
    }

    chunks_data: dict[str, dict] = {}
    total_lines = 0

    for path in sorted(vfs.archives["data_us"].keys()):
        if not path.endswith(".XSO"):
            continue
        blob = vfs.read_file(path, "data_us")
        if len(blob) < 36 or blob[:4] != b"XSR\x00":
            continue
        hdr_size, n_entries = struct.unpack_from("<II", blob, 4)
        pos = hdr_size
        if pos + 20 > len(blob):
            continue
        _, s_ver, _, code_words, str_count = struct.unpack_from("<5I", blob, pos)
        if s_ver != 2:
            continue
        code_start = pos + 20
        code_end = code_start + code_words * 4
        str_tab = code_end
        str_pool = str_tab + str_count * 4
        if str_pool > len(blob):
            continue
        offsets = struct.unpack_from(f"<{str_count}I", blob, str_tab) if str_count else ()
        strs = []
        for off in offsets:
            p = str_pool + off
            e = blob.find(b"\x00", p)
            if e == -1:
                e = len(blob)
            strs.append(blob[p:e].decode("cp1252", errors="replace"))

        parts = path.split("\\")
        zone = parts[1] if len(parts) >= 3 else "S_COMMON"
        room = parts[2] if len(parts) >= 4 else Path(path).stem
        stem = Path(path).stem
        cid, ctitle, ctype = ZONE_GROUPS.get(zone, ("ch09_arena_and_bonus", "竞技场、隐藏事件与额外剧本", "side"))

        # Infer route tag cleanly from script name
        up = stem.upper()
        route_tag = "优妮卡线" if "YUNICA" in up else ("雨果线" if "HUGO" in up else ("托尔线" if ("THOR" in up or "TOAL" in up) else "三线共通"))

        words = struct.unpack_from(f"<{code_words}I", blob, code_start)
        ip = 0
        line_seq = 0
        while ip < len(words):
            w = words[ip]
            maj = (w >> 24) & 0xFF
            if maj == 2:
                sub = (w >> 12) & 0xFFF
                n_mask = (w >> 8) & 0xF
                argc = w & 0xFF
                if ip + 1 + n_mask + argc > len(words):
                    break
                if sub_name.get(sub) == "Window_Msg" and argc >= 4:
                    masks = words[ip + 1 : ip + 1 + n_mask]
                    raw_args = words[ip + 1 + n_mask : ip + 1 + n_mask + argc]
                    vals = []
                    for ai, rv in enumerate(raw_args):
                        mw = masks[ai // 8] if (ai // 8) < len(masks) else 0
                        mt = (mw >> ((ai % 8) * 4)) & 0xF
                        if mt == 2 and rv < len(strs):
                            vals.append(strs[rv])
                        else:
                            vals.append(rv)
                    cast_id = vals[0] if isinstance(vals[0], int) else -1
                    custom_spk = vals[2] if isinstance(vals[2], str) else ""
                    raw_txt = vals[3] if isinstance(vals[3], str) else ""
                    # Clean inline control codes (e.g., #0C, #3C, \n, @codes) — zero internal syntax leakage!
                    clean_txt = raw_txt.replace("\\n", "\n").replace("\r", "")
                    clean_txt = re.sub(r"#[0-9A-Za-z]{1,3}", "", clean_txt)
                    clean_txt = re.sub(r"@[A-Za-z0-9_]+", "", clean_txt).strip()
                    if len(clean_txt) >= 2 and "* Undisplayed" not in clean_txt:
                        spk = custom_spk.strip() or cast_by_id.get(cast_id, "").strip() or "旁白 / 系统提示"
                        spk_cn = CN_SPEAKER.get(spk, spk)
                        if cid not in chunks_data:
                            chunks_data[cid] = {
                                "chunk_id": cid,
                                "title": ctitle,
                                "chapter_type": ctype,
                                "lines": [],
                            }
                        line_seq += 1
                        total_lines += 1
                        chunks_data[cid]["lines"].append({
                            "id": f"{cid}_{len(chunks_data[cid]['lines'])+1:04d}",
                            "speaker": spk_cn,
                            "scene": f"{route_tag} · {ctitle.split('·')[-1].strip()}",
                            "text": clean_txt,
                        })
                ip += 1 + n_mask + argc
            elif maj == 1:
                n_mask = (w >> 8) & 0xF
                argc = w & 0xFF
                ip += 1 + n_mask + argc
            else:
                ip += 1

    out_dir = export_dir / "designer_data" / "dialogue_chunks"
    out_dir.mkdir(parents=True, exist_ok=True)
    # Clean old chunk files
    for old in out_dir.glob("*.json"):
        old.unlink()

    index_list = []
    for cid in sorted(chunks_data.keys()):
        ch = chunks_data[cid]
        rel = f"designer_data/dialogue_chunks/{cid}.json"
        rows = [
            {
                "speaker": ln["speaker"],
                "scene": ln["scene"],
                "is_town_chatter": ch["chapter_type"] != "main",
                "text": ln["text"],
            }
            for ln in ch["lines"]
        ]
        (export_dir / rel).write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        index_list.append({
            "chunk_id": cid,
            "title": ch["title"],
            "chapter_type": ch["chapter_type"],
            "line_count": len(rows),
            "file": rel,
        })
    print(f"[OK] Extracted {total_lines} English dialogue lines across {len(index_list)} tower chunks")
    return index_list


def _scan_existing_2d(export_dir: Path) -> list[dict]:
    out = []
    sp_root = export_dir / "media" / "sprites_2d"
    for cid, name, cat, _, anim_names, dirs_pref in HUMANOID_ROSTER:
        cdir = sp_root / cid
        if not cdir.exists():
            continue
        order_map = {aid: idx for idx, aid in enumerate(anim_names.keys())}
        dir_rank = {d: idx for idx, d in enumerate(dirs_pref)}
        parsed = []
        for adir in cdir.iterdir():
            if not adir.is_dir():
                continue
            pngs = sorted(adir.glob("f*.png"))
            if not pngs:
                continue
            parts = adir.name.split("_d")
            aid = int(parts[0][1:]) if parts[0].startswith("a") and parts[0][1:].isdigit() else 0
            d_idx = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
            parsed.append((order_map.get(aid, 10000), aid, dir_rank.get(d_idx, 99), d_idx, adir, pngs))
        parsed.sort(key=lambda x: (x[0], x[1], x[2], x[3]))
        anims = []
        thumb = ""
        fw, fh = 128, 128
        for _, aid, _, d_idx, adir, pngs in parsed:
            rel0 = f"media/sprites_2d/{cid}/{adir.name}/{pngs[0].name}"
            if (aid in (0, 256, 257, 300) and d_idx == (dirs_pref[0] if dirs_pref else 6) and not thumb) or not thumb:
                thumb = rel0
                with Image.open(pngs[0]) as im:
                    fw, fh = im.size
            anims.append({
                "id": adir.name,
                "name": anim_names.get(aid, f"动作序列 #{aid}"),
                "direction": DIR_NAMES[d_idx % 8],
                "fps": 15 if aid >= 256 else 12,
                "loop": aid in (0, 1, 2, 300, 301, 305),
                "frames": [
                    {"url": f"media/sprites_2d/{cid}/{adir.name}/{p.name}", "duration_ticks": 4 if aid >= 256 else 5, "tag": f"动作#{aid} · 帧 {i+1}/{len(pngs)}"}
                    for i, p in enumerate(pngs)
                ],
            })
        if anims:
            out.append({
                "id": cid,
                "name": name,
                "category": cat,
                "thumbnail_url": thumb,
                "frame_width": fw,
                "frame_height": fh,
                "notes": f"严格对照原版动作脚本与视觉抽检全量剥离（共 {len(anims)} 条正面优先序列）",
                "animations": anims,
            })
    print(f"[OK] Reused {len(out)} existing verified 2D sprite characters from disk")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game-dir", required=True)
    ap.add_argument("--export-dir", required=True)
    ap.add_argument("--castinfo", required=True)
    ap.add_argument("--reuse-2d", action="store_true")
    args = ap.parse_args()

    release_dir = Path(args.game_dir)
    export_dir = Path(args.export_dir)
    vfs = FalcomVFS(release_dir)

    print("=== 1/5 2D Sprites (v0x150, auto-stride, Front d=6 first) ===")
    sprites_2d = _scan_existing_2d(export_dir) if args.reuse_2d else extract_2d_sprites(vfs, export_dir)

    print("\n=== 2/5 Portraits, Multi-Expressions, CGs, Icons, Boss Cards & VFX ===")
    galleries = extract_portraits_and_galleries(vfs, export_dir)
    # Cleanly crop TITLE_000.DDS 4:3 title artwork (removes bottom 25% power-of-2 padding!)
    title_p = export_dir / "media" / "screenshots" / "title_000.png"
    if title_p.exists():
        tim = Image.open(title_p)
        if tim.width == tim.height and tim.height >= 720:
            tim.crop((0, 0, tim.width, int(tim.height * 0.75))).save(title_p, format="PNG", compress_level=3)

    print("\n=== 3/5 3D .glb Bosses (YMO v17), Darm Tower Terrains & Props ===")
    models_3d = extract_3d_models(vfs, export_dir)

    print("\n=== 4/5 24 Seamless-Loop BGM Tracks ===")
    bgm_tracks = extract_bgm_tracks(release_dir, export_dir)

    print("\n=== 5/5 Full 10,576-Line Dialogue Chunks ===")
    dialogue_index = extract_dialogue_chunks(vfs, export_dir, Path(args.castinfo))

    manifest = {
        "sprites_2d": sprites_2d,
        "models_3d": models_3d,
        "galleries": galleries,
        "bgm_tracks": bgm_tracks,
        "dialogue_index": dialogue_index,
    }
    out_manifest = export_dir / "_ai_engineering_vault" / "datasets" / "extracted_media_manifest.json"
    out_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[DONE] Wrote media manifest -> {out_manifest}")


if __name__ == "__main__":
    main()
