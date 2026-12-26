# GameAnatomy-Studio

> **跨品类、纯策划向、全链路的游戏解剖与竞品拆解框架**（面向《伊苏》《英雄传说 / 轨迹》《战神》等 ARPG / 群像 JRPG / 3A 动作冒险游戏）

## 三层彻底解耦架构

| 层级 | 定位 | 存储位置 | 版权与迁移属性 |
|---|---|---|---|
| **1. REA（外部底座）** | 二进制/IL/脚本文档底层的只读静态取证（MCP / CLI） | 每台电脑独立安装 | 第三方开源逆向基础设施 |
| **2. GameAnatomy-Studio（本仓库）** | 10 大跨品类策划 Schema + REA 联动 Skill 套件 + 离线 Web 策划工作台引擎 + 零代码校验与 Markdown 导出器 + 引擎资产适配脚手架 | 独立 GitHub 仓库 | **100% 零版权素材、零个人路径、跨电脑即克隆即用** |
| **3. 游戏导出包（`exports/<game>/`）** | 某款具体游戏的纯策划结构化数据、本地只读提取的立绘/3D `.glb`/2D 序列帧、零代码 Markdown 精编全书、以及隐藏的 `_ai_engineering_vault/` 工程与复刻仓 | 存放于本仓库外的任意磁盘路径 | 严格本地个人学习研究，绝不进入框架 Git 仓 |

## 10 大标准策划模块（跨品类锁定 · 全互动渲染）

- **M0 · 总览与「可抄 vs 时代陷阱」鉴戒录**：核心定位、MDA 体验漏斗、现代独立游戏「必抄护城河 / 择优改良 / 时代陷阱」可筛选鉴戒表
- **M1 · 剧情与叙事圣经**：全景可缩放带头像人物关系大图谱（支持阵营聚类与阶段演变滑块）、英雄之旅/五幕/多章回剧作主轴 × 玩家情绪起伏曲线 × BGM 联动、节拍卡片内直连原声台词、主支线一键剥离、角色多表情差分弧光卡、万级分片全量台词检索
- **M2 · 游戏流程与世界推进**：耗时占比色带 + 城镇/地图/NPC/关键事件触发链 + 城镇动态换血演进
- **M3 · 关卡空间与探索心流**：交互式轴辐枢纽 SVG 世界拓扑图、能力与钥匙锁闭环矩阵、房间/宝箱/存档点节拍与心流设计
- **M4 · 核心循环与 3C 操作手感**：微/中/宏三层循环 + 角色/操作/镜头黄金参数 + 手感微妙精要（按需直连隐藏工程实证）
- **M5 · 技能与战斗设计百科**：自适应即时动作 / 回合 AT / 混合指令三范式，含多角色/Boss 全技能名、设计意图、秒/帧节奏、可播帧时间轴、实机录屏拖放位与一键跳转 M8 播放真实动作
- **M6 · 数值与经济节奏**：全流程推进时长压迫表、交互式 Lv1–60 多曲线成长图、通俗数值机制拆解、经济双轨投放回收与防逃课设计
- **M7 · 外围系统与 UI/UX 信息架构**：外围养成闭环全解 + 战斗 HUD 屏幕布局蓝图 SVG + 视听微反馈（Juice）
- **M8 · 美术风格与统一 2D/3D 动作与特效工作台**：画风色板/技法/架构总结 + 全资产画廊 + **主角置顶的 2D/3D 统一动作播放器**（2D 招式+方向罗盘逐帧审查 / Three.js 离线 3D `.glb` 60fps 校准骨骼动画、动作轨道实时关键词检索与 M5 技能一键跳播）+ **框架原生 3D 实时特效预制体与刀光 Shader 预览台（`vfx_studio.html`）**（自动识别导出包 `vfx_prefabs/vfx_studio_catalog.json`，以自定义 GLSL 着色器实时渲染 3D 刀光弧面、动态挥砍丝带、Flipbook 序列帧、材质参数与 UE5/Unity 引擎复用指南）
- **M9 · 音频声景与情绪同步**：原声 BGM 情绪切点表（支持 HTTP 206 流式试听与无缝循环点标注、一键跳转 M1 剧情幕）+ 多层 SFX 战斗预警架构

## 内置通用工具与引擎适配脚手架（`adapters/`）

- **`adapters/common/blender_ueformat_pro.py`**：通用 UEFormat (`.uemodel` + `.ueanim`) → Web `.glb` 专业级无头转换器——内置 **真实 FPS 元数据读取与 60fps 时间轴归一化**（根治 60fps 动画慢放 2 倍问题）、多部件模块化披挂辅骨权重自动重映射、Root Motion XY 钳制、UV/材质保留安全减面、3D 特效透明发光网格导出模式与包围盒自动居中 QA 渲染
- **`adapters/common/glb_fps_audit.py`**：零依赖二进制 `.glb` 动画轨道真实播放时长审计脚本，防止帧率畸变回退
- **`adapters/unreal_template/extract_ue5_vfx_prefabs.py`**：通用 UE5 Niagara 特效预制体递归提取器——自动穿透 `NiagaraSystem (NG_/NS_) → MaterialInstance (MI_) → 3D 特效网格 (SM_) + 贴图/序列帧 (T_)`，为每套特效打包自包含可复用目录（含 UE5/Unity 复刻手册）并生成 `vfx_studio_catalog.json` 直接点亮工作台内置 3D 实时特效预览台
- **`adapters/ue5_wol2/`**：可复用 Unreal Engine 5.4 策划解剖适配器（已同步升级 60fps 真实帧率校准，支持 `CUE4Parse + ACL + Blender UEFormat` 骨骼蒙皮与多段 P1/P2/P3 招式无缝拼接、多材质贴图合成与 10 模块零代码组装，零版权资产与零个人路径）

## 版权与开源声明

本仓库仅包含通用数据结构 Schema、工作台代码、导出/校验工具、Agent Skill 规范及格式解析适配脚本，**不包含任何受版权保护的游戏原始二进制、美术贴图、3D 模型、音频文件或官方完整剧本台词**。所有通过本地合法正版客户端提取的媒体与导出包必须存放于本仓库外部目录（已通过 `.gitignore` 强制隔离），仅限个人学习研究使用。

## 双层物理隔离协议（策划净土红线）

- **策划展示层（`designer_data/` + Web 工作台 + `markdown_book/`）**：**严禁出现**内存地址、寄存器、二进制偏移或伪代码；时间统一用策划友好的「秒 + 帧」，公式用通俗中文语义表达。
- **隐藏工程与 AI 复刻仓（`_ai_engineering_vault/`）**：完整保留 REA 证据链、反编译摘要、底层数值表与战斗复刻架构；平时完全隐身，仅当策划点击工作台右上角默认关闭的「工程透视模式」或让 AI 复刻 Unity/Unreal 原型时按需读取。

## 新电脑 3 步快速启用

```powershell
# 1. 克隆框架仓（无需 Node 构建，仅需 Python 3.10+）
git clone https://github.com/cipher-wb/GameAnatomy-Studio.git
cd GameAnatomy-Studio

# 2. 一键安装模块化 Skill 套件至 ~/.agents/skills/（配合本机已安装的 REA 使用）
.\install_skills.ps1

# 3. 启动离线策划工作台（支持单游戏或挂载整个外部 exports 库切换多款游戏）
python workbench/server/serve.py --library "D:\path\to\exports" --open
```

## 常用维护命令

```powershell
# 初始化新游戏外部导出骨架
python exporters/create_game_export.py --out "D:\exports\trails_in_the_sky" --id trails_in_the_sky --title "英雄传说：空之轨迹FC" --paradigm turn_based_at

# 校验 10 模块 Schema 与「零代码净土」红线
python exporters/validate_export.py "D:\exports\ys_oath_in_felghana"

# 从 JSON 一键生成零代码策划精编版 Markdown 全书
python exporters/render_markdown_book.py "D:\exports\ys_oath_in_felghana"
```
