---
name: game-mechanics-deep-re
description: >-
  Full-chain code-and-asset reverse engineering workflow for dissecting game bosses,
  enemies, combat feel, skills, hitboxes, projectile physics, AI state machines, and
  stat/damage formulas down to frame-accurate numbers. Use whenever the user asks to
  analyze, dissect, or reverse-engineer a game (Steam/PC/Unity/Unreal/native), study
  boss skills and AI logic, extract combat formulas, or clone game feel into a prototype.
  触发词：研究这款游戏、逆向分析游戏、拆解BOSS技能、分析BOSS的AI逻辑、战斗手感拆解、数值公式逆向、
  深度拆解游戏机制、全技能分析、/game-mechanics-deep-re。
---

# 游戏机制全链路代码级深度逆向工作流（Game Mechanics Deep RE）

本技能强制执行**六层全链路穿透标准**，杜绝“只看 AI 外壳、只做几行泛泛总结”的浅层报告。每拆解一个 Boss、敌人或战斗系统，必须把**决策逻辑 → 动作帧表 → 判定体/投射物物理 → 伤害公式 → 难度质变 → 原始字节/汇编核验**全部打通，做到可直接用于攻略实战与引擎 1:1 复刻的精度。

## 安全与合规红线

1. **严格只读隔离**：绝不修改 Steam / 原版游戏安装目录，先将目标可执行文件复制至独立研究工作区只读分析。
2. **严守边界**：不绕过 DRM / 加密保护，不重新分发原版美术贴图、3D 模型或音频素材；仅输出分析文档、结构化数据表与原创复刻代码。
3. **证据分级标注**：每个核心结论必须附代码地址 / 类方法名 / 资产文件名，无法直接实测验证的推论必须显式标为 `[Inferred]`，严禁编造数字。

---

## 六层全链路穿透流程（严禁跳层）

```
Layer 1 二进制与资源包摸底  --> 识别引擎、纯净原版、解包 VFS、全量反编译 / IL 导出
Layer 2 配置表与静态常量提取 --> 面板表、抗性矩阵、难度表、静态只读查表数组 (DAT_*)
Layer 3 AI 状态机与决策层    --> 全部状态/分支、血线/距离/角度/概率/冷却门槛、反贪刀与熔断
Layer 4 技能时间轴与动画脚本 --> 反汇编动作脚本/Timeline/Montage，精确到 60Hz 前摇/生效/收招帧
Layer 5 判定体与投射物物理层 --> 追进投射物引擎与特效判定文件，拆出速度/加速/追踪窗/拐角/胶囊半径/威力修正
Layer 6 底层汇编核验与产出   --> 核验反编译可疑简化 + 导出完整文档/Mermaid/原型代码与单元测试
```

### Step 1：底层摸底与工具链就绪
- 核对目标目录：区分纯净原版可执行文件与本地化/Mod 钩子 DLL，复制到无重解析点的工作区再交给反编译工具（Native 用 `rea` + Ghidra；Unity 用 dnSpy/ILSpy/Il2CppDumper + UnityPy；Unreal 用 FModel + Ghidra，详见 [references/engine-layer-playbook.md](references/engine-layer-playbook.md)）。
- 解密/索引游戏资源包（VFS），写出可复用的只读解包脚本存入 `scripts/`，并生成完整资源清单。

### Step 2：先建“公共字典”，再批量拆解（规模化关键）
在分析任何具体 Boss / 角色之前，**必须先写自动化脚本把全局公共层结构化落盘**，避免重复人工翻找：
1. **实体面板与抗性全表**（`enemies_full.json` / `boss_catalog.json`）
2. **特效/判定资产全目录**（例如 `.EF2` / Hitbox Asset 的生命周期、碰撞球/胶囊半径、偏移、运动速度、单次/穿透标记，落盘为 `*_hitbox_catalog.json`）
3. **动画/技能脚本批量反汇编与全武器 Moveset 清单**（编写通用字节码/资产反汇编脚本，把所有目标 Boss/角色的动作帧表一键导出为带时间戳、音效名、判定参数注释的文本 `*_aso_dumps/`；**针对多武器动作游戏，必须额外生成全量 `weapon_moveset_inventory.json`，按每把独立武器模组枚举其全套普攻/派生/蓄力/切刃/绝技/处决蒙太奇及 3D 兵器挂点，严禁抽样省略**）

### Step 3：逐对象执行六层穿透（严禁停在 Layer 3！）
分析任何 Boss 或战斗系统时，遇到以下节点**必须继续往下追**：
- **看到 AI 触发了某个 `AnimID` / `Montage` / `SkillID`** → 立刻打开 Layer 4 反汇编帧表，逐帧列出前摇、预警特效帧、出招帧、收招帧与总时长。
- **看到动作脚本调用了 `SpawnProjectile` / `CreateHitbox` / `SpawnEffect`** → 立刻追踪到 Layer 5 的统一投射物更新函数与判定资产文件，提取：
  - 生成数量、相对坐标/角度/扇面分布；
  - 初速 `v0`、加速度 `a`、重力 `g`、速度衰减与分段变速节点；
  - 追踪逻辑（追踪起止帧、追踪间隔、单次最大拐角、3D 追踪还是锁水平面 `Y` 轴！）；
  - 碰撞体形态（球/胶囊/多胶囊阵列）、半径/高度、生命周期、穿透还是命中即消；
  - 精确伤害参数（进入主伤害公式的 `powerBonus` / 倍率、击退等级、异常状态概率）。
- **看到反编译伪代码出现可疑表达式**（如 `ROUND(hp/maxHp)`、`switch` 缺分支、静态查表 `DAT_0055xxxx`、多级嵌套难度倍率）→ **强制核对原始二进制字节 / 汇编 / IL**，绝不盲信伪代码！

### Step 4：多 Boss / 多模块并行拆解与交叉验收
当目标数量 ≥ 4（如全 Boss 图鉴、全武器/技能库）：
1. 按章节/模块将对象均分为每组 **2–4 个对象**，并行派发子 Agent 各自独立读取对应反编译代码、静态查表与已落盘的动作/判定字典，按统一模板撰稿。
2. 禁止把超长内容硬塞进单一大文档导致摘要化——采用**总览索引文档 + `docs/bosses/`（或分卷专题目录）**组织，确保每个实体都能写满完整细节。
3. **最终验收清单**（缺一不可）：
   - [ ] 所有 Boss/实体均有独立章节，无被一句话带过的“简略条目”；
   - [ ] 代码中实际调用到的**每一个**攻击动画/状态/投射物均已拆解，未调用废案单独注明；
   - [ ] 所有静态数组（冷却表、角度表、防御锥角表、抗性表）均已从原始二进制/数据表读出真值；
   - [ ] 每个状态机配有语法合规的 Mermaid 图（含括号或特殊符号的节点标签一律加双引号，禁用 HTML 标签）；
   - [ ] 每招均给出**直接从代码逻辑推导出的玩家实战破解要点**（例如“算法锁 Y 轴故跳跃必躲”“挨满 N 下熔断故禁轻刮”）；
   - [ ] 若同步做引擎原型复刻，必须附可运行的自动化单元测试锁死所有逆向公式。

---

## 参考模板与引擎手册（按需查阅）

- Boss / 敌人单篇完整拆解标准模板：[references/boss-dissection-template.md](references/boss-dissection-template.md)
- 多引擎（Native C++/DX、Unity Mono/IL2CPP、Unreal、脚本虚拟机）六层工具映射指南：[references/engine-layer-playbook.md](references/engine-layer-playbook.md)


## 与 GameAnatomy-Studio 策划工作台的衔接约定

- 当与 game-anatomy-orchestrator 联动执行整游拆解时，本技能产出的代码级报告、反编译公式、原始查表与复刻蓝图**默认归档至目标游戏导出包的 _ai_engineering_vault/ 目录**，严禁将十六进制地址、寄存器或伪代码直接泄漏至策划展示层（designer_data/ / markdown_book/）。
