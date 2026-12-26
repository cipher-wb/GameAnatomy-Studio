"""Build M1 (Narrative Bible) and M5 (Combat & Skills Encyclopedia) for Wizard of Legend 2.

Zero-code pure designer data backed 100% by verified Rashomon dialogues, real portraits,
5 real elemental Arcana .mp4 demo videos, and 17 textured 3D .glb character/boss models.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def build_m1(export_dir: Path, media_manifest: dict[str, Any]) -> dict[str, Any]:
    chunks = media_manifest.get("dialogue_chunks", [])
    total_lines = sum(c.get("line_count", 0) for c in chunks)
    main_lines = sum(c.get("line_count", 0) for c in chunks if c.get("category") in ("main_story", "trials_events"))
    chatter_lines = total_lines - main_lines

    m1 = {
        "core_theme": {
            "logline": "一名无名试炼法师踏入悬浮于拉诺瓦天空的混沌试炼场，在导师团与奇人商客的见证下突破三大群落与五大元素议会，最终直面渴望退隐却受混沌束缚的前代传说法师哲罗姆，以实战证明自己配得上传奇之名。",
            "central_theme": "力量本身只是粗糙的素材，唯有在反复失败、流派组合与对混沌的敬畏中锤炼技艺，才能真正配得上“传说法师”的桂冠——真正的传承不是消灭前人，而是接过前人再也背不动的重担。",
            "emotional_core": "Roguelite 屡败屡战的轻喜剧温情与营地归属感 × 从学徒成长为掌控混沌的宗师爽感 × 英雄迟暮寻找接班人的幽默与释然。",
            "narrative_devices": [
                "哈迪斯式黑板响应式叙事：每次阵亡回城，导师与商人都会精准吐槽你的死因、刚入手的奥术、强化变体与遗物组合",
                "多周目渐进揭秘：通关 1 次仅是开始，每次击败哲罗姆都会解锁新的混沌奥术与 NPC 专属多周目庆功线（多达 7 轮递进台词）",
                "反差萌喜剧群像：表面威严的传说法师躲在门后和乌鸦学弹尤克里里，两只青蛙商人靠玩家的通关赌约谈起了恋爱",
                "契约板玩法叙事融合：62 项试炼契约自带赛吉克、穆林夫人、纳兹拉丁与阿莱西亚的专属评语，把机制教学织入角色性格"
            ],
            "structure_model": "hero_journey",
            "main_story_only_synopsis": "在魔法兴盛的拉诺瓦大陆，渴望成为新一代「传说法师」的年轻挑战者乘传送阵抵达浮空岛试炼宅邸。在奥术导师赛吉克与遗物历史学家穆林夫人的引导下，挑战者选定初始元素流派并踏入不断重组的浮空试炼迷宫。旅途依次穿越被巨兽巴哈杜尔与阿克兰盘踞的原始丛林、由沙暴女巫贾巴拉掌控的失落沙漠、以及国王与女王共治的被遗忘城堡；期间还需迎战火、水、土、风、雷五大元素议会领主的直接考核。每当挑战者在试炼中倒下，浮空岛营地中的纳兹拉丁、阿莱西亚与众奇人商客都会结合战局给予指点与强化。跨越三大群落后，挑战者终于叩开混沌试炼之门，迎战传说中的现任传说法师——哲罗姆。这位看似狂傲、实则年迈疲惫并深陷混沌束缚的老宗师动用五元素与混沌之力倾囊试探；当挑战者历经双阶段苦战击败他后，哲罗姆欣慰交出混沌奥术并逐步摆脱试炼诅咒，而挑战者则在反复通关与更高难度符文的洗礼中，正式继承「传说法师」与「混沌大师」的双重传奇。"
        },
        "story_phases": [
            {
                "id": "p1_onboarding",
                "label": "第一阶段 · 浮空岛初试与宅邸启蒙",
                "summary": "选定初始元素、完成首次试炼并正式入驻浮空岛试炼宅邸，结识导师团与契约文员，门后只闻哲罗姆的神秘嘀咕。"
            },
            {
                "id": "p2_trials",
                "label": "第二阶段 · 三大群落征途与元素议会",
                "summary": "攻克丛林巴哈杜尔、沙漠贾巴拉与城堡国王王后，迎战五大元素议会考官，结识地牢奇人商团并开启正负符文升阶。"
            },
            {
                "id": "p3_chaos",
                "label": "第三阶段 · 混沌试炼与哲罗姆真身",
                "summary": "突破被遗忘城堡抵达混沌终殿，昔日藏身门后的试炼大师哲罗姆亲自披挂上阵，以五元素与混沌双形态检验接班人。"
            },
            {
                "id": "p4_legend",
                "label": "第四阶段 · 传说法师加冕与多周目解咒",
                "summary": "反复击败哲罗姆集齐混沌奥术、彻底解除他的试炼诅咒；解锁死亡法师等高阶难度与多周目彩蛋，浮空岛全员欢庆。"
            }
        ],
        "factions": [
            {
                "id": "trial_manor",
                "name": "浮空岛试炼宅邸（导师与监管团）",
                "color": "#58a6ff",
                "description": "负责筹办拉诺瓦传说试炼的核心团队，常驻浮空岛中心并随玩家胜败给出精准战术与情感反馈。"
            },
            {
                "id": "merchants_guild",
                "name": "浮空岛奇人商团与精灵伙伴",
                "color": "#3fb950",
                "description": "活跃于试炼迷宫与宅邸的各路工匠、画家、学者、青蛙商人、诅咒商人及拥有自我意识的魔法器物。"
            },
            {
                "id": "elemental_council",
                "name": "五大元素议会（元素领主）",
                "color": "#f0883e",
                "description": "象征火、水、土、风、雷五系魔法巅峰的古老元素首领，承袭前作议会血脉，在专属祭坛考验挑战者。"
            },
            {
                "id": "biome_sovereigns",
                "name": "三大群落霸主与混沌主宰",
                "color": "#bc8cff",
                "description": "坐镇丛林、沙漠、城堡三大试炼生态与混沌终殿的顶级首领，也是试炼叙事张力的核心锚点。"
            }
        ],
        "characters": [
            {
                "id": "player_wizard",
                "name": "试炼法师（主角）",
                "aliases": ["挑战者", "未来传说法师"],
                "faction_id": "trial_manor",
                "role_tier": "protagonist",
                "archetype": "成长型全元素法师",
                "avatar_url": "media/portraits/FemaleWizard1.png",
                "portrait_urls": [
                    "media/portraits/FemaleWizard1.png",
                    "media/portraits/MaleWizardRed.png",
                    "media/portraits/Anchor_Wizard_F_Red.png",
                    "media/portraits/Anchor_Wizard_M_Red.png"
                ],
                "personality_tags": ["百折不挠", "全元素天赋", "行动派", "四人共战核心"],
                "personality_summary": "初入拉诺瓦浮空岛的年轻法师，话不多却以极高的学习速度吸收五元素与混沌奥术，支持男女双外观与多色法袍自定义，并可携最多三位好友并肩闯关。",
                "motivation": "通过严酷的传说试炼，夺得「传说法师」称号并揭开混沌魔法的终极奥秘。",
                "character_arc": "从连基础奥术都需要赛吉克手把手示范的新人，蜕变为精通跨元素反应与传说遗物套装、最终让哲罗姆心服口服的混沌大师。",
                "signature_quotes": ["（以奥术连段与绝技回应所有质疑，在一次次倒下与重生中走向混沌终殿。）"],
                "dialogue_count": 36,
                "graph_hint": {"x": 500, "y": 290}
            },
            {
                "id": "hieronymus",
                "name": "哲罗姆（传说法师）",
                "aliases": ["试炼大师", "混沌大师", "门后的老头"],
                "faction_id": "biome_sovereigns",
                "role_tier": "antagonist",
                "archetype": "亦师亦敌的迟暮宗师 / 最终首领",
                "avatar_url": "media/portraits/Hieronymus_The_Master.png",
                "portrait_urls": [
                    "media/portraits/Hieronymus_The_Master.png",
                    "media/portraits/Ingame_Hiero.png",
                    "media/portraits/Anchor_hiero.png"
                ],
                "personality_tags": ["嘴硬心软", "渴望退休", "混沌宗师", "乌鸦铲屎官"],
                "personality_summary": "拉诺瓦现任传说法师与混沌大师。嘴上把挑战者贬成“迷路的小猫”，私下却躲在房间里和乌鸦拌嘴、自学尤克里里，满脑子盼着能找到合格接班人让自己去度假。",
                "motivation": "筛选出真正能驾驭而非被混沌吞噬的继承者，从而摆脱长年累月的试炼诅咒与重担。",
                "character_arc": "从拒人门外的高傲宗师，到终战亲自下场倾囊试探，再到屡次落败后坦然交付全部混沌奥术并获得解脱。",
                "signature_quotes": [
                    "飞行是年轻人的专利……我太老了，受不了这种折腾。好好学着点，小家伙！",
                    "如果我有一个继任者，我就可以去度假了。",
                    "集齐我所有混沌奥术的法师，将取代我成为混沌大师。"
                ],
                "dialogue_count": 305,
                "graph_hint": {"x": 500, "y": 80}
            },
            {
                "id": "serjik",
                "name": "赛吉克（奥术导师）",
                "aliases": ["街头魔术师出身的教官", "锦标赛主办人"],
                "faction_id": "trial_manor",
                "role_tier": "major_ally",
                "archetype": "热血实干派武艺导师",
                "avatar_url": "media/portraits/Serjik_The_Trainer.png",
                "portrait_urls": [
                    "media/portraits/Serjik_The_Trainer.png",
                    "media/portraits/Ingame_Serj.png",
                    "media/portraits/Anchor_Serjik.png"
                ],
                "personality_tags": ["全游话最多", "实战派", "爱讲街头往事", "护徒心切"],
                "personality_summary": "拥有全作最高的 502 句专属台词！出身街头卖艺与竞技场，把魔法视为兼具观赏性与杀伤力的表演艺术，负责教授奥术铸造、连招实战并主持地下锦标赛。",
                "motivation": "发掘并亲手锻造出能把奥术化为史诗演出的下一代传奇法师。",
                "character_arc": "从严厉考核基础功的教练，成长为被主角惊艳操作唤醒青春热血的挚友与头号喝彩者。",
                "signature_quotes": [
                    "你所施放的每个奥术都会讲述一个故事，而我的角色就是帮助你将一路的经历……写成史诗！",
                    "瞧瞧你，孩子！你将魔法变为了艺术，很荣幸我能目睹这一切。",
                    "如果你喜欢把对手推来推去，那就试试风拳奥术吧，绝对适合你。"
                ],
                "dialogue_count": 502,
                "graph_hint": {"x": 280, "y": 210}
            },
            {
                "id": "moulin",
                "name": "穆林夫人（遗物历史学家）",
                "aliases": ["遗物学者", "老练管家"],
                "faction_id": "trial_manor",
                "role_tier": "major_ally",
                "archetype": "毒舌严厉的博学长辈",
                "avatar_url": "media/portraits/Mulan.png",
                "portrait_urls": [
                    "media/portraits/Mulan.png",
                    "media/portraits/Ingame_Mulin.png",
                    "media/portraits/Anchor_mulen.png"
                ],
                "personality_tags": ["博学严谨", "直言不讳", "管得住哲罗姆", "遗物权威"],
                "personality_summary": "全作第二高台词量（392 句）的试炼宅邸支柱。精通拉诺瓦上古遗物谱系与套装典故，连哲罗姆睡梦中都怕她唠叨；点评玩家失败一针见血却始终心怀期许。",
                "motivation": "保护古代大法师留下的遗物智慧不被庸人亵渎，见证真正配得上神器的接班人诞生。",
                "character_arc": "从以审视眼光冷峻评估新人，到被主角对遗物协同的精妙驾驭所折服。",
                "signature_quotes": [
                    "你带着强大的遗物，却还是倒下了。这进一步证明，再厉害的神器也需要精湛的技巧来驾驭。",
                    "不要忘了你参加试炼的最终目的。证明自己是最有能力的接班人。",
                    "打碎这些石头会释放出混沌宝石——拉诺瓦所有魔法的精髓就蕴含其中。"
                ],
                "dialogue_count": 392,
                "graph_hint": {"x": 720, "y": 210}
            },
            {
                "id": "nazradin",
                "name": "纳兹拉丁（试炼监管者）",
                "aliases": ["试炼建筑师", "符文大师"],
                "faction_id": "trial_manor",
                "role_tier": "major_ally",
                "archetype": "痴迷关卡陷阱的疯狂建筑师",
                "avatar_url": "media/portraits/Nazradin_The_Architect.png",
                "portrait_urls": [
                    "media/portraits/Nazradin_The_Architect.png",
                    "media/portraits/Ingame_Naz.png",
                    "media/portraits/Anchor_Nazradin.png"
                ],
                "personality_tags": ["关卡狂魔", "符文操控", "毒舌但专业", "偏爱深坑陷阱"],
                "personality_summary": "浮空岛试炼房块与正负符文系统的总设计师。对自己在迷宫里布置的每一个深坑、尖刺和地狱难度都引以为傲，同时掌管试炼枢纽的难度升级。",
                "motivation": "建造出能筛选出极限强者、充满精妙环境杀机的终极魔法迷宫。",
                "character_arc": "随着玩家攻克城堡与更高难度，不断为枢纽升级正面与负面符文，将试炼推向“死亡传说法师”的巅峰。",
                "signature_quotes": [
                    "啊，危险地带，真正的乐趣来了！每个角落、每个边缘，都是精心校准的死亡陷阱。",
                    "如果再多用点正面符文，就能躲过一劫了！",
                    "试炼将在此把意志坚定者与敢于冒险之人进行区分。"
                ],
                "dialogue_count": 193,
                "graph_hint": {"x": 220, "y": 380}
            },
            {
                "id": "aletheia",
                "name": "阿莱西亚（契约板文员）",
                "aliases": ["任务板管理员"],
                "faction_id": "trial_manor",
                "role_tier": "major_ally",
                "archetype": "阳光暖心的成长陪伴者",
                "avatar_url": "media/portraits/Aletheia_The_Sorcerer.png",
                "portrait_urls": [
                    "media/portraits/Aletheia_The_Sorcerer.png",
                    "media/portraits/Ingame_Al.png",
                    "media/portraits/Anchor_al.png"
                ],
                "personality_tags": ["乐观温暖", "孤儿院出身", "任务管家", "情绪缓冲垫"],
                "personality_summary": "负责管理浮空岛 62 项试炼契约的年轻文员。性格开朗体贴，是玩家连续翻车回城时最温柔的安慰来源，用日常化的鼓励消解高难动作游戏的挫败感。",
                "motivation": "帮每位怀揣梦想的新人法师理清成长目标，把庞大的试炼拆解成可达成的小胜利。",
                "character_arc": "从默默记录成绩的文员，成长为替主角奔走发奖、分享每一个里程碑喜悦的挚友。",
                "signature_quotes": [
                    "我在孤儿院上课时学到了一件事：考试不及格并不意味着天塌了。你正在磨练新的技艺，这需要时间。",
                    "嘿，即使是最厉害的法师也有状态不佳的时候。",
                    "赛吉克、穆林和哲罗姆喜欢向你抛出挑战。每完成一个，你便会获得奖励。"
                ],
                "dialogue_count": 177,
                "graph_hint": {"x": 780, "y": 380}
            },
            {
                "id": "nox",
                "name": "不幸者诺克斯（诅咒商人）",
                "aliases": ["诅咒遗物持有者"],
                "faction_id": "merchants_guild",
                "role_tier": "key_npc",
                "archetype": "背负实验反噬的禁忌交易者",
                "avatar_url": "media/portraits/Ingame_Nox.png",
                "portrait_urls": ["media/portraits/Ingame_Nox.png"],
                "personality_tags": ["神秘阴郁", "高风险交易", "前车之鉴", "自嘲幽默"],
                "personality_summary": "前作经典角色回归！因早年进行未经许可的禁忌实验而被诅咒侵蚀，全身隐没于兜帽阴影中只剩发光双眸；在试炼中专门提供收益惊人但附带代价的 32 件诅咒/古代遗物。",
                "motivation": "只将危险的诅咒遗物托付给有足够实力承担反噬的潜力法师。",
                "character_arc": "用自身惨痛经历警示玩家敬畏代价，却又在极限构筑流派中成为最强助力。",
                "signature_quotes": [
                    "小心点。别进行无许可的实验。我们可不希望你最后变成我这样，不是吗？",
                    "我只允许最有潜力的法师使用我的诅咒遗物。"
                ],
                "dialogue_count": 139,
                "graph_hint": {"x": 150, "y": 540}
            },
            {
                "id": "crow",
                "name": "渡鸦（哲罗姆的信使）",
                "aliases": ["门后的吐槽役"],
                "faction_id": "trial_manor",
                "role_tier": "key_npc",
                "archetype": "冷眼旁观的魔法宠禽",
                "avatar_url": "media/portraits/Ingame_Crow.png",
                "portrait_urls": ["media/portraits/Ingame_Crow.png", "media/portraits/Anchor_Crow.png"],
                "personality_tags": ["高冷", "懂哲罗姆心思", "喜剧搭档"],
                "personality_summary": "寸步不离陪伴在哲罗姆身边的蓝纹乌鸦，能与老法师用“嘎嘎”声进行长达数分钟的日常辩论，是揭露哲罗姆孤单与可爱一面的重要叙事窗口。",
                "motivation": "替嘴硬的老主人把关访客，顺便讨点奶油点心。",
                "character_arc": "从在门后替哲罗姆挡驾，到见证新传说法师解放主人。",
                "signature_quotes": ["嘎嘎嘎！（哲罗姆：是的，我同意，但我们上哪儿找那么多奶油？）"],
                "dialogue_count": 37,
                "graph_hint": {"x": 380, "y": 95}
            },
            {
                "id": "taffy",
                "name": "塔菲皮纳塔（庆典木偶）",
                "aliases": ["试炼传统沙包"],
                "faction_id": "merchants_guild",
                "role_tier": "key_npc",
                "archetype": "荒诞热血的庆典主持人",
                "avatar_url": "media/portraits/Taffy.png",
                "portrait_urls": ["media/portraits/Taffy.png"],
                "personality_tags": ["欢脱魔性", "挨打传统", "多周目计数官"],
                "personality_summary": "身披彩纸的皮纳塔木偶，信奉“塔菲存在的意义就在于被一击打爆”的试炼传统，并在玩家 1–7 周目通关时献上越来越夸张的播报式贺词。",
                "motivation": "用最荒诞的仪式感测试玩家构筑的瞬时爆发，并为每一次传奇通关大声喝彩。",
                "character_arc": "从第一周目“允许你庆祝一番”，演变为七周目“一直认定你是最棒的法师”的忠实铁粉。",
                "signature_quotes": [
                    "塔菲存在的意义是什么？在于被打破！这是传统。",
                    "欢欣鼓舞：你现在已经是双料传奇。塔菲皮纳塔允许你欢呼并挥舞拳头。"
                ],
                "dialogue_count": 28,
                "graph_hint": {"x": 620, "y": 95}
            },
            {
                "id": "broomio_dustopious",
                "name": "布鲁姆奥与达斯托皮乌斯",
                "aliases": ["魔法扫帚与簸箕"],
                "faction_id": "merchants_guild",
                "role_tier": "townsperson",
                "archetype": "活体魔法家居活宝",
                "avatar_url": "media/portraits/Broomio.png",
                "portrait_urls": ["media/portraits/Broomio.png", "media/portraits/Dastopious.png"],
                "personality_tags": ["勤劳可爱", "营地烟火气", "奇幻日常"],
                "personality_summary": "在浮空岛试炼宅邸里忙前忙后的魔法扫帚与簸箕搭档，与活体魔法书托米、衣柜威尔伯、魔镜阿塔吉共同构成极具童话感的宅邸生态。",
                "motivation": "把被暴躁法师们轰得满地狼藉的试炼宅邸打扫干净。",
                "character_arc": "作为营地鲜活的环境叙事符号，让高压动作 Roguelite 的大厅始终充满松弛趣味。",
                "signature_quotes": ["（在法术余烬与彩纸屑之间穿梭清扫，维持浮空岛试炼大厅的体面。）"],
                "dialogue_count": 12,
                "graph_hint": {"x": 850, "y": 540}
            },
            {
                "id": "koutool_acolytes",
                "name": "库图尔学徒团（见习法师们）",
                "aliases": ["紫袍/蓝袍/绿袍/棕袍学徒"],
                "faction_id": "merchants_guild",
                "role_tier": "townsperson",
                "archetype": "试炼场后勤与旁观群像",
                "avatar_url": "media/portraits/Koutool_Violet.png",
                "portrait_urls": [
                    "media/portraits/Koutool_Violet.png",
                    "media/portraits/Anchor_Kutul_Violet.png",
                    "media/portraits/Koutool_Blue.png",
                    "media/portraits/Koutool_Green.png"
                ],
                "personality_tags": ["呆萌鸟嘴罩", "热情助威", "后勤杂役"],
                "personality_summary": "活跃在浮空岛与地牢事件房中的戴兜帽见习生们，举着加油横幅为挑战者呐喊，也是联系地牢赌注房、遗物祭坛与宅邸氛围的群像纽带。",
                "motivation": "近距离观摩强者的试炼战斗，梦想有朝一日也能亲自登场。",
                "character_arc": "随玩家声望提升从好奇观望变为热烈崇拜。",
                "signature_quotes": ["这就是注定要夺得那个称号的人吗？"],
                "dialogue_count": 45,
                "graph_hint": {"x": 700, "y": 570}
            },
            {
                "id": "fire_elemental",
                "name": "烈焰女皇皮拉（火元素首领）",
                "aliases": ["Zeal / 火焰兽主宰"],
                "faction_id": "elemental_council",
                "role_tier": "antagonist",
                "archetype": "狂烈炽热的火系考官",
                "avatar_url": "media/portraits/FireElemental.png",
                "portrait_urls": ["media/portraits/FireElemental.png"],
                "personality_tags": ["好战狂放", "弱肉强食", "涅槃信念"],
                "personality_summary": "火元素议会首领，崇尚纯粹的炽热进攻与浴火重生，在 164 BPM 6/8 拍的烈焰乐章中以狂风暴雨般的火龙与陨石雨压制对手。",
                "motivation": "用最不留情面的烈火淬炼挑战者，淘汰所有软弱的半吊子。",
                "character_arc": "作为五大元素试炼中最具压迫感的进攻考官，逼迫玩家掌握高速冲刺与控场节奏。",
                "signature_quotes": [
                    "要从灰烬中重生，首先得拥抱火焰。你准备好了吗？",
                    "火焰兽绝不手下留情，你也不应该！"
                ],
                "dialogue_count": 61,
                "graph_hint": {"x": 160, "y": 140}
            },
            {
                "id": "water_elemental",
                "name": "冰霜女王安娜希塔（水元素首领）",
                "aliases": ["Freiya / 寒冰女王"],
                "faction_id": "elemental_council",
                "role_tier": "antagonist",
                "archetype": "冷傲优雅的控场考官",
                "avatar_url": "media/portraits/WaterElemental.png",
                "portrait_urls": ["media/portraits/WaterElemental.png", "media/portraits/Ingame_Water.png"],
                "personality_tags": ["冷艳毒舌", "古老秩序", "冰霜掌控"],
                "personality_summary": "水元素议会首领，语气冰冷尖锐却直击要害，极善用寒冰滑行、暴风雪与水柱分割战场，连穆林夫人和哲罗姆的眼光都敢当面调侃。",
                "motivation": "维护古老试炼的尊严，绝不放过任何技艺粗糙的侥幸之徒。",
                "character_arc": "通过高密度冰冻控场惩罚贪刀，教会玩家预判走位与解控时机。",
                "signature_quotes": [
                    "哲罗姆多年来一直在寻找继任者。如果你就这点本事，他还得再等不少时间。",
                    "问穆林夫人要一件更好的遗物吧。能遮掩你技艺不足的那种。"
                ],
                "dialogue_count": 69,
                "graph_hint": {"x": 100, "y": 270}
            },
            {
                "id": "earth_elemental",
                "name": "大地领主特鲁斯（土元素首领）",
                "aliases": ["Atlas / 磐石巨匠"],
                "faction_id": "elemental_council",
                "role_tier": "antagonist",
                "archetype": "厚重如山的刚猛宗师",
                "avatar_url": "media/portraits/EarthElemental.png",
                "portrait_urls": ["media/portraits/EarthElemental.png", "media/portraits/Ingame_Earth.png"],
                "personality_tags": ["稳重威严", "痛恨犹豫", "巨钻碎地"],
                "personality_summary": "土元素议会首领，如磐石般不可动摇，以地裂横扫、落石暴雨与巨型钻地突击考验玩家的破韧决心与正面博弈勇气。",
                "motivation": "检验挑战者是否拥有直面山崩地裂而不退缩的钢铁意志。",
                "character_arc": "用高霸体与大范围震荡波教会玩家读懂破韧窗口与精准闪避。",
                "signature_quotes": [
                    "犹豫会将勇者埋葬。你准备好面对大地的力量了吗？",
                    "大地与石块能抵御最猛烈的风暴，但你呢？"
                ],
                "dialogue_count": 69,
                "graph_hint": {"x": 120, "y": 410}
            },
            {
                "id": "wind_elemental",
                "name": "风之主宰弗洛（风元素首领）",
                "aliases": ["Shuu / 疾风隐士"],
                "faction_id": "elemental_council",
                "role_tier": "antagonist",
                "archetype": "超脱迅捷的哲人剑豪",
                "avatar_url": "media/portraits/WindElemental.png",
                "portrait_urls": ["media/portraits/WindElemental.png"],
                "personality_tags": ["淡泊超然", "极致机动", "借势破局"],
                "personality_summary": "风元素议会首领，言辞如哲人般从容，身法却快若惊鸿，以旋风、猎隼突袭与漫天风矢逼迫玩家适应全屏拉扯战。",
                "motivation": "以无拘无束的疾风为镜，照见挑战者在危机中捕捉战机的直觉。",
                "character_arc": "打破玩家原地站桩输出习惯，逼出高频冲刺与预判拦截意识。",
                "signature_quotes": [
                    "危机之中往往孕育着机遇。来吧，我的呼啸之风会为你带来机遇。",
                    "人类的生命不过是自然中的一小环。"
                ],
                "dialogue_count": 53,
                "graph_hint": {"x": 860, "y": 150}
            },
            {
                "id": "lightning_elemental",
                "name": "雷霆王者沃尔特兰（雷元素首领）",
                "aliases": ["Suman / 摇滚雷王"],
                "faction_id": "elemental_council",
                "role_tier": "antagonist",
                "archetype": "张扬狂放的摇滚舞台明星",
                "avatar_url": "media/portraits/LightningElemental.png",
                "portrait_urls": ["media/portraits/LightningElemental.png", "media/portraits/Ingame_Lightning.png"],
                "personality_tags": ["摇滚巨星范", "169BPM 3/4拍", "极速电闪", "爱秀舞台"],
                "personality_summary": "雷元素议会首领，把每一场试炼都当成电音摇滚演唱会！台词充满舞台梗，攻势则以多段瞬闪雷冲与电弧矩阵制造窒息节奏。",
                "motivation": "寻找能跟上他 169 BPM 狂暴电音节拍、共同燃爆舞台的劲敌。",
                "character_arc": "连哲罗姆当年都曾在他舞台上吃过瘪；击败他象征玩家真正跟上了高速动作节奏。",
                "signature_quotes": [
                    "你这也叫战斗？下次再大声点，否则别想主宰我的舞台。",
                    "听见了吗？那是你失败的声音……就连哲罗姆以前也在我的舞台上听过这段乐曲。"
                ],
                "dialogue_count": 71,
                "graph_hint": {"x": 900, "y": 290}
            },
            {
                "id": "bahador",
                "name": "巴哈杜尔与阿克兰（丛林首领）",
                "aliases": ["森林巨人与搭档"],
                "faction_id": "biome_sovereigns",
                "role_tier": "antagonist",
                "archetype": "力大无穷的丛林巨兽搭档",
                "avatar_url": "media/portraits/Bahadur.png",
                "portrait_urls": ["media/portraits/Bahadur.png", "media/portraits/Akram.png"],
                "personality_tags": ["三阶段提速", "力量与防御平衡", "毒雾投种", "主从搭档"],
                "personality_summary": "坐镇第一生态群落（丛林）的巨型试炼首领，由挥舞巨木与巨石的巨人巴哈杜尔和灵巧撒播毒种的小搭档阿克兰组成，三大阶段随血量不断加速。",
                "motivation": "守卫丛林试炼关口，筛选缺乏走位与破韧意识的新手挑战者。",
                "character_arc": "作为玩家遭遇的首个完整三阶段生态霸主，树立全作「破韧惩罚窗 + 阶段提速」的战斗标杆。",
                "signature_quotes": ["（赛吉克评：巴哈杜尔看起来就是纯粹的蛮力，但正是力量与防御的平衡让他变得危险。）"],
                "dialogue_count": 0,
                "graph_hint": {"x": 320, "y": 540}
            },
            {
                "id": "jabaara",
                "name": "贾巴拉（沙漠首领）",
                "aliases": ["沙漠女巫 / 地形主宰"],
                "faction_id": "biome_sovereigns",
                "role_tier": "antagonist",
                "archetype": "改写战场的沙漠秘术女巫",
                "avatar_url": "media/portraits/Jabara.png",
                "portrait_urls": ["media/portraits/Jabara.png"],
                "personality_tags": ["战场重构", "深坑沙墙", "双段射线", "高阶压迫"],
                "personality_summary": "坐镇第二生态群落（沙漠）的强悍秘术霸主。最骇人之处在于直接操控战场几何——凭空造出深坑、沙墙与塌陷地形，再配合双轨沙暴光束封死走位。",
                "motivation": "以变幻莫测的沙漠秘法检验挑战者的空间适应力与抗压能力。",
                "character_arc": "在中盘大幅抬升空间复杂度，令大法师难度下的她成为穆林夫人盛赞的“沙漠奇景”。",
                "signature_quotes": ["（穆林夫人评：在大法师级别，贾巴拉已经超越了普通的伎俩，见证她的力量令人兴奋。）"],
                "dialogue_count": 0,
                "graph_hint": {"x": 470, "y": 600}
            },
            {
                "id": "king_boss",
                "name": "国王（被遗忘城堡首领 · 矛）",
                "aliases": ["重甲君王"],
                "faction_id": "biome_sovereigns",
                "role_tier": "antagonist",
                "archetype": "近战狂暴重装君主",
                "avatar_url": "media/portraits/King.png",
                "portrait_urls": ["media/portraits/King.png"],
                "personality_tags": ["重甲冲锋", "震地狂暴", "双人联动", "182BPM"],
                "personality_summary": "被遗忘城堡双子首领中的近战锋矛，手持巨刃发起凶猛冲刺斩、地面重砸与石柱召唤，与女王形成近远互补的致命双打组合。",
                "motivation": "与女王共同捍卫被遗忘城堡的巅峰王座，测试玩家的多目标拉扯上限。",
                "character_arc": "在双人混战中逼迫玩家学会分配火力与应对狂暴变奏。",
                "signature_quotes": ["（试炼通告：与国王和王后对战，就像在与脚下的整片大地抗衡。）"],
                "dialogue_count": 0,
                "graph_hint": {"x": 580, "y": 490}
            },
            {
                "id": "queen_boss",
                "name": "女王（被遗忘城堡首领 · 盾与器灵）",
                "aliases": ["驭器王后"],
                "faction_id": "biome_sovereigns",
                "role_tier": "antagonist",
                "archetype": "远程傀儡与换位操控者",
                "avatar_url": "media/portraits/Queen.png",
                "portrait_urls": ["media/portraits/Queen.png"],
                "personality_tags": ["魔典浮游炮", "御剑穿刺", "战场换位", "合体终极技"],
                "personality_summary": "被遗忘城堡双子首领中的法术中枢，召唤独立行动的「女王魔典」发射弹幕、「女王飞剑」穿刺横扫，并操控石柱位移与国王发动合体终极技。",
                "motivation": "用精密的远程火力网与换位战术封锁一切单兵冒进。",
                "character_arc": "与国王共同构成踏入混沌终殿前的最后一道高能双目标大考。",
                "signature_quotes": ["（通关碑文：征服守护被遗忘城堡的巍峨山峰，方有资格直面哲罗姆的终极审判。）"],
                "dialogue_count": 0,
                "graph_hint": {"x": 680, "y": 470}
            }
        ],
        "relationships": [
            {
                "id": "rel_player_hiero",
                "from_id": "player_wizard",
                "to_id": "hieronymus",
                "relation_type": "rivalry",
                "label": "挑战者与传说法师",
                "bidirectional": True,
                "note": "整部作品最核心的宿命主轴：从单向仰望到正面交锋，再到继承混沌与解除诅咒。",
                "phases": [
                    {"phase_id": "p1_onboarding", "label": "素未谋面的门后宗师", "relation_type": "mentor", "note": "哲罗姆躲在紧闭大门后嘀咕，只留纸条邀约终点相见。"},
                    {"phase_id": "p2_trials", "label": "高傲考官与新晋黑马", "relation_type": "rivalry", "note": "哲罗姆透过试炼契约与传话观察主角的飞速成长。"},
                    {"phase_id": "p3_chaos", "label": "混沌终殿死斗对手", "relation_type": "hostile", "note": "哲罗姆亲自披挂上阵，以五元素+混沌双阶段全力考验。"},
                    {"phase_id": "p4_legend", "label": "薪火相传·解放诅咒", "relation_type": "bond", "note": "主角屡胜集齐混沌奥术，终于让疲惫的老宗师摆脱诅咒获得自由。"}
                ]
            },
            {
                "id": "rel_player_serjik",
                "from_id": "serjik",
                "to_id": "player_wizard",
                "relation_type": "mentor",
                "label": "奥术授业恩师",
                "bidirectional": False,
                "note": "从初始元素挑选、假人连招到 95 张奥术点评全程陪伴的灵魂导师。"
            },
            {
                "id": "rel_player_moulin",
                "from_id": "moulin",
                "to_id": "player_wizard",
                "relation_type": "mentor",
                "label": "遗物考评与鞭策",
                "bidirectional": False,
                "note": "嘴上严厉吐槽翻车，实则把上古遗物谱系倾囊相授。"
            },
            {
                "id": "rel_player_aletheia",
                "from_id": "aletheia",
                "to_id": "player_wizard",
                "relation_type": "ally",
                "label": "契约引路与暖心慰藉",
                "bidirectional": True,
                "note": "用 62 项阶梯任务和温柔安慰帮主角度过每一次败北低谷。"
            },
            {
                "id": "rel_player_nazradin",
                "from_id": "nazradin",
                "to_id": "player_wizard",
                "relation_type": "rivalry",
                "label": "迷宫出题人与破局者",
                "bidirectional": True,
                "note": "纳兹拉丁以不断升级的陷阱、深坑与负符文考验主角极限。"
            },
            {
                "id": "rel_hiero_crow",
                "from_id": "hieronymus",
                "to_id": "crow",
                "relation_type": "bond",
                "label": "门后拌嘴挚友",
                "bidirectional": True,
                "note": "老法师唯一倾诉退休心事和分享奶油话题的贴身伙伴。"
            },
            {
                "id": "rel_hiero_moulin",
                "from_id": "moulin",
                "to_id": "hieronymus",
                "relation_type": "bond",
                "label": "多年同袍·唯一敢管他的人",
                "bidirectional": True,
                "note": "连哲罗姆说梦话都在嘀咕“穆林，我已经是个大人了”。"
            },
            {
                "id": "rel_hiero_serjik",
                "from_id": "serjik",
                "to_id": "hieronymus",
                "relation_type": "rivalry",
                "label": "惜败旧敌与试炼搭档",
                "bidirectional": True,
                "note": "赛吉克曾亲自与哲罗姆决斗并折服于其超凡技艺，随后留任试炼教官。"
            },
            {
                "id": "rel_hiero_nazradin",
                "from_id": "hieronymus",
                "to_id": "nazradin",
                "relation_type": "command",
                "label": "委托建造混沌试炼场",
                "bidirectional": False,
                "note": "由纳兹拉丁操刀试炼房块与符文难度的架构运转。"
            },
            {
                "id": "rel_serjik_moulin",
                "from_id": "serjik",
                "to_id": "moulin",
                "relation_type": "ally",
                "label": "试炼宅邸黄金双导师",
                "bidirectional": True,
                "note": "一文一武分别掌管奥术实战与遗物历史，从序章起联手引导新人。"
            },
            {
                "id": "rel_player_nox",
                "from_id": "nox",
                "to_id": "player_wizard",
                "relation_type": "secret",
                "label": "禁忌诅咒遗物交易",
                "bidirectional": False,
                "note": "以血量、易伤或槽位代价换取毁天灭地的诅咒增幅。"
            },
            {
                "id": "rel_player_taffy",
                "from_id": "taffy",
                "to_id": "player_wizard",
                "relation_type": "bond",
                "label": "一击必杀传统与铁杆啦啦队",
                "bidirectional": True,
                "note": "见证主角 1 到 7 周目连冠的魔性播报员。"
            },
            {
                "id": "rel_king_queen",
                "from_id": "king_boss",
                "to_id": "queen_boss",
                "relation_type": "romance",
                "label": "并肩死守王座的君后拍档",
                "bidirectional": True,
                "note": "近战狂暴与远程傀儡天衣无缝配合，共享破韧机制与合体终极技。"
            },
            {
                "id": "rel_hiero_lightning",
                "from_id": "lightning_elemental",
                "to_id": "hieronymus",
                "relation_type": "rivalry",
                "label": "昔日舞台劲敌",
                "bidirectional": True,
                "note": "沃尔特兰炫耀哲罗姆年轻时也曾在他的雷霆舞台上领教过失败的乐章。"
            },
            {
                "id": "rel_hiero_water",
                "from_id": "water_elemental",
                "to_id": "hieronymus",
                "relation_type": "ally",
                "label": "元素议会资深考核官",
                "bidirectional": False,
                "note": "安娜希塔替哲罗姆把关多年，对每一位不合格候选人毫不留情。"
            },
            {
                "id": "rel_player_bahador",
                "from_id": "player_wizard",
                "to_id": "bahador",
                "relation_type": "hostile",
                "label": "第一大关丛林决战",
                "bidirectional": True,
                "note": "攻克三阶段巨兽组合，打通通往沙漠的传送门。"
            },
            {
                "id": "rel_player_jabaara",
                "from_id": "player_wizard",
                "to_id": "jabaara",
                "relation_type": "hostile",
                "label": "第二大关沙漠地形战",
                "bidirectional": True,
                "note": "破解深坑沙墙与双轨光束，赢得通往被遗忘城堡的资格。"
            },
            {
                "id": "rel_player_king",
                "from_id": "player_wizard",
                "to_id": "king_boss",
                "relation_type": "hostile",
                "label": "第三大关城堡双子决战",
                "bidirectional": True,
                "note": "突破君后双人联手防线，解锁老手难度与混沌终殿之门。"
            },
            {
                "id": "rel_council_fire_water",
                "from_id": "fire_elemental",
                "to_id": "water_elemental",
                "relation_type": "rivalry",
                "label": "冰火相克议会席位",
                "bidirectional": True,
                "note": "水火元素天然对立，在试炼元素祭坛中分别代表狂攻与严控两极。"
            },
            {
                "id": "rel_council_earth_wind",
                "from_id": "earth_elemental",
                "to_id": "wind_elemental",
                "relation_type": "rivalry",
                "label": "磐石与疾风之辩",
                "bidirectional": True,
                "note": "厚重镇压与极速游走两大元素哲学的极致对照。"
            },
            {
                "id": "rel_manor_koutool",
                "from_id": "aletheia",
                "to_id": "koutool_acolytes",
                "relation_type": "ally",
                "label": "浮空岛营地日常协作",
                "bidirectional": True,
                "note": "与布鲁姆奥、学徒团共同维系试炼宅邸的欢快烟火气。"
            },
            {
                "id": "rel_manor_broomio",
                "from_id": "moulin",
                "to_id": "broomio_dustopious",
                "relation_type": "command",
                "label": "宅邸整洁维护",
                "bidirectional": False,
                "note": "确保法术练习后的试炼宅邸时刻焕然一新。"
            }
        ],
        "story_beats": [
            {
                "id": "b01_arrival",
                "order": 1,
                "chapter": "序幕 · 浮空岛启程",
                "phase_id": "p1_onboarding",
                "title": "抵达拉诺瓦浮空试炼场与初始元素觉醒",
                "beat_tag": "冒险召唤",
                "is_main": True,
                "location": "浮空岛入口回廊",
                "summary": "赛吉克与穆林夫人迎接无名挑战者，从火、水、风、土、雷五系中择定初始奥术并实操演练连段，收到哲罗姆写下的挑衅欢迎信。",
                "emotional_intent": "以极简零负担的选系仪式配合实机演示视频，5 分钟内确立角色身份与爽快动作第一印象。",
                "emotion_score": 55,
                "emotion_tone": "昂扬期待",
                "bgm_cue": "主菜单与初试序曲 (85 BPM)",
                "involved_character_ids": ["player_wizard", "serjik", "moulin"],
                "reward_or_shift": "获得第一套四槽起始奥术"
            },
            {
                "id": "b02_first_run",
                "order": 2,
                "chapter": "序幕 · 首轮实战",
                "phase_id": "p1_onboarding",
                "title": "首次踏入试炼迷宫与初尝败绩",
                "beat_tag": "初次试炼",
                "is_main": True,
                "location": "丛林试炼前哨",
                "summary": "在学徒们“这就是注定夺冠的人吗？”的窃窃私语中首次实战，体验遗物祭坛、宝箱与混沌宝石采集，大概率在高压群战中首次倒下。",
                "emotional_intent": "把“第一次死亡”包装成正式进入营地大循环的必经仪式，而非失败惩罚。",
                "emotion_score": 42,
                "emotion_tone": "紧张受挫",
                "bgm_cue": "原始丛林探索层 (99 BPM)",
                "involved_character_ids": ["player_wizard", "serjik", "moulin", "koutool_acolytes"],
                "reward_or_shift": "带回首批混沌宝石，触发首次回城苏醒演出"
            },
            {
                "id": "b03_hub_awakening",
                "order": 3,
                "chapter": "第一幕 · 试炼宅邸",
                "phase_id": "p1_onboarding",
                "title": "苏醒于试炼宅邸与偷听门后的哲罗姆",
                "beat_tag": "安全港建立",
                "is_main": True,
                "location": "浮空岛试炼宅邸（Hub）",
                "summary": "正式解锁试炼宅邸全貌：向赛吉克铸造新奥术、向活体魔法书托米配装、在穆林夫人处学习遗物学，并在紧闭的房门外听见哲罗姆抱着乌鸦说梦话。",
                "emotional_intent": "以轻松幽默的群像氛围迅速治愈死亡挫败，激发“再开一局试新奥术”的内驱力。",
                "emotion_score": 66,
                "emotion_tone": "温暖松弛",
                "bgm_cue": "浮空岛试炼宅邸主题",
                "involved_character_ids": ["player_wizard", "serjik", "moulin", "hieronymus", "crow"],
                "reward_or_shift": "解锁永久奥术库、魔法书托米与衣柜威尔伯"
            },
            {
                "id": "b04_contracts_board",
                "order": 4,
                "chapter": "第一幕 · 试炼宅邸",
                "phase_id": "p1_onboarding",
                "title": "结识阿莱西亚与 62 项试炼契约板",
                "beat_tag": "目标细化",
                "is_main": False,
                "location": "浮空岛契约大厅",
                "summary": "阿莱西亚正式开放试炼契约板，将元素反应、推坑击杀、强化探索和各 Boss 挑战转化为清晰的阶梯赏金目标。",
                "emotional_intent": "即便单局未能通关，每局顺手完成 1–2 个契约依然能稳定获得混沌宝石正反馈。",
                "emotion_score": 68,
                "emotion_tone": "干劲满满",
                "bgm_cue": "浮空岛广场变奏",
                "involved_character_ids": ["player_wizard", "aletheia"],
                "reward_or_shift": "开启 62 项长线契约追踪与宝石奖池"
            },
            {
                "id": "b05_forest_guardian",
                "order": 5,
                "chapter": "第二幕 · 原始丛林",
                "phase_id": "p2_trials",
                "title": "丛林小考：激战森林守护者",
                "beat_tag": "中盘试金石",
                "is_main": True,
                "location": "丛林深处祭坛",
                "summary": "突破冲刺、震地波与旋风连招兼备的森林守护者，首次完整演练「打破霸体护盾 -> 爆发收割」的精英战循环。",
                "emotional_intent": "用 150 BPM 的急促鼓点拉起第一波肾上腺素高峰。",
                "emotion_score": 74,
                "emotion_tone": "热血沸腾",
                "bgm_cue": "森林守护者激战 (150 BPM)",
                "involved_character_ids": ["player_wizard"],
                "reward_or_shift": "掉落高阶奥术强化与传送钥匙"
            },
            {
                "id": "b06_dungeon_merchants",
                "order": 6,
                "chapter": "第二幕 · 地牢奇遇",
                "phase_id": "p2_trials",
                "title": "偶遇奇人商团：诺克斯、艾丝梅与宋医生",
                "beat_tag": "构筑博弈",
                "is_main": False,
                "location": "试炼迷宫商店与事件房",
                "summary": "在迷宫中陆续结识诅咒遗物商诺克斯、奥术画家艾丝梅、用奥术换遗物的宋医生，以及两只青蛙商人阿祖尔和维里迪斯王子。",
                "emotional_intent": "通过鲜明怪咖人设把冰冷的数值商店转化为充满博弈乐趣的角色邂逅。",
                "emotion_score": 62,
                "emotion_tone": "新奇诙谐",
                "bgm_cue": "迷宫商店休憩曲",
                "involved_character_ids": ["player_wizard", "nox"],
                "reward_or_shift": "开启诅咒流、强化变体与医疗流核心构筑分支"
            },
            {
                "id": "b07_bahador_climax",
                "order": 7,
                "chapter": "第二幕 · 丛林决战",
                "phase_id": "p2_trials",
                "title": "丛林霸主：三阶段决战巴哈杜尔与阿克兰",
                "beat_tag": "第一大关高潮",
                "is_main": True,
                "location": "巴哈杜尔巨木竞技场",
                "summary": "直面力量与防御兼备的巨兽巴哈杜尔及撒播毒种的阿克兰，战局随血量历经 130 -> 138 -> 146 BPM 三次加速，暴雨雷鸣烘托史诗压迫。",
                "emotional_intent": "通过配乐 BPM 阶梯提速与破韧硬直的反差，送出第一个极具成就感的大首领斩杀瞬间。",
                "emotion_score": 84,
                "emotion_tone": "震撼狂喜",
                "bgm_cue": "巴哈杜尔三阶段提速组曲 (130→146 BPM)",
                "involved_character_ids": ["player_wizard", "bahador"],
                "reward_or_shift": "贯通前往失落沙漠的传送门"
            },
            {
                "id": "b08_elemental_council",
                "order": 8,
                "chapter": "第二幕 · 元素议会",
                "phase_id": "p2_trials",
                "title": "元素祭坛大考：直面五大元素领主",
                "beat_tag": "宿命试炼",
                "is_main": True,
                "location": "五大元素专属神殿",
                "summary": "在各章节关键节点迎战烈焰女皇皮拉、冰霜女王安娜希塔、大地领主特鲁斯、风之主宰弗洛或雷霆王者沃尔特兰，直面纯粹的极致元素压制。",
                "emotional_intent": "致敬初代老玩家情怀，同时用 6/8 拍烈焰与 3/4 拍摇滚雷电制造强烈听觉记忆点。",
                "emotion_score": 82,
                "emotion_tone": "宿命高燃",
                "bgm_cue": "五大元素议会专属主题 (162–169 BPM)",
                "involved_character_ids": ["player_wizard", "fire_elemental", "water_elemental", "earth_elemental", "wind_elemental", "lightning_elemental"],
                "reward_or_shift": "解锁元素领主认可与高阶奥术奖励"
            },
            {
                "id": "b09_desert_trials",
                "order": 9,
                "chapter": "第三幕 · 失落沙漠",
                "phase_id": "p2_trials",
                "title": "烈日沙海、沙之法师与赌注竞技",
                "beat_tag": "考验升级",
                "is_main": True,
                "location": "失落沙漠与地下遗迹",
                "summary": "踏入充满陷阱与高机动敌群的沙漠群落，迎战召唤幽魂蛇卵的沙之法师，并在无伤/限时赌注房与竞争法师对决中检验构筑成型度。",
                "emotional_intent": "以异域 95 BPM 节奏切换视觉与听觉新鲜感，检验玩家中盘构筑是否具备稳定清场能力。",
                "emotion_score": 71,
                "emotion_tone": "危机四伏",
                "bgm_cue": "失落沙漠探索层 (95 BPM)",
                "involved_character_ids": ["player_wizard", "nazradin"],
                "reward_or_shift": "构筑逐步凑齐核心传说遗物组件"
            },
            {
                "id": "b10_jabaara_climax",
                "order": 10,
                "chapter": "第三幕 · 沙漠决战",
                "phase_id": "p2_trials",
                "title": "空间重构：击败沙漠女巫贾巴拉",
                "beat_tag": "第二大关高潮",
                "is_main": True,
                "location": "贾巴拉流沙神殿",
                "summary": "贾巴拉在战斗中动态撕裂地面制造深坑与沙墙，迫使玩家在不断缩小的立足点上躲避双轨沙暴终极射线并抓紧其力竭窗口强攻。",
                "emotional_intent": "把“地形本身变成武器”的关卡理念推至顶峰，打破单纯靠数值硬莽的惯性。",
                "emotion_score": 86,
                "emotion_tone": "窒息反转",
                "bgm_cue": "贾巴拉主旋律与破盾变奏",
                "involved_character_ids": ["player_wizard", "jabaara"],
                "reward_or_shift": "通往被遗忘城堡群山的大门敞开"
            },
            {
                "id": "b11_serjik_tournament",
                "order": 11,
                "chapter": "第三幕 · 支线盛事",
                "phase_id": "p2_trials",
                "title": "赛吉克的地下锦标赛与塔菲传统",
                "beat_tag": "热血插曲",
                "is_main": False,
                "location": "锦标赛圆形斗技场",
                "summary": "在导师赛吉克秘密操办的地下竞技场中迎战连波强敌与其他试炼法师，并在特殊房中一击轰碎塔菲皮纳塔赢取满地宝藏。",
                "emotional_intent": "在沉重高压的推进节奏中穿插一段纯粹拼操作与爆发的嘉年华爽局。",
                "emotion_score": 77,
                "emotion_tone": "畅快淋漓",
                "bgm_cue": "赛吉克地下锦标赛主题",
                "involved_character_ids": ["player_wizard", "serjik", "taffy"],
                "reward_or_shift": "获得“地下冠军”头衔与稀有遗物补给"
            },
            {
                "id": "b12_castle_ascension",
                "order": 12,
                "chapter": "第四幕 · 被遗忘城堡",
                "phase_id": "p2_trials",
                "title": "孤峰古堡突进与长矛卫士恶战",
                "beat_tag": "决战前夜",
                "is_main": True,
                "location": "被遗忘城堡高廊",
                "summary": "在 153 BPM 宏伟紧迫的弦乐中杀穿重装长矛卫士与城堡精英阵列，构筑进入最终成型的爆发态。",
                "emotional_intent": "把庄严宏阔的城堡氛围与极速攻防节奏拉满，预示最终审判将至。",
                "emotion_score": 80,
                "emotion_tone": "庄严紧迫",
                "bgm_cue": "被遗忘城堡战曲 (153 BPM)",
                "involved_character_ids": ["player_wizard"],
                "reward_or_shift": "叩响城堡王座大厅之门"
            },
            {
                "id": "b13_king_queen_climax",
                "order": 13,
                "chapter": "第四幕 · 城堡决战",
                "phase_id": "p2_trials",
                "title": "双子王座：182 BPM 死斗国王与女王",
                "beat_tag": "第三大关高潮",
                "is_main": True,
                "location": "被遗忘城堡王座厅",
                "summary": "在极速 182 BPM 双主旋律交错中同时周旋于狂暴重斩的国王、操控魔典与飞剑的女王，并破解两人的石柱换位合体终极技。",
                "emotional_intent": "全作最考验多线程视野与双目标站位拉扯的高峰体验。",
                "emotion_score": 91,
                "emotion_tone": "巅峰博弈",
                "bgm_cue": "国王与女王双主旋律 (182 BPM)",
                "involved_character_ids": ["player_wizard", "king_boss", "queen_boss"],
                "reward_or_shift": "解锁纳兹拉丁正负符文与“老手”难度，直指混沌终殿"
            },
            {
                "id": "b14_chaos_threshold",
                "order": 14,
                "chapter": "第五幕 · 混沌终殿",
                "phase_id": "p3_chaos",
                "title": "叩开混沌试炼之门：哲罗姆真身现世",
                "beat_tag": "终极反转与直面",
                "is_main": True,
                "location": "混沌虚空终殿",
                "summary": "曾经在宅邸门后自嘲年迈的哲罗姆褪去随和伪装，化身为驾驭五元素与混沌之力的终极考官，宣告“只有传说法师才有资格通过这里”。",
                "emotional_intent": "利用角色人设前后巨大反差拉爆戏剧张力，赋予最终战强烈的师徒检验仪式感。",
                "emotion_score": 93,
                "emotion_tone": "敬畏震撼",
                "bgm_cue": "终战序幕 · 哲罗姆第一阶段",
                "involved_character_ids": ["player_wizard", "hieronymus"],
                "reward_or_shift": "进入全作最高规格双阶段总检阅"
            },
            {
                "id": "b15_hieronymus_phase2",
                "order": 15,
                "chapter": "第五幕 · 混沌终殿",
                "phase_id": "p3_chaos",
                "title": "混沌狂暴：全元素幻影与死神镰刀对决",
                "beat_tag": "全作情绪顶点",
                "is_main": True,
                "location": "崩塌的混沌星渊",
                "summary": "哲罗姆一阶段被击溃后回血狂暴进入二阶段，召唤多个混沌幻影同步施放扭曲光束、重力轰击与混沌收割巨镰，将整个竞技场化为紫光雷暴。",
                "emotional_intent": "把玩家整局积攒的四槽连招、传说遗物与反应速度榨干到极致，制造手心冒汗的终极胜负时刻。",
                "emotion_score": 100,
                "emotion_tone": "史诗燃爆",
                "bgm_cue": "终战狂潮 · 哲罗姆第二阶段",
                "involved_character_ids": ["player_wizard", "hieronymus"],
                "reward_or_shift": "击溃传说法师，夺得混沌奥术碎片"
            },
            {
                "id": "b16_redemption_crown",
                "order": 16,
                "chapter": "终幕 · 传奇加冕",
                "phase_id": "p4_legend",
                "title": "混沌解咒：加冕「传说法师」与荣耀凯旋",
                "beat_tag": "情感释怀",
                "is_main": True,
                "location": "凯旋后的浮空岛试炼宅邸",
                "summary": "哲罗姆大笑认输并亲手授予专属混沌奥术；凯旋回到试炼宅邸后，赛吉克、穆林夫人、阿莱西亚、塔菲全员献上庆贺，魔镜阿塔吉与徽章系统迎来深层演化。",
                "emotional_intent": "以温情抒情的终战解咒曲承接 100 分的战斗高潮，让长期付出化作实实在在的归属与荣耀。",
                "emotion_score": 88,
                "emotion_tone": "感动释怀",
                "bgm_cue": "终战余韵 · 哲罗姆的解脱",
                "involved_character_ids": ["player_wizard", "hieronymus", "serjik", "moulin", "aletheia", "taffy"],
                "reward_or_shift": "解锁混沌奥术、胜利营地状态与高阶难度循环"
            },
            {
                "id": "b17_frog_romance",
                "order": 17,
                "chapter": "多周目 · 营地彩蛋",
                "phase_id": "p4_legend",
                "title": "青蛙商人的七冠赌约（维里迪斯与阿祖尔）",
                "beat_tag": "喜剧余韵",
                "is_main": False,
                "location": "浮空岛商团聚落",
                "summary": "随玩家连续通关 1 到 7 次，嘴硬的青蛙遗物商维里迪斯王子输掉赌约，鼓起勇气约同样出身蝌蚪的奥术学徒阿祖尔出门约会，竟意外修成正果！",
                "emotional_intent": "为多周目硬核刷图注入令人会心一笑的持续叙事彩蛋奖励。",
                "emotion_score": 76,
                "emotion_tone": "甜萌搞笑",
                "bgm_cue": "浮空岛试炼宅邸主题",
                "involved_character_ids": ["player_wizard", "serjik"],
                "reward_or_shift": "解锁多周目专属营地彩蛋剧情"
            },
            {
                "id": "b18_dead_mage_mastery",
                "order": 18,
                "chapter": "多周目 · 极限登顶",
                "phase_id": "p4_legend",
                "title": "集齐混沌奥术、彻底解咒与征服「死亡传说法师」",
                "beat_tag": "宗师圆满",
                "is_main": False,
                "location": "浮空岛枢纽与全诅咒混沌试炼",
                "summary": "集齐全部 13 张混沌奥术正式取代哲罗姆成为新一代混沌大师，并在最高档“死亡传说法师”难度或 4 人好友联机下再度登顶。",
                "emotional_intent": "以工作室同名最高荣誉封顶整套 Roguelite 成长弧光，满足核心动作玩家的终极掌控欲。",
                "emotion_score": 94,
                "emotion_tone": "圆满登顶",
                "bgm_cue": "终战狂潮 · 哲罗姆第二阶段",
                "involved_character_ids": ["player_wizard", "hieronymus", "nazradin"],
                "reward_or_shift": "达成真传说法师全收集与最高难度成就"
            }
        ],
        "side_quests": [
            {
                "id": "sq_frog_romance",
                "title": "青蛙商人的浪漫赌约（维里迪斯王子 × 阿祖尔）",
                "available_chapter": "首次通关后至 7 周目",
                "missable_window": "无错失窗口，随通关次数递进解锁",
                "npc_ids": ["player_wizard"],
                "summary": "遗物交易者维里迪斯王子起初打赌主角绝不可能连赢三次，输赌后被迫兑现承诺约奥术交易者阿祖尔约会，结果两位青蛙商人一拍即合。",
                "narrative_value": "典型哈迪斯式多周目长线甜味副线，把枯燥的通关计数变成追番动力。",
                "reward": "多周目专属角色成长对话与营地氛围升级"
            },
            {
                "id": "sq_serjik_tournament",
                "title": "赛吉克的地下锦标赛",
                "available_chapter": "试炼中盘随机特殊房",
                "missable_window": "无，局内触发",
                "npc_ids": ["serjik"],
                "summary": "受邀踏入赛吉克举办的地下魔法锦标赛，顶住高强度车轮战并夺下地下冠军头衔。",
                "narrative_value": "立体补完赛吉克热爱竞技表演的街头往事。",
                "reward": "海量金币、高级遗物与“地下冠军”契约奖励"
            },
            {
                "id": "sq_nox_cursed",
                "title": "不幸者诺克斯的禁忌遗物试炼",
                "available_chapter": "迷宫诅咒商店",
                "missable_window": "无，局内遭遇",
                "npc_ids": ["nox"],
                "summary": "从诺克斯处接手带副作用的古代/诅咒遗物，完成“获取多件诅咒遗物”并活过试炼的契约考核。",
                "narrative_value": "揭示拉诺瓦魔法界未经许可实验的黑暗代价。",
                "reward": "混沌宝石与顶级玻璃大炮构筑组件"
            },
            {
                "id": "sq_dr_song_lab",
                "title": "宋医生的奥术捐献研究",
                "available_chapter": "迷宫研究房",
                "missable_window": "无，局内遭遇",
                "npc_ids": ["hieronymus"],
                "summary": "宋医生获哲罗姆特许在试炼中设立实验室，用 11 件专属医疗系遗物交换玩家捐赠的奥术卡。",
                "narrative_value": "侧面展现哲罗姆宽容资助古怪学者的另一面。",
                "reward": "宋医生专属医疗/吸血/续命遗物池"
            },
            {
                "id": "sq_esme_studio",
                "title": "艾丝梅的色彩理论与奥术强化画室",
                "available_chapter": "迷宫画室商店",
                "missable_window": "无，局内遭遇",
                "npc_ids": ["player_wizard"],
                "summary": "在色彩狂热画家艾丝梅处用颜料重塑奥术形态，解锁机制级强化变体。",
                "narrative_value": "以艺术化隐喻包装“技能形态变异”系统，记忆点极强。",
                "reward": "核心奥术质变强化与契约赏金"
            },
            {
                "id": "sq_aletheia_contracts",
                "title": "阿莱西亚的 62 项试炼契约总挑战",
                "available_chapter": "第二轮回起全程常驻",
                "missable_window": "永久可完成",
                "npc_ids": ["aletheia", "nazradin"],
                "summary": "覆盖碎冰、引燃、推坑、撞墙、赤手击败巴哈杜尔、无正面符文击败贾巴拉、一击打爆塔菲与好友联机通关等 62 项设计精巧的挑战。",
                "narrative_value": "每条契约附带不同导师的犀利吐槽，兼具玩法教学与世界观补遗。",
                "reward": "持续供给混沌宝石与成就徽章"
            },
            {
                "id": "sq_hiero_door_secrets",
                "title": "门后的秘密：哲罗姆的退休心事与乌鸦对话",
                "available_chapter": "第一幕至最终战前",
                "missable_window": "通关前在宅邸门外反复交互",
                "npc_ids": ["hieronymus", "crow", "moulin"],
                "summary": "反复造访哲罗姆紧闭的大门，偷听他练习尤克里里、跟乌鸦讨论去哪找奶油以及向空气抱怨自己太老想退休。",
                "narrative_value": "以极低成本的音频/对白碎片完成最终 Boss 的立体人物铺垫。",
                "reward": "终战情感共鸣翻倍"
            }
        ],
        "dialogue_index": {
            "total_lines": total_lines,
            "main_lines": main_lines,
            "town_chatter_lines": chatter_lines,
            "chunks": chunks
        }
    }
    return m1


def build_m5() -> dict[str, Any]:
    m5 = {
        "combat_paradigm": "realtime_action",
        "combat_philosophy": "《传说法师 2》把前作令人上瘾的「四槽无蓝耗极速连招」升级为 3D 俯视角四人协作动作 Roguelite：95 张奥术 × 217 项机制质变强化 × 26 种奥术宝石 × 151 件遗物（含 9 套融合传说遗物），配合五元素跨状态连锁反应、霸体破韧惩罚窗与深坑/撞墙环境杀，让每一局都能在 30 分钟内滚雪球成型为独一无二的连招流派。",
        "global_rules": [
            {
                "rule": "四槽零蓝耗 × 绝技充能双态",
                "explanation": "角色常驻「基础 / 冲刺 / 标准 / 绝技」四大技能槽，全游无传统蓝条限制；攻击与闪避积攒绝技槽，充能满后绝技奥术自动质变为高爆发终极形态。",
                "design_purpose": "消除喝蓝药打断节奏的传统 RPG 负担，让玩家永远处于高频出招与连段衔接的攻击心流中。"
            },
            {
                "rule": "五元素连锁反应与 11 类异常状态",
                "explanation": "标准水系打减速目标立即冻结；地系打冻结目标触发碎冰；电系打冻结造成巨额导电增伤、打燃烧重置持续时间；气系打骨折直接击飞浮空并在落地追加摔伤。",
                "design_purpose": "奖励跨元素混搭（以及 4 人联机队友互相挂状态打配合），避免单一纯色流派垄断构筑。"
            },
            {
                "rule": "霸体破韧条与分级受击硬直",
                "explanation": "常规小怪按轻/中/重受击承受 0.35 秒（21 帧）、0.75 秒（45 帧）、1.00 秒（60 帧）硬直；精英与首领拥有独立霸体韧性条，破韧后进入眩晕暴露惩罚窗。",
                "design_purpose": "小怪可畅快连死浮空，首领则通过“先破韧、再爆发”强迫玩家观察招式节奏而非无脑换血。"
            },
            {
                "rule": "深坑坠落与墙体撞击环境杀",
                "explanation": "将敌人击退撞上墙壁或障碍物会追加额外撞击伤害与硬直；推入深坑则可直接造成高额地形处决。",
                "design_purpose": "赋予位移与击退型奥术极高战术价值，把关卡地形深度卷入每一秒战斗决策。"
            }
        ],
        "element_or_weakness_matrix": {
            "axes": [
                "火（高伤燃烧持续灼烧，克制风系、畏惧水系）",
                "水（减速铺垫接冻结强控，克制火系、畏惧雷系）",
                "风（高机动拉扯与击飞浮空，克制地系、畏惧火系）",
                "地（厚重霸体、骨折与碎冰爆发，克制雷系、畏惧风系）",
                "雷（高频多段感电与续烧增伤，克制水系、畏惧地系）",
                "混沌（通关后解锁的 13 张高阶跨维度法术，突破常规克制）"
            ],
            "notes": "基础五元素构成闭环克制，但真正拉开构筑上限的是「水+地碎冰」「水+雷导电」「火+雷永燃」「地+风浮空摔落」四大跨元素化学反应，在 4 人联机下收益成倍放大。"
        },
        "combatants": [
            {
                "id": "hero_wizard_arcanas",
                "name": "试炼法师（主角 · 六系 95 奥术与四槽体系）",
                "subtitle": "13 基础 · 17 冲刺 · 48 标准 · 17 绝技 × 217 强化 × 26 宝石（附 5 段官方实机演示）",
                "category": "playable_hero",
                "chapter_or_location": "全流程可控（支持 1–4 人本地同屏 / 在线联机）",
                "avatar_url": "media/portraits/FemaleWizard1.png",
                "linked_3d_id": "player_wizard_female",
                "role_design_intent": "以极简四键位承载 95 张高辨识度奥术，通过“开局选系定基调 + 局内 217 项机制强化变异 + 151 件遗物事件触发”让玩家亲手拼装出近战拳师、弹幕炮台、召唤师、冲刺刺客或混沌收割者。",
                "stats_summary": "支持 4 人联机差异化站位；基础无蓝耗靠冷却与充能次数循环，受击硬直分级明确，配合 9 套传说遗物可达成质变飞跃。",
                "weaknesses_and_resistances": "自身脆皮无常驻格挡键，高度依赖冲刺无敌帧、站位拉扯以及水盾/土盾/吸血等防御构筑维持续航。",
                "ai_behavior_summary": "玩家自由操控；支持键鼠精准指针瞄准或手柄双摇杆 + 3 档辅助瞄准（关/低/高），施法收招均可借冲刺早取消。",
                "difficulty_scaling": "随 6 档难度（学徒→死亡传说法师）与 5 枚诅咒符文叠加，对冲刺无敌帧时机、元素反应效率与残血急救的要求指数级提升。",
                "counterplay_summary": "核心操盘铁律：用低冷却基础/冲刺奥术不断贴身蹭绝技槽与破韧 → 触发跨元素状态（如减速转冻结、骨折接浮空）→ Boss 破韧瞬间倾泻强化标准奥术与满槽绝技爆发。",
                "vault_ref": "arcana_relics_combat_report",
                "skills": [
                    {
                        "id": "arcana_fire_starter",
                        "name": "火系奥术套组（15 张 · 灼烧爆发流）",
                        "skill_type": "初始元素流派（含实机演示）",
                        "element_or_tag": "火系 / 燃烧",
                        "unlock_condition": "序章可直接择定为初始元素",
                        "design_intent": "打造最直观爽快的高伤直球进攻体验：以「火球 / 焰击 / 炽焰鞭 / 火焰吐息 / 炽龙弧 / 炼狱光束」叠加高层燃烧持续灼烧敌群。",
                        "logic_summary": "近中距烈焰挥砍配合多段火球投射与龙炎横扫，命中叠加燃烧持续掉血；经艾丝梅强化后可衍生火焰回旋镖、光束击杀连环爆燃与额外火龙。",
                        "counterplay": "注意自身近战前摇与火系低控场短板，推荐混搭电系重置燃烧或风系拉扯安全距离。",
                        "metrics": {
                            "startup_frames": 8,
                            "active_frames": 18,
                            "recovery_frames": 10,
                            "total_frames": 36,
                            "fps": 60,
                            "range_or_shape": "前方扇形斩击 + 直线火球/龙弧",
                            "damage_rating": "极高（直伤 + 燃烧持续伤）",
                            "cooldown": "基础 0s / 标准 4–7s",
                            "special_properties": ["叠加燃烧状态", "强化可衍生连环爆炸", "绝技变身巨龙烈焰"]
                        },
                        "timeline_segments": [
                            {"label": "引火起手", "phase": "startup", "start_f": 0, "end_f": 8},
                            {"label": "烈焰命中与挂燃", "phase": "active", "start_f": 8, "end_f": 26},
                            {"label": "冲刺取消窗口", "phase": "cancel", "start_f": 26, "end_f": 36}
                        ],
                        "video_clip_url": "media/clips/StartingFireArcana.mp4",
                        "linked_animation_name": "【火系基础】火球术施法"
                    },
                    {
                        "id": "arcana_water_starter",
                        "name": "水系奥术套组（17 张 · 控场冻结流）",
                        "skill_type": "初始元素流派（含实机演示）",
                        "element_or_tag": "水系 / 减速与冻结",
                        "unlock_condition": "序章可直接择定为初始元素",
                        "design_intent": "以强力群体控场建立安全舒适区：先减速再冻结冻住整片敌阵，为新手与多人联机队友创造稳定输出窗口。",
                        "logic_summary": "以「水悠悠球 / 寒霜之刃 / 暴风雪 / 冰矛 / 碎浪前线 / 冰霜弯刀」覆盖中远程拉扯与大范围控场，冰矛可将敌人钉墙冻结，暴风雪强化后结束追加冰陨石砸落。",
                        "counterplay": "冰冻对 Boss 持续时间衰减，宜搭配地系奥术触发碎冰或电系奥术打出高额导电倍伤。",
                        "metrics": {
                            "startup_frames": 9,
                            "active_frames": 22,
                            "recovery_frames": 10,
                            "total_frames": 41,
                            "fps": 60,
                            "range_or_shape": "中远距伸缩水球 + 大范围暴风雪圆阵",
                            "damage_rating": "中高（强硬控 + 反应倍伤）",
                            "cooldown": "基础 0s / 标准 5–8s",
                            "special_properties": ["减速转冻结连锁", "冰矛钉墙撞击", "水盾格挡投射物"]
                        },
                        "timeline_segments": [
                            {"label": "凝水聚形", "phase": "startup", "start_f": 0, "end_f": 9},
                            {"label": "急流冲击与冻结", "phase": "active", "start_f": 9, "end_f": 31},
                            {"label": "位移衔接", "phase": "cancel", "start_f": 31, "end_f": 41}
                        ],
                        "video_clip_url": "media/clips/StartingWaterArcana.mp4",
                        "linked_animation_name": "【水系基础】寒霜之刃斩击"
                    },
                    {
                        "id": "arcana_wind_starter",
                        "name": "风系奥术套组（16 张 · 聚怪浮空流）",
                        "skill_type": "初始元素流派（含实机演示）",
                        "element_or_tag": "风系 / 击退、聚怪与浮空",
                        "unlock_condition": "序章可直接择定为初始元素",
                        "design_intent": "把位移、聚怪、推坑与浮空连打融为一体，赋予动作高手行云流水般的战场统治力。",
                        "logic_summary": "「穿刺风流 / 僧侣打击 / 旋风斩 / 风之拳 / 狂野龙卷风 / 风矢连射」能将敌群卷成一团推入深坑或撞墙，攻击骨折敌人时直接浮空连击。",
                        "counterplay": "单发爆发偏柔和，需善用地形深坑、墙壁撞击与骨折浮空放大实战效率。",
                        "metrics": {
                            "startup_frames": 6,
                            "active_frames": 20,
                            "recovery_frames": 8,
                            "total_frames": 34,
                            "fps": 60,
                            "range_or_shape": "全周聚怪龙卷 + 穿透疾风直线",
                            "damage_rating": "中（极强聚怪与环境杀效率）",
                            "cooldown": "基础 0s / 标准 4–6s",
                            "special_properties": ["高机动极速起手", "推坑与撞墙神器", "骨折目标强制浮空"]
                        },
                        "timeline_segments": [
                            {"label": "极速起风", "phase": "startup", "start_f": 0, "end_f": 6},
                            {"label": "聚怪卷席与击退", "phase": "active", "start_f": 6, "end_f": 26},
                            {"label": "无缝滑步", "phase": "cancel", "start_f": 26, "end_f": 34}
                        ],
                        "video_clip_url": "media/clips/StartingWindArcana.mp4",
                        "linked_animation_name": "【风系绝技】聚怪风旋涡"
                    },
                    {
                        "id": "arcana_earth_starter",
                        "name": "地系奥术套组（15 张 · 破韧碎冰重击流）",
                        "skill_type": "初始元素流派（含实机演示）",
                        "element_or_tag": "地系 / 骨折与强破韧",
                        "unlock_condition": "序章可直接择定为初始元素",
                        "design_intent": "以拳拳到肉的重打击感、高破韧倍率与护盾驻场召唤物，塑造稳如磐石的近中距压制体验。",
                        "logic_summary": "「大地拳套 / 飞石射击 / 大地之环 / 滚石 / 钻地巨龙 / 大地立方」造成厚重骨折与硬直，敲击冰冻敌人时直接触发碎冰高爆，并可召唤岩灵与护盾环绕作战。",
                        "counterplay": "部分重招前摇稍长，需借大地护盾或冲刺取消规避敌方快攻。",
                        "metrics": {
                            "startup_frames": 11,
                            "active_frames": 18,
                            "recovery_frames": 11,
                            "total_frames": 40,
                            "fps": 60,
                            "range_or_shape": "近距重拳冲击波 + 全周震地环",
                            "damage_rating": "高（全游最强破韧与碎冰终结）",
                            "cooldown": "基础 0s / 标准 5–7s",
                            "special_properties": ["高破韧倍率", "施加骨折状态", "击碎冰冻目标触发重爆"]
                        },
                        "timeline_segments": [
                            {"label": "蓄劲抬拳", "phase": "startup", "start_f": 0, "end_f": 11},
                            {"label": "重拳震地破韧", "phase": "active", "start_f": 11, "end_f": 29},
                            {"label": "收势可冲刺", "phase": "cancel", "start_f": 29, "end_f": 40}
                        ],
                        "video_clip_url": "media/clips/StartingEarthArcana.mp4",
                        "linked_animation_name": "【地系基础】大地重拳连打"
                    },
                    {
                        "id": "arcana_lightning_starter",
                        "name": "雷系奥术套组（16 张 · 高频电击暴击流）",
                        "skill_type": "初始元素流派（含实机演示）",
                        "element_or_tag": "雷系 / 电击与高频连打",
                        "unlock_condition": "序章可直接择定为初始元素",
                        "design_intent": "以密集多段电弧连跳与高暴击收益，成为暴击吸血、遗物高频触发流派的天然发动机。",
                        "logic_summary": "「火花闪电 / 雷电旋刃 / 连锁闪电 / 电流轨道 / 天雷击 / 磁力重砸」在敌群间高频弹跳施加电击僵直，命中冻结敌人造成巨额额外导电伤害、命中燃烧敌人则刷新灼烧时间。",
                        "counterplay": "单跳伤害偏低，极度依赖暴击几率遗物、电击扩散与多目标连锁发挥上限。",
                        "metrics": {
                            "startup_frames": 7,
                            "active_frames": 24,
                            "recovery_frames": 8,
                            "total_frames": 39,
                            "fps": 60,
                            "range_or_shape": "多目标弹跳电弧 + 全屏天雷阵",
                            "damage_rating": "极高（高频多段触发暴击与遗物）",
                            "cooldown": "基础 0s / 标准 4–7s",
                            "special_properties": ["高频多段命中", "电击连锁僵直", "对冻结巨额增伤 / 续燃"]
                        },
                        "timeline_segments": [
                            {"label": "引雷聚电", "phase": "startup", "start_f": 0, "end_f": 7},
                            {"label": "高频多段电击", "phase": "active", "start_f": 7, "end_f": 31},
                            {"label": "快速回正", "phase": "cancel", "start_f": 31, "end_f": 39}
                        ],
                        "video_clip_url": "media/clips/StartingLightningArcana.mp4",
                        "linked_animation_name": "【雷系基础】火花闪电释放"
                    },
                    {
                        "id": "arcana_chaos_mastery",
                        "name": "混沌系高阶奥术套组（13 张 · 终局通关奖励）",
                        "skill_type": "终局隐藏元素流派",
                        "element_or_tag": "混沌系 / 空间撕裂与幻影",
                        "unlock_condition": "击败最终首领哲罗姆逐张解锁",
                        "design_intent": "作为通关最高荣誉回馈，提供打破传统元素规则的强力机制：空间传送、幻影同步施法与穿透巨镰，大幅拉长多周目构筑深度。",
                        "logic_summary": "包含「混沌弓 / 混沌长矛 / 混沌收割者 / 混沌回声 / 幻影指令 / 奥术干预 / 扭曲光束 / 虚空黑洞 / 混沌回弹」等 13 张跨维度法术，可召唤双幻影协同攻击或将敌人强行传送入混沌风暴。",
                        "counterplay": "需反复攻克哲罗姆逐张收集，且多张混沌法术自带高风险贴身或蓄力节奏。",
                        "metrics": {
                            "startup_frames": 8,
                            "active_frames": 24,
                            "recovery_frames": 10,
                            "total_frames": 42,
                            "fps": 60,
                            "range_or_shape": "全屏裂隙拉扯 / 幻影投影 / 穿透光束",
                            "damage_rating": "顶级（跨规则终局强度）",
                            "cooldown": "基础 0s / 标准 5–8s",
                            "special_properties": ["无视常规元素克制", "幻影同步连击", "配混沌徽章暴伤递增"]
                        },
                        "timeline_segments": [
                            {"label": "撕裂虚空", "phase": "startup", "start_f": 0, "end_f": 8},
                            {"label": "混沌幻影倾泻", "phase": "active", "start_f": 8, "end_f": 32},
                            {"label": "闪身脱出", "phase": "cancel", "start_f": 32, "end_f": 42}
                        ],
                        "linked_animation_name": "【混沌基础】死神巨镰横斩"
                    },
                    {
                        "id": "arcana_dash_system",
                        "name": "冲刺奥术与双冲刺无敌帧机制（17 张位移进攻技）",
                        "skill_type": "核心位移与防御系统",
                        "element_or_tag": "全六系 / 无敌帧 + 反击",
                        "unlock_condition": "全流程常驻，可随局内替换为任意冲刺奥术",
                        "design_intent": "将《传说法师》标志性的“进攻型冲刺”全面升级：闪避不再只是被动逃命，而能在穿越敌阵与深坑的瞬间留下火焰地雷、寒冰残影、电流轨线或混沌屏障。",
                        "logic_summary": "触发瞬间开启清晰无敌帧窗口（可穿过弹幕与深坑），配合冲刺遗物可衍生二次冲刺、闪避云雾反爆与追踪飞弹，形成极具攻击性的“游龙”打法。",
                        "counterplay": "切忌在无敌帧结束后停留在 Boss 重击落点或深坑边缘，善用冷却节奏留好保命充能。",
                        "metrics": {
                            "startup_frames": 1,
                            "active_frames": 14,
                            "recovery_frames": 5,
                            "total_frames": 20,
                            "fps": 60,
                            "range_or_shape": "高速直线突进 + 沿途陷阱/残影",
                            "damage_rating": "中（极高战术生存与连招衔接价值）",
                            "cooldown": "极短（支持多充能与遗物强化）",
                            "special_properties": ["穿越弹幕无敌帧", "跨越地形深坑", "可早取消大多数技能收招"]
                        },
                        "timeline_segments": [
                            {"label": "瞬发启动", "phase": "startup", "start_f": 0, "end_f": 1},
                            {"label": "无敌位移与沿途施法", "phase": "invincible", "start_f": 1, "end_f": 15},
                            {"label": "落地衔招", "phase": "cancel", "start_f": 15, "end_f": 20}
                        ],
                        "linked_animation_name": "【冲刺】凌空无敌冲刺"
                    }
                ]
            },
            {
                "id": "boss_forest_guardian",
                "name": "森林守护者（丛林小首领）",
                "subtitle": "第一生态群落精英考官 · 52 条动画 / 冲锋震地与旋风压制",
                "category": "elite_enemy",
                "chapter_or_location": "第一生态群落 · 原始丛林精英祭坛",
                "avatar_url": "media/ui/Forest_Guardian_Icon_Normal.png",
                "linked_3d_id": "boss_forest_guardian",
                "role_design_intent": "玩家在第一张大地图遭遇的首个正式高韧性精英首领，负责清晰演示「观察红光预警 → 侧向冲刺躲冲锋 → 击破霸体护盾触发硬直」的核心战斗语法。",
                "stats_summary": "中前期守关精英血量，具备独立霸体盾与受击后退/撞墙硬直状态，护盾破碎时头像切换为眩晕态。",
                "weaknesses_and_resistances": "冲锋落空撞墙或连续挥锤收招时暴露明显破绽，易受火系持续灼烧与风系拉扯压制。",
                "ai_behavior_summary": "由专属行为树与冲锋距离检测驱动：中远距优先发动长距离冲刺逼近，贴身后衔接三段重锤普攻、地裂冲击波或旋风横扫，随血量转阶段加速攻击频率。",
                "difficulty_scaling": "高难度下冲锋与旋风衔接间隔缩短，容错降低。",
                "counterplay_summary": "斜向冲刺诱使其长途冲锋落空，趁收招或撞墙刹那倾泻高破韧奥术打入眩晕。",
                "vault_ref": "arcana_relics_combat_report",
                "skills": [
                    {
                        "id": "fg_hammer_combo",
                        "name": "重锤三连拍击",
                        "skill_type": "近战连段",
                        "element_or_tag": "物理 / 击退",
                        "design_intent": "惩罚原地贴脸站桩，教会玩家利用冲刺穿过正面扇区绕背输出。",
                        "logic_summary": "分 A/B/C 三段循序挥舞巨木战锤，每段含明显抬手蓄力、砸地判定与收招停顿。",
                        "counterplay": "看准抬手冲刺至其背后盲区全力打背。",
                        "metrics": {"startup_frames": 24, "active_frames": 18, "recovery_frames": 26, "total_frames": 68, "fps": 60, "range_or_shape": "前方宽幅扇形", "damage_rating": "中高"},
                        "linked_animation_name": "【连段】巨木重锤挥击"
                    },
                    {
                        "id": "fg_sprint_charge",
                        "name": "狂野猛冲",
                        "skill_type": "直线突进",
                        "element_or_tag": "物理 / 撞墙硬直",
                        "design_intent": "检验玩家对长距离直线预警的横移闪避反应，并奖励诱导撞墙。",
                        "logic_summary": "伏身蓄力后高速直线狂奔，沿途撞飞一切目标；撞击障碍物或终点急刹产生显著收招空档。",
                        "counterplay": "垂直于冲锋轴线侧闪，立刻反手破盾。",
                        "linked_animation_name": "【突进】狂野猛冲"
                    },
                    {
                        "id": "fg_earth_wave",
                        "name": "丛林地裂波",
                        "skill_type": "中远程冲击波",
                        "element_or_tag": "地系 / 震荡",
                        "design_intent": "封锁远程法师安逸风筝的直线走廊。",
                        "logic_summary": "重砸地面沿前方释放推进式地裂波纹，迫使远程流派保持横向走位。",
                        "linked_animation_name": "【震地】丛林地裂冲击波"
                    },
                    {
                        "id": "fg_whirlwind",
                        "name": "巨木旋风斩",
                        "skill_type": "全周范围压制",
                        "element_or_tag": "物理 / 霸体",
                        "design_intent": "迫使贪刀近战玩家及时抽身拉开距离，建立一进一退的攻防节奏。",
                        "logic_summary": "高举巨锤旋转逼近周围目标，持续时间结束后短暂喘息。"
                    }
                ]
            },
            {
                "id": "boss_bahador",
                "name": "巴哈杜尔与阿克兰（丛林大首领）",
                "subtitle": "第一大关终极霸主 · 3 阶段 BPM 加速 (130→138→146) · 102 条动画",
                "category": "boss",
                "chapter_or_location": "第一生态群落 · 丛林终战竞技场",
                "avatar_url": "media/portraits/Bahadur.png",
                "linked_3d_id": "boss_bahador",
                "role_design_intent": "全作第一道真正意义上的三阶段生态大考：巨兽本体负责刚猛近战与跃击砸地，搭档阿克兰不断投掷毒种与制造毒雾，考验玩家在持续变快的节奏中平衡走位与破韧。",
                "stats_summary": "大型重甲巨兽血池，按 1P–4P 人数动态缩放；拥有清晰的三阶段血线切换与眩晕恢复循环。",
                "weaknesses_and_resistances": "每次重砸与跃击落地后存在可观惩罚窗口；若能在阿克兰撒种后迅速拉开干净区域，可大幅压缩毒雾威胁。",
                "ai_behavior_summary": "行为树驱动 6 大核心招式并由阶段控制器按三阶段逐级强化：从一阶段单发重击逐步演化为三阶段高速连砸、连环巨石与全屏跃击毒雾联动。",
                "phases": [
                    {"phase_name": "第一阶段（130 BPM 试探期）", "trigger": "HP 100%–70%", "behavior_shift": "以基础重挥、单发巨石投掷与零星毒种为主，帮助玩家读懂巨兽攻击半径。", "counterplay": "贴身诱发重挥后绕背破韧，留绝技等破盾爆发。"},
                    {"phase_name": "第二阶段（138 BPM 狂怒加速）", "trigger": "HP 70%–35%", "behavior_shift": "音乐切换 138 BPM，重攻击与巨石升级为二阶段变体，频繁动用跃击前扑与毒气喷吐封锁场地。", "counterplay": "跃击落地瞬间利用冲刺无敌帧穿过冲击波，切勿站在毒雾内硬拼。"},
                    {"phase_name": "第三阶段（146 BPM 暴雨终局）", "trigger": "HP 35%–0%", "behavior_shift": "音乐飙至 146 BPM 伴随雷雨，全招式切换三阶段极速狂暴连段，压迫感拉满。", "counterplay": "保留大范围控制/绝技打断攻势，一举清空剩余血线。"}
                ],
                "difficulty_scaling": "在“大法师”及以上难度获封活体堡垒，护盾回复更快且攻击连段衔接极紧。",
                "counterplay_summary": "绕背破韧为核心，优先清理或规避阿克兰播撒的毒种区域，把绝技留给二三阶段破盾瞬间。",
                "vault_ref": "arcana_relics_combat_report",
                "skills": [
                    {
                        "id": "bahador_attack_ab",
                        "name": "巨木连挥（三阶段递增变体）",
                        "skill_type": "近战连段",
                        "element_or_tag": "物理 / 击飞",
                        "design_intent": "用三套不同节奏的 P1/P2/P3 挥击动画制造肉眼可见的阶段提速压迫感。",
                        "logic_summary": "左右交替大弧横扫（Attack A/B），随阶段提升出手速度与追击位移。",
                        "counterplay": "向挥臂反方向斜前冲刺切入身侧死角。",
                        "linked_animation_name": "【普攻】巨木连挥横扫"
                    },
                    {
                        "id": "bahador_heavy",
                        "name": "撼地重砸（P1–P3）",
                        "skill_type": "高伤范围重击",
                        "element_or_tag": "地系 / 震荡",
                        "design_intent": "以大前摇高回报制造全战最鲜明的躲避-反击高光瞬间。",
                        "logic_summary": "高举巨木蓄力狠砸地面，爆发大范围泥浆与地裂冲击。",
                        "counterplay": "出圈躲过砸地后立即贴脸打满一整套连招。",
                        "linked_animation_name": "【重击】撼地巨木重砸"
                    },
                    {
                        "id": "bahador_boulder",
                        "name": "巨石轰掷（P1–P3）",
                        "skill_type": "远程抛射",
                        "element_or_tag": "地系 / 投射物",
                        "design_intent": "阻止远程流派在地图对角线安逸输出。",
                        "logic_summary": "掘起泥岩巨石向目标高速投掷，三阶段出手频率显著提高。",
                        "linked_animation_name": "【远程】泥岩巨石轰掷"
                    },
                    {
                        "id": "bahador_jump",
                        "name": "追踪泰山压顶",
                        "skill_type": "大范围跃击突进",
                        "element_or_tag": "物理 / 全场压迫",
                        "design_intent": "瞬间抹平远程距离，强迫玩家在落地刹那交出精准冲刺。",
                        "logic_summary": "跃起转向锁定目标位置重重砸下，附带环形震波。"
                    },
                    {
                        "id": "bahador_poison_seed",
                        "name": "阿克兰毒种播撒与毒雾喷涌",
                        "skill_type": "区域封锁",
                        "element_or_tag": "毒雾 / 场地限制",
                        "design_intent": "把“双人搭档”设定具象为持续压缩安全空间的机制压力。",
                        "logic_summary": "小搭档阿克兰朝场地播撒会滞留毒雾的孢子，配合巴哈杜尔的近战推挤逼迫玩家转场拉扯。"
                    }
                ]
            },
            {
                "id": "boss_sand_mage",
                "name": "沙之法师（沙漠小首领）",
                "subtitle": "第二生态群落召唤型精英 · 爆裂弹幕、射线与幽魂蛇卵",
                "category": "elite_enemy",
                "chapter_or_location": "第二生态群落 · 失落沙漠精英房",
                "avatar_url": "media/portraits/Koutool_Brown.png",
                "linked_3d_id": "miniboss_sand_mage",
                "role_design_intent": "与丛林纯近战精英截然相反的纯法系召唤精英，专门惩罚只顾盯着 Boss 本体、不清理召唤卵的短视打法（赛吉克甚至有专属台词吐槽玩家死于沙之法师）。",
                "stats_summary": "远程施法型精英血量，具备独立召唤阶段与中远距火力网。",
                "weaknesses_and_resistances": "近身防卫薄弱，极惧高机动突进与大范围 AOE 同步清卵。",
                "ai_behavior_summary": "远程持续施放爆裂弹与追踪射线，定期进入召唤阶段产下幽魂蛇卵，若被贴身则挥杖近战击退。",
                "difficulty_scaling": "高难度下爆裂弹幕与孵化节奏更密集。",
                "counterplay_summary": "优先用范围奥术摧毁幽魂蛇卵，再利用冲刺穿越射线逼近强杀本体。",
                "skills": [
                    {"id": "sm_explosive", "name": "爆裂沙球弹幕", "skill_type": "范围投射", "element_or_tag": "地/暗影", "design_intent": "以延迟炸裂区域迫使玩家不断变换落脚点。", "logic_summary": "连发在终点或命中时剧烈炸开的能量球。", "linked_animation_name": "【近战】贴身挥杖击退"},
                    {"id": "sm_ray", "name": "沙漠穿刺射线", "skill_type": "直线光束", "element_or_tag": "远程狙击", "design_intent": "以高航速光束惩戒走位僵直的施法停顿。", "logic_summary": "短暂瞄准提示后发射高速贯穿射线。", "linked_animation_name": "【召唤】幽魂蛇卵召唤仪轨"},
                    {"id": "sm_summon_egg", "name": "幽魂蛇卵召唤", "skill_type": "召唤机制", "element_or_tag": "召唤 / 增援", "design_intent": "制造目标优先级抉择，检验玩家清场效率。", "logic_summary": "进入召唤阶段在场地布下多枚幽魂蛇卵，不及时击破将孵化出持续骚扰的蛇群。", "linked_animation_name": "【召唤】幽魂蛇卵召唤仪轨"}
                ]
            },
            {
                "id": "boss_mace_head",
                "name": "重锤巨怪（沙漠/混沌重装精英）",
                "subtitle": "滚球冲撞与前后连砸的近战重坦 · 51 条动画",
                "category": "elite_enemy",
                "chapter_or_location": "失落沙漠 / 高阶精英房",
                "avatar_url": "media/ui/Earth_Icon_Normal.png",
                "linked_3d_id": "miniboss_mace_head",
                "role_design_intent": "以极强压迫感的重型碾压与前后双面砸击打破“无脑绕背就绝对安全”的惯性思维。",
                "stats_summary": "重装高韧性精英，护盾厚实但动作轨迹大开大合。",
                "weaknesses_and_resistances": "滚球撞停与跃击砸地后存在明显僵直窗口，惧怕冰冻减速与地形深坑。",
                "ai_behavior_summary": "远距蜷缩发动高速滚球碾压或大跳砸地，近身则交替使用前砸连击与反手后砸防范绕背。",
                "difficulty_scaling": "高难度下连砸段数与滚球追踪转向增强。",
                "counterplay_summary": "切忌贴屁股贪刀，看到转身前摇立刻侧闪躲过反手后砸。",
                "skills": [
                    {"id": "mh_roll", "name": "铁球狂滚", "skill_type": "持续突进", "element_or_tag": "物理 / 霸体", "design_intent": "高速全场追猎，逼迫玩家利用障碍物与冲刺变向。", "logic_summary": "缩身化作重锤铁球高速滚撞目标，结束时惯性急停。", "linked_animation_name": "【突进】缩身铁球狂滚"},
                    {"id": "mh_slam_combo", "name": "前后双面重砸连击", "skill_type": "反绕背近战", "element_or_tag": "物理 / 重硬直", "design_intent": "专门反制习惯贴背输出的动作老手。", "logic_summary": "正前方重砸连段后迅速衔接回身背砸，覆盖 360° 近身范围。", "linked_animation_name": "【重砸】前后双面连砸"},
                    {"id": "mh_jump", "name": "裂地大跳砸击", "skill_type": "范围突进", "element_or_tag": "地系 / 震荡", "design_intent": "配合滚球形成双维度拉近手段。", "logic_summary": "高高跃起猛砸落点并激起碎石冲击。", "linked_animation_name": "【跃击】裂地大跳砸击"}
                ]
            },
            {
                "id": "boss_jabaara",
                "name": "贾巴拉（沙漠大首领）",
                "subtitle": "第二大关地形改写女巫 · 深坑沙墙 / 双轨沙暴终极光束 · 108 条动画",
                "category": "boss",
                "chapter_or_location": "第二生态群落 · 沙漠终战神殿",
                "avatar_url": "media/portraits/Jabara.png",
                "linked_3d_id": "boss_jabaara",
                "role_design_intent": "全作最具空间想象力的 Boss：她不仅攻击玩家，更直接改造脚下的竞技场——凭空劈开深坑、升起沙墙、制造地陷，再配以横扫全场的双轨沙暴射线，把俯视角空间博弈推向新高度。",
                "stats_summary": "高机动高爆发中盘首领，拥有独立的破盾专属变奏音轨与「力竭喘息」高收益反击窗口。",
                "weaknesses_and_resistances": "发动大型终极射线或地形大招后会进入短暂「力竭（Tired）」状态，是倾泻全套爆发的黄金时机。",
                "ai_behavior_summary": "以高速位移拉开距离，交替调用「战场造坑 / 沙墙封锁 / 地陷崩塌 / 冰晶碎片 / 近身连斩 / 双轨沙暴射线」，阶段越靠后地形破坏越剧烈。",
                "phases": [
                    {"phase_name": "第一阶段（沙海布阵）", "trigger": "HP 100%–55%", "behavior_shift": "召唤沙墙分割视线，辅以冰晶齐射、高速冲刺与贴身双连斩。", "counterplay": "绕开沙墙死角，保持中距准备打断或冲刺近身。"},
                    {"phase_name": "第二阶段（深坑裂地与双轨终极光束）", "trigger": "HP 55%–0%", "behavior_shift": "撕裂地面开启危险深坑与地陷崩塌，频发左右双轨横扫沙暴终极射线；破盾时触发专属变奏乐。", "counterplay": "谨防失足跌入新造深坑，贴近射线死角躲过后抓住力竭窗口一套带走。"}
                ],
                "difficulty_scaling": "大法师难度下技能派生更快、场地安全格更少，被穆林夫人称为“拉诺瓦罕见的沙漠魔法奇观”。",
                "counterplay_summary": "时刻留意脚下新生成的深坑边界，利用冲刺跨越狭窄地裂，紧盯大招后的力竭窗口猛攻。",
                "vault_ref": "arcana_relics_combat_report",
                "skills": [
                    {"id": "jab_arena_pit", "name": "战场重构：深坑撕裂与沙墙筑垒", "skill_type": "地形改写", "element_or_tag": "沙暴 / 空间控制", "design_intent": "将环境本身变成动态迷宫，彻底打破一成不变的圆形安全场地。", "logic_summary": "吟唱后在竞技场内动态生成深坑与阻挡弹道的厚重沙墙，并可触发局部地陷崩塌。", "linked_animation_name": "【地形改写】深坑撕裂召唤"},
                    {"id": "jab_sand_beam", "name": "沙暴射线与左右双轨终极横扫", "skill_type": "大范围扫射", "element_or_tag": "风沙 / 高伤持续", "design_intent": "在高危地形上叠加旋转扇形扫射，把走位紧张感推至极点。", "logic_summary": "短暂警示后射出强力沙暴光束；终极版分左右双轨大角度横扫，收招后进入力竭喘息。", "linked_animation_name": "【爆发】女巫沙暴咆哮"},
                    {"id": "jab_ice_shards", "name": "沙漠寒晶齐射", "skill_type": "扇形弹幕", "element_or_tag": "冰/远程", "design_intent": "以异色冰晶弹幕制造视觉反差，封锁玩家横向奔跑路径。", "logic_summary": "高速射出扇形散射的锐利冰晶弹幕。", "linked_animation_name": "【远程】沙漠寒晶齐射"},
                    {"id": "jab_slash", "name": "幻影急闪连斩（A/B/终结）", "skill_type": "高速近战", "element_or_tag": "近战 / 爆发", "design_intent": "反制一味贴脸强杀的近战流派。", "logic_summary": "高速瞬移贴近挥出二段至三段大弧斩击，辅以咆哮震退。", "linked_animation_name": "【瞬移】沙影急闪"}
                ]
            },
            {
                "id": "boss_faspear",
                "name": "长矛卫士（城堡小首领）",
                "subtitle": "第三生态群落高机动枪兵精英 · 18 项技能与投枪召武 · 68 条动画",
                "category": "elite_enemy",
                "chapter_or_location": "第三生态群落 · 被遗忘城堡精英厅",
                "avatar_url": "media/ui/Guardian_Icon_Normal.png",
                "linked_3d_id": "miniboss_faspear",
                "role_design_intent": "城堡关的“速度与突刺质检员”：用极长攻击纵深、连续冲刺穿刺与投矛召武，提前把玩家拉进城堡关 153–182 BPM 的高速节奏。",
                "stats_summary": "高机动精英血量，具备独立兵器模型与多套进阶连段。",
                "weaknesses_and_resistances": "直线突刺轴线窄且惯性大，极易被侧向冲刺闪避后反手集火。",
                "ai_behavior_summary": "灵活切换冲锋连击、长矛突刺连段、连续横扫、高空跳砸以及远程投矛后重新召枪。",
                "difficulty_scaling": "精英与高难版本追加连段派生与落雷链式爆破。",
                "counterplay_summary": "绝不站在其正前方直线，每次听见冲刺/投矛提示即刻垂直侧闪并打断连击。",
                "skills": [
                    {"id": "fs_charge_combo", "name": "破阵冲锋连击", "skill_type": "长距突进", "element_or_tag": "物理 / 贯穿", "design_intent": "用超长纵深冲刺逼迫玩家横向移动而非直线后退。", "logic_summary": "挺枪长驱直入并衔接回马挑刺。", "linked_animation_name": "【突进】破阵长矛冲锋"},
                    {"id": "fs_pierce_multi", "name": "疾风连刺与多段横扫", "skill_type": "中距高频连段", "element_or_tag": "物理 / 压制", "design_intent": "检验中距贴身博弈的无敌帧把控。", "logic_summary": "向前连续突刺并接多段大范围横扫连招。", "linked_animation_name": "【连刺】疾风突刺连击"},
                    {"id": "fs_spear_throw", "name": "投矛穿刺与召武跳砸", "skill_type": "远程/跃击复合", "element_or_tag": "远程 + 范围爆破", "design_intent": "打通远近全距离压制链条。", "logic_summary": "掷出长矛贯穿远处敌人后重新召唤武器，并衔接带连锁爆破的高空跳砸。", "linked_animation_name": "【跃击】高空跳砸爆破"}
                ]
            },
            {
                "id": "boss_king_queen",
                "name": "国王与女王（城堡双子大首领）",
                "subtitle": "第三大关双目标协同战 · 9 棵行为树 / 独立魔典与飞剑 / 182 BPM 双主旋律",
                "category": "boss",
                "chapter_or_location": "第三生态群落 · 被遗忘城堡王座大厅",
                "avatar_url": "media/portraits/King.png",
                "linked_3d_id": "boss_king",
                "role_design_intent": "全作最精妙的多目标协同战：国王主攻近身压迫与狂暴冲锋，女王负责远程弹幕、召唤独立 AI 的「魔典」与「飞剑」并操控石柱换位，迫使玩家在 182 BPM 极速节奏中时刻统筹全局视野。",
                "stats_summary": "双 Boss 协同血线与共享阶段/破韧控制；拥有 36 项底层能力、9 棵独立行为树与 186 条动画，双主旋律配乐随战场焦点切换。",
                "weaknesses_and_resistances": "女王召唤的魔典与飞剑均可被优先摧毁以削减弹幕密度；善用大范围贯穿/连锁奥术可同时对君后造成双重伤害。",
                "ai_behavior_summary": "由总控行为树协调「国王 AI」「女王 AI」「女王魔典 AI」「女王飞剑 AI」四线并行：国王贴身逼位、女王远端拉扯与换位，血线触发后联手发动石柱合体终极技。",
                "phases": [
                    {"phase_name": "第一阶段（君后分进合击）", "trigger": "HP 100%–55%", "behavior_shift": "国王近战连斩与重砸逼迫走位，女王召唤魔典发射弹幕、指挥飞剑穿刺横扫。", "counterplay": "始终把国王与女王纳入同一视野，优先打掉骚扰性极强的飞剑或利用范围技一箭双雕。"},
                    {"phase_name": "第二阶段（狂暴石柱与合体终极技）", "trigger": "HP 55%–0%", "behavior_shift": "国王开启狂暴强化攻速，女王高频发动石柱召唤、位移换位并触发双人石柱合体终极技。", "counterplay": "看准石柱落点与女王换位闪光，保留冲刺与绝技应对合体终极大招。"}
                ],
                "difficulty_scaling": "大法师难度下合体终极技覆盖面极广且国王狂暴无缝衔接，被誉为“拉诺瓦百年难遇的奇景”。",
                "counterplay_summary": "绝不让女王脱离视野放冷枪；利用双目标并肩瞬间释放连锁闪电/暴风雪/龙卷风赚取双倍输出。",
                "vault_ref": "arcana_relics_combat_report",
                "skills": [
                    {"id": "kq_king_slash", "name": "国王 · 狂暴冲锋连斩与裂地重砸", "skill_type": "重装近战", "element_or_tag": "物理 / 狂暴", "design_intent": "充当永不停歇的正面推土机，压缩玩家安全站桩时间。", "logic_summary": "国王发动多段大弧斩击、冲刺斩连段与震地重砸，进入狂暴态后攻势更为迅猛。", "linked_animation_name": "【重砸】裂地重击砸落"},
                    {"id": "kq_queen_summons", "name": "女王 · 魔典浮游炮与御剑穿刺横扫", "skill_type": "独立 AI 召唤物", "element_or_tag": "远程弹幕 + 独立剑阵", "design_intent": "用独立运作的实体器灵打造极具层次感的立体火力网。", "logic_summary": "女王召出独立行动的魔典齐射弹幕，同时遥控飞剑执行远距穿刺与大弧横扫（两件器灵均可被击碎）。", "linked_animation_name": "【突进】狂暴冲锋斩"},
                    {"id": "kq_pillar_swap", "name": "女王 · 石柱布阵与瞬移换位", "skill_type": "控场位移", "element_or_tag": "空间调度", "design_intent": "打断玩家定点击杀节奏，实时重排君后站位。", "logic_summary": "召唤并移动场地石柱，随时发动空间换位脱离近战集火。", "linked_animation_name": "【合体】王座石柱召唤"},
                    {"id": "kq_duo_ultimate", "name": "君后合体 · 王座石柱终极技", "skill_type": "双人合体大招", "element_or_tag": "全屏高压爆发", "design_intent": "把“双人首领”的身份升华成极具仪式感的高潮演出。", "logic_summary": "满足阶段条件后君后协同引爆石柱阵与全屏联动攻势，破局后留出宝贵反攻窗口。", "linked_animation_name": "【二阶段】君王狂暴咆哮"}
                ]
            },
            {
                "id": "boss_elemental_fire",
                "name": "烈焰女皇皮拉（火元素议会首领）",
                "subtitle": "五大元素领主 · 164 BPM 6/8 拍烈焰圆舞 · 16 技能 / 46 动画",
                "category": "boss",
                "chapter_or_location": "火元素议会祭坛（随章节动态缩放）",
                "avatar_url": "media/portraits/FireElemental.png",
                "linked_3d_id": "elemental_fire_zeal",
                "role_design_intent": "以极具侵略性的全屏火龙、爆裂炎柱与天降陨石，考验玩家在高频连招间隙抓休息硬直（Rest）反打的基本功。",
                "stats_summary": "按所在章节（丛林/沙漠/城堡）× 玩家人数（1P–4P）动态缩放（1,400→5,500 HP，破韧阈值 250→1,400）。",
                "weaknesses_and_resistances": "畏惧水系控场；每轮 3–4 招连发后必定进入短暂调息硬直窗（Rest），此时可全额打断并浮空连段。",
                "ai_behavior_summary": "元素首领通用节奏脑驱动：高机动烈焰冲刺接「火龙旋刃 / 烈焰飞弹 / 直线爆炎 / 炽焰鞭 / 延迟地雷 / 陨石天降」，连招耗尽后短暂停顿暴露破绽。",
                "counterplay_summary": "连招期间专注走位避火，严密盯住她放完陨石或火龙圆阵后的停顿瞬间抢先起手破韧。",
                "skills": [
                    {"id": "ef_dragon", "name": "烈焰龙环与旋火巨龙", "skill_type": "范围爆发", "element_or_tag": "火系 / 燃烧", "design_intent": "以华丽旋转火龙逼出大范围绕圈走位。", "logic_summary": "围绕自身或向目标甩出旋转火龙阵，命中附加高额燃烧。", "linked_animation_name": "【招牌】炽焰吐息爆发"},
                    {"id": "ef_meteor", "name": "大陨石天降轰炸", "skill_type": "终极覆盖", "element_or_tag": "火系 / 大范围爆炸", "design_intent": "高风险高节奏终结技，结束后固定进入惩罚窗。", "logic_summary": "在场地投下多个带清晰地面预警圈的大小陨石，依次坠落炸裂。", "linked_animation_name": "【登场】浴火骄傲亮相"},
                    {"id": "ef_line_whip", "name": "爆炎直线与炽焰长鞭", "skill_type": "中距封路", "element_or_tag": "火系 / 连段", "design_intent": "封锁中距离直线闪避走廊。", "logic_summary": "挥舞炽焰长鞭配合延展爆炎线追击目标。", "linked_animation_name": "【连段】烈焰长鞭抽击"}
                ]
            },
            {
                "id": "boss_elemental_water",
                "name": "冰霜女王安娜希塔（水元素议会首领）",
                "subtitle": "五大元素领主 · 冰霜滑行、暴风雪与高压水柱 · 14 技能 / 48 动画",
                "category": "boss",
                "chapter_or_location": "水元素议会祭坛（随章节动态缩放）",
                "avatar_url": "media/portraits/WaterElemental.png",
                "linked_3d_id": "elemental_water_freiya",
                "role_design_intent": "以冰冻强控和高速冰面滑行严惩贪刀玩家，逼迫挑战者养成精准走位与预留冲刺的好习惯。",
                "stats_summary": "同元素议会动态矩阵（1,400→5,500 HP），连招结束后进入固定调息窗口。",
                "weaknesses_and_resistances": "畏惧雷系高爆发；避免被暴风雪与冰道连续命中导致冰冻吃满水柱。",
                "ai_behavior_summary": "高频冰霜冲刺拉扯，交替施放「水流折跃 / 高压水柱 / 暴风雪阵 / 冰道骑行 / 寒冰斩击」。",
                "counterplay_summary": "暴风雪降临时沿外圈疾走，高压水柱扫射期间切入其侧翼，待连招结束立即集火。",
                "skills": [
                    {"id": "ew_beam", "name": "高压激流水柱", "skill_type": "旋转扫射", "element_or_tag": "水系 / 击退", "design_intent": "以持续水流分割战场并测试绕圈冲刺时机。", "logic_summary": "蓄力后向前方倾泻高压水柱并随目标缓慢追踪扫射。", "linked_animation_name": "【登场】寒冰女王降临"},
                    {"id": "ew_blizzard", "name": "绝对零度暴风雪", "skill_type": "领域控场", "element_or_tag": "水系 / 减速冻结", "design_intent": "压缩战场安全面积，迫使玩家保持高频移动。", "logic_summary": "召唤覆盖大片区域的寒冰风暴，持续减速并冻结滞留者。", "linked_animation_name": "【控场】暴风雪冰爆"},
                    {"id": "ew_iceride", "name": "极寒冰道突袭与水鞭弯流", "skill_type": "高速位移进攻", "element_or_tag": "水系 / 机动", "design_intent": "防止玩家拉远距离安全回血。", "logic_summary": "踏冰高速滑行突进并伴随弯曲水浪夹击。", "linked_animation_name": "【近战】寒霜冰刃斩击"}
                ]
            },
            {
                "id": "boss_elemental_earth",
                "name": "大地领主特鲁斯（土元素议会首领）",
                "subtitle": "五大元素领主 · 162 BPM 撼地重拳、地裂横扫与终极巨钻 · 17 技能 / 50 动画",
                "category": "boss",
                "chapter_or_location": "土元素议会祭坛（随章节动态缩放）",
                "avatar_url": "media/portraits/EarthElemental.png",
                "linked_3d_id": "elemental_earth_atlas",
                "role_design_intent": "五元素中最刚猛霸道的力量试炼：大开大合的裂地横扫、弹跳飞石与终极穿地巨钻，要求玩家敢于贴近躲招并果断打满惩罚窗。",
                "stats_summary": "同元素议会动态矩阵（1,400→5,500 HP），招式普遍附带骨折与强击退。",
                "weaknesses_and_resistances": "畏惧风系极速拉扯；重型地裂与终极巨钻收招清晰，适合抢攻反制。",
                "ai_behavior_summary": "组合运用「地裂横扫 / 分裂冲击 / 陨石落雨 / 大地拳连打 / 地环突刺 / 终极巨钻突击」。",
                "counterplay_summary": "躲过地裂与巨钻后毫不犹豫贴脸抢先手破盾，切忌原地犹豫吃满落石。",
                "skills": [
                    {"id": "ee_fissure", "name": "地裂横扫与分裂冲击", "skill_type": "广域地波", "element_or_tag": "地系 / 骨折", "design_intent": "宽幅地裂检验横向冲刺与地形站位。", "logic_summary": "重拳轰地沿扇形释放多道分裂裂地岩刺。", "linked_animation_name": "【重拳】大地拳套连砸"},
                    {"id": "ee_drill", "name": "终极穿地巨钻", "skill_type": "高速重装突进", "element_or_tag": "地系 / 贯穿爆发", "design_intent": "作为签名大招营造极强压迫感并在结束后奉上反击窗。", "logic_summary": "裹挟巨岩高速直线钻击穿透战场，接终极横扫收尾。", "linked_animation_name": "【登场】震地霸气亮相"},
                    {"id": "ee_shower", "name": "落石暴雨与大地之环", "skill_type": "全周落点压制", "element_or_tag": "地系 / 封走位", "design_intent": "在近战周身和远距同时施压。", "logic_summary": "召唤环绕岩阵并降下密集落石，逼迫玩家不断游走。", "linked_animation_name": "【远程】巨岩投掷轰击"}
                ]
            },
            {
                "id": "boss_elemental_wind",
                "name": "风之主宰弗洛（风元素议会首领）",
                "subtitle": "五大元素领主 · 疾风三连斩、猎隼俯冲与全屏旋风 · 13 技能 / 38 动画",
                "category": "boss",
                "chapter_or_location": "风元素议会祭坛（随章节动态缩放）",
                "avatar_url": "media/portraits/WindElemental.png",
                "linked_3d_id": "elemental_wind_shuu",
                "role_design_intent": "以极速位移、连续风刃与漫天风矢把战斗节奏拉到飞起，迫使玩家在高速拉锯中捕捉转瞬即逝的落点破绽。",
                "stats_summary": "同元素议会动态矩阵（1,400→5,500 HP），全议会机动性第一。",
                "weaknesses_and_resistances": "畏惧火系爆发；注意赛吉克曾专门提醒“龙之防御”对抗弗洛可能适得其反。",
                "ai_behavior_summary": "高频风步闪现拉扯，连发「三段风刃斩 / 猎隼突袭 / 旋风龙卷 / 蓄力风球 / 散射风矢」。",
                "counterplay_summary": "预判其三段风刃落点提前占好侧位，趁旋风收束瞬间用高速脱手技起手。",
                "skills": [
                    {"id": "ea_slash", "name": "疾风三连斩与猎隼突袭", "skill_type": "高速位移连段", "element_or_tag": "风系 / 穿透", "design_intent": "以极短前摇考验瞬时反应与预判。", "logic_summary": "连续三段高机动风刃斩切，辅以呼啸猎隼直线突袭。", "linked_animation_name": "【连段】疾风腾空飞踢"},
                    {"id": "ea_whirl", "name": "呼啸龙卷与空气爆弹", "skill_type": "聚怪拉扯", "element_or_tag": "风系 / 扰乱走位", "design_intent": "扰乱玩家走位轴线并遮挡视角。", "logic_summary": "释放多道移动龙卷风与三段气弹，收尾后进入调息。", "linked_animation_name": "【聚怪】呼啸龙卷旋涡"}
                ]
            },
            {
                "id": "boss_elemental_lightning",
                "name": "雷霆王者沃尔特兰（雷元素议会首领）",
                "subtitle": "五大元素领主 · 169 BPM 3/4 拍电音风暴 · 16 技能 / 44 动画",
                "category": "boss",
                "chapter_or_location": "雷元素议会祭坛（随章节动态缩放）",
                "avatar_url": "media/portraits/LightningElemental.png",
                "linked_3d_id": "elemental_lightning_suman",
                "role_design_intent": "以 169 BPM 3/4 拍的摇滚舞台疯劲打造最具节奏爽感的极速对攻战：多段电闪瞬移与全场雷阵要求玩家踩着拍点连续闪避。",
                "stats_summary": "同元素议会动态矩阵（1,400→5,500 HP），拥有专属狂暴态（Rage）与高频电击压制。",
                "weaknesses_and_resistances": "畏惧地系重击与强打断；躲完其多段闪电冲锋后是最稳妥的反击拍点。",
                "ai_behavior_summary": "以轻/重闪电瞬移起手，串联「三段电击矩阵 / 雷电旋刃 / 天雷风暴 / 狂暴落雷」，连招间隙保留短喘息（SoftRest）。",
                "counterplay_summary": "盯紧地面蓝色电击指示线提前垂直横闪，趁其狂暴落雷完毕立刻破韧爆发。",
                "skills": [
                    {"id": "el_dash", "name": "极速电闪多段冲锋", "skill_type": "超高速瞬突", "element_or_tag": "雷系 / 瞬移", "design_intent": "以连续折返电冲制造惊心动魄的卡拍闪避快感。", "logic_summary": "地面亮起电痕指示线后瞬间多段高速折返穿梭，沿途留下电击伤害。", "linked_animation_name": "【移动】电闪突进"},
                    {"id": "el_zap_array", "name": "电击矩阵三连奏与雷电风暴", "skill_type": "全屏电幕", "element_or_tag": "雷系 / 电击", "design_intent": "把竞技场变成名副其实的摇滚雷电舞台。", "logic_summary": "三段连发电击矩阵（A/B/C）配全场随机天雷风暴，狂暴态下攻击节奏骤升。", "linked_animation_name": "【终极】狂暴天雷轰顶"}
                ]
            },
            {
                "id": "boss_hieronymus_final",
                "name": "最终首领 · 传说法师哲罗姆（混沌大师）",
                "subtitle": "终极双阶段总检阅 · 44 项底层能力 / 191 条动画 / 五元素 + 混沌幻影全能决战",
                "category": "boss",
                "chapter_or_location": "终幕 · 混沌终殿",
                "avatar_url": "media/portraits/Hieronymus_The_Master.png",
                "linked_3d_id": "boss_hieronymus",
                "role_design_intent": "整部《传说法师 2》的集大成终考：第一阶段他浮空傲视，如数家珍般施展火、水、风、土、雷全部五系奥术并召唤守卫图腾与光束魔方；第二阶段他回血狂暴彻底解放混沌之力，召出多个幻影分身同步施放扭曲光束、重力轰击与死神巨镰，让玩家在巅峰燃爆的对抗中证明自己配得上传说法师的桂冠。",
                "stats_summary": "全作最高规格双阶段总血池（二阶段触发额外血量加成与起始回血），配备专属浮空防打断（一阶段）、3 棵协同行为树（本体 / 光束魔方 / 混沌幻影）与双阶段专属音乐。",
                "weaknesses_and_resistances": "无单一元素短板；一阶段需优先拔除守卫图腾与光束魔方以防场面失控，二阶段需紧盯本体在混沌巨镰与螺旋弹幕收招后的短暂喘息窗（Rest）打入破韧。",
                "ai_behavior_summary": "由总控大脑在 44 项能力间动态编排连招：一阶段在地面与浮空双态切换，轮番动用五元素招牌技与机械图腾；血量归零/达标后触发狂暴转场，全面切换为高速混沌收割、多重幻影联动与环形爆破。",
                "phases": [
                    {
                        "phase_name": "第一阶段 · 五元素宗师（浮空霸体与图腾阵）",
                        "trigger": "开战至首条血线耗尽",
                        "behavior_shift": "在地面与浮空态间自如切换（浮空具霸体免疫），轮番施放烈焰连击、风矢旋风、高压水柱、地裂跳砸、雷电冲锋、龙旋火轮，并召唤「光束魔方」与「守卫图腾」增援。",
                        "counterplay": "优先摧毁守卫图腾与光束魔方防止场面雪崩；等他落地施法完毕出现短暂喘息时集中火力破韧。"
                    },
                    {
                        "phase_name": "第二阶段 · 混沌大师（回血狂暴、幻影齐发与死神镰刀）",
                        "trigger": "一阶段击破后自动触发二阶段狂暴回血转场",
                        "behavior_shift": "音乐切换二阶段高潮曲！哲罗姆挥舞左右双段「混沌收割巨镰」，召唤多个独立 AI 幻影分身同步打出「混沌之刃 / 重力轰击 / 弹幕阵列 / 扭曲光束」，辅以内外双环爆破、螺旋弹幕与传送波彻底淹没战场。",
                        "counterplay": "把所有保命冲刺留给幻影扭曲光束与双环爆破，贴身绕背躲开巨镰横扫后抓住短暂休息窗口倾泻绝技终结！"
                    }
                ],
                "difficulty_scaling": "随 6 档难度（学徒→死亡传说法师）与多周目递进，幻影同步密度、内外环爆破速度与血量倍率全面攀升，每次击败都会解锁一张新的混沌奥术。",
                "counterplay_summary": "一阶段清图腾控节奏、省药瓶；二阶段不贪刀、优先躲开幻影光束交汇点，在哲罗姆吐出“呃……只是休息了一会而已！！”的喘息窗瞬间打出满额传说套装爆发！",
                "vault_ref": "arcana_relics_combat_report",
                "skills": [
                    {
                        "id": "hiero_five_elements",
                        "name": "五元素全能联奏（火/水/风/土/雷招牌技）",
                        "skill_type": "一阶段全能轮换",
                        "element_or_tag": "五元素综合",
                        "design_intent": "以一己之力重演玩家一路闯关面对过的全部五系元素考题，体现“拉诺瓦最强法师”的绝对威压。",
                        "logic_summary": "轮流施展火焰三连、高压水柱、旋风风矢、地裂横扫与雷霆冲锋，逼迫玩家调动此前积累的全部躲招肌肉记忆。",
                        "counterplay": "依据起手特效色码（红火/蓝水/绿风/褐土/黄雷）瞬间切换对应闪避方式。",
                        "linked_animation_name": "【五元素】疾风狂旋"
                    },
                    {
                        "id": "hiero_totem_cube",
                        "name": "守卫图腾与光束魔方召唤",
                        "skill_type": "独立 AI 造物",
                        "element_or_tag": "混沌 / 场地控场",
                        "design_intent": "制造目标优先级压力，防止玩家只盯着 Boss 单点输出。",
                        "logic_summary": "在场地召出独立行动的「光束魔方」持续激光扫射，以及召唤小怪波次的「守卫图腾」。",
                        "counterplay": "第一时间转火清理图腾与魔方，保持竞技场整洁。",
                        "linked_animation_name": "【一阶段】浮空法术释放"
                    },
                    {
                        "id": "hiero_chaos_reaper",
                        "name": "混沌收割 · 左右死神巨镰斩",
                        "skill_type": "二阶段核心高危近战",
                        "element_or_tag": "混沌 / 高伤穿透",
                        "design_intent": "极具视觉冲击力的二阶段招牌杀招（触发专属台词“这才是最精彩的部分”），检验贴身反应极限。",
                        "logic_summary": "高速瞬移逼近并连续挥出左、右两段超大弧度混沌紫镰斩击，覆盖广阔正面扇区。",
                        "counterplay": "在巨镰亮光瞬间迎着刀锋向其背后冲刺穿过无敌帧。",
                        "linked_animation_name": "【二阶段】混沌收割死神巨镰"
                    },
                    {
                        "id": "hiero_phantoms",
                        "name": "混沌幻影群殴（刃阵 / 重力轰击 / 扭曲光束）",
                        "skill_type": "二阶段分身协同",
                        "element_or_tag": "混沌 / 多线弹幕",
                        "design_intent": "制造“以一敌多”的史诗终战奇观，测试玩家在密集弹幕中寻找唯一安全格的眼力。",
                        "logic_summary": "召出多个混沌分身从不同方位冲锋或俯冲现身，同步施放混沌之刃连斩、重力轰击与宽幅扭曲光束。",
                        "counterplay": "优先观察分身落位预判光束交叉点，切忌陷入场地角落。",
                        "linked_animation_name": "【五元素】大地重拳连击"
                    },
                    {
                        "id": "hiero_explosion_spiral",
                        "name": "内外双环混沌爆破与螺旋弹幕",
                        "skill_type": "全场清屏绝技",
                        "element_or_tag": "混沌 / 区域封锁",
                        "design_intent": "二阶段节奏最高潮，以清晰的内外环交替爆炸制造刀尖跳舞般的极限爽感。",
                        "logic_summary": "连续触发内环、外环、直线爆炸区，辅以旋转螺旋弹幕与传送冲击波；结束后短暂疲惫进入关键反击窗。",
                        "counterplay": "按「外环避内爆 → 冲入内环避外爆」节奏卡拍移动，爆炸一停即刻贴脸倾泻绝技！",
                        "linked_animation_name": "【二阶段】混沌虚空传送波"
                    }
                ]
            }
        ]
    }
    return m5
