---
name: game-anatomy-orchestrator
description: >-
  Designer-first, cross-genre game dissection orchestrator powered by GameAnatomy-Studio
  and bridged with REA (reverse-engineer-anything). Produces a zero-code 10-module
  interactive offline Game Design Workbench (narrative bible with avatar relationship graph,
  dual-axis story/emotion curve, full dialogue, combat & skill encyclopedia, interactive
  3D glTF & 2D sprite animation inspector, progression, level flow, economy, UI/UX, audio,
  and modern takeaways) plus a zero-code Markdown book while isolating all code/binary/REA
  artifacts inside a hidden _ai_engineering_vault/. Use whenever a game designer asks to
  dissect, reverse-engineer, or study any PC/console/mobile game (Ys, Trails, God of War,
  Unity, Unreal, Godot, native). 触发词：策划拆解游戏、解剖这款游戏、做游戏设计拆解工作台、
  剧情人物关系拆解、分析轨迹/战神/伊苏、/game-anatomy-orchestrator。
---

# 游戏策划全栈解剖总控（GameAnatomy Orchestrator）

本技能把底层逆向工具（**REA** + **`game-mechanics-deep-re`**）转化为**纯策划向、强可视化、跨品类可复用的 10 模块工作台**，适用于动作 RPG、长篇群像 JRPG（轨迹类）与 3A 动作冒险（战神类）。

## 四大不可违背红线

1. **三层物理剥离**：REA 独立安装；框架仓（`GameAnatomy-Studio`）**零版权素材/零个人路径**；每款游戏导出包落在独立外部目录（`exports/<game_id>/`）。
2. **策划净土红线（零代码泄漏）**：`designer_data/`、Web 工作台默认视图与 `markdown_book/` 中**严禁出现**十六进制内存地址、寄存器、偏移量、函数名或源码；时间用「秒 + 帧（如 `0.45s / 27帧`）」，公式用通俗中文语义表达。
3. **隐藏复刻仓完备性**：所有 REA Evidence、反编译摘要、底层数值表与 Unity/Unreal 战斗复刻架构**全量沉淀至 `_ai_engineering_vault/`**，默认隐身、按需透视，确保 AI 随时可直接复刻手感与战斗系统。
4. **多武器/多流派全量 Moveset 覆盖红线（严禁抽样凑数与空手挥舞）**：凡是主角拥有 `≥ 2` 套独立武器动作模组或战斗流派的动作游戏（如《影之刃零》《艾尔登法环》《仁王》《怪物猎人》等），**必须把每一套独立武器模组视为等价于一个独立可玩角色**：
   - 先程序化枚举底层武器/能力/蒙太奇表，落盘 `_ai_engineering_vault/datasets/weapon_moveset_inventory.json`；
   - **M5** 必须按每套独立武器模组独立成卡（`category: "hero_weapon_moveset"`），基于真实动作蒙太奇逐招拆解完整派生链（轻击链/重击/蓄力/冲刺斩/换刀或战灰/绝技/处决与精确帧表），绝不允许合并成 1 张十几招的概览卡敷衍；
   - **M8** 必须按 **「1 套独立武器模组 = 1 个独立 `.glb`」**（`category: "weapon_moveset"`）全量导出，**必须把真实 3D 武器网格挂载到角色左右手武器骨骼**（严禁空手挥舞），且**必须合并单套共享 Skin 并裁剪静止骨与非必要面部表情辅骨**（杜绝 30MB+ 爆肥和数千冗余骨骼）；
   - 由 `validate_export.py` 的 **Moveset Coverage Gate** 自动拦截验收（覆盖率 `< 90%` 或未挂武器模型直接 `FAIL`）。

---

## 四阶段标准执行流水线

```text
Stage A  外部导出初始化 & REA 底层取证   --> 调用 reverse-engineer-anything + 引擎适配器只读解包
Stage B  后台工程仓沉淀（_ai_engineering_vault） --> 调用 game-mechanics-deep-re 写实代码/公式/复刻蓝图
Stage C  10 大策划模块并行转译 + 资产导出 --> 填满 M0..M9 JSON + 导出 3D .glb / 2D 序列帧 / 立绘 / 台词分片
Stage D  零代码红线校验 & 工作台交付      --> validate_export.py + render_markdown_book.py + 启动本地工作台验收
```

1. **初始化外部游戏包**：运行框架的 `exporters/create_game_export.py --out <export_dir> --id <game_id> --title "<游戏名>" --paradigm <paradigm>` 生成目录骨架与一键启动脚本。
2. **接入 REA 与引擎适配器**：按 [references/rea-bridge-protocol.md](references/rea-bridge-protocol.md) 识别引擎（Native / Unity / Unreal / Godot），通过 REA 获取底层证据，并将所有代码/公式/复刻方案写入 `<export_dir>/_ai_engineering_vault/`。
3. **提取视觉与动作资产（M8 强制项 · 零盲猜 × 全对象全量零截断铁律）**：按 [references/asset-pipeline-guide.md](references/asset-pipeline-guide.md) 转换全量立绘差分/道具/UI/地形/特效至 `media/`；3D 主角（含全量待机/走跑跳/轻功/受击/死亡/弹反/处决/全武器与副武器）、全 Boss（含跨形态复用核查与伴生召唤物）、精英敌兵与主要 NPC 统一转标准 **`.glb`**，超 30 动作对象使用 `animation_packs` 分类纯动画流式包实现 100% 零截断；2D 角色剥离为 **PNG 序列帧（首选正面朝向）**。**严禁凭数字编号盲猜动作名或只抽 7~20 条敷衍交差**。
4. **并行填充 10 大纯策划模块**：严格遵循 [references/10-modules-contract.md](references/10-modules-contract.md) 与 [references/narrative-bible-guide.md](references/narrative-bible-guide.md) 产出 `designer_data/m0..m9.json` 与 `dialogue_chunks/*.json`。**M1 人物关系图连线 `label` 必须直白写明人物关系（如结义挚友、师徒、上下级、死敌、盟友），禁止写抽象事件成语或谜语词**；`graph_hint` 除非经零重叠校验，否则省略交由前端无重叠阵营分舱引擎自动布局。
5. **自动质检与双形态交付**：运行 `exporters/validate_export.py <export_dir>`（必须 0 Schema 报错且 **0 处代码/地址泄漏**），再运行 `exporters/render_markdown_book.py <export_dir>` 生成纯策划 Markdown 全书，最后启动 `workbench/server/serve.py` 验证浏览器渲染无报错。

## 黄金 1-Shot 启动模板

```powershell
# 1) 初始化独立外部导出目录（不污染框架仓）
python "<FRAMEWORK>/exporters/create_game_export.py" --out "<EXPORTS>/trails_fc" --id trails_fc --title "英雄传说：空之轨迹FC" --paradigm turn_based_at

# 2) 完成数据与资产填充后执行 Schema + 零代码红线校验 + Markdown 全书生成
python "<FRAMEWORK>/exporters/validate_export.py" "<EXPORTS>/trails_fc"
python "<FRAMEWORK>/exporters/render_markdown_book.py" "<EXPORTS>/trails_fc"

# 3) 启动多游戏离线策划工作台
python "<FRAMEWORK>/workbench/server/serve.py" --library "<EXPORTS>" --open
```

## 渐进式参考附件（按需查阅）

- 10 大策划模块契约与跨品类口径（伊苏/轨迹/战神）：[references/10-modules-contract.md](references/10-modules-contract.md)
- REA 外部逆向衔接与 `_ai_engineering_vault/` 沉淀协议：[references/rea-bridge-protocol.md](references/rea-bridge-protocol.md)
- M1 剧情圣经（剧作节拍/情绪曲线/百人头像关系网/台词分片）规范：[references/narrative-bible-guide.md](references/narrative-bible-guide.md)
- M8 美术与 3D `.glb` / 2D 序列帧动作提取与录屏挂载规范：[references/asset-pipeline-guide.md](references/asset-pipeline-guide.md)
