# M8「美术风格与 3D/2D 动作资产工作台」统一中间层规范

无论拆解什么引擎的游戏（Falcom Yeti、Unity、Unreal、Godot、索尼自研），所有提取出的美术与动作资产**必须转换成统一的 Web 标准格式**放入 `exports/<game>/media/`，前端工作台零改动直接渲染。

## 1. 统一媒体目录布局

```text
exports/<game>/media/
├── portraits/          # 角色立绘、头像、表情差分 (PNG/WebP)
├── icons/              # 道具、装备、技能图标 (PNG)
├── ui/                 # HUD、菜单、框体、字标 (PNG)
├── screenshots/        # 实机画风截图、场景构图参考 (PNG/JPG)
├── vfx/                # 特效序列图/贴图参考 (PNG/GIF/WebM)
├── models_3d/          # 全部 3D 角色 / Boss / 建筑 / 地形标准 glTF 2.0 (.glb)
├── sprites_2d/         # 全部 2D 角色/怪物剥离序列帧 (<char_id>/<anim_id>/f000.png ...)
├── audio/              # 可选本地 BGM/SFX 试听文件 (OGG/MP3/WAV)
└── clips/              # 实机技能录屏挂载槽位 (<combatant_id>_<skill_id>.mp4 / .webm / .gif)
```

## 2. 动作审查工作台强制要求与「零盲猜」质检铁律

- **严禁盲猜动作名与朝向（硬红线）**：
  - 绝不可凭原始编号（如 `0/1/2/3`）拍脑袋命名动作，也不得错用城镇/过场精灵替代战斗动作包！
  - 每个角色的 2D/3D 动作名称必须**对照原版动作脚本、状态机调用表或骨骼动画元数据实证核对**；
  - 导出完成后必须**视觉抽检关键动作帧与朝向（确认正面朝向镜头、攻击动作确为出招而非跳跃）**，核实「画面动作 = 中文标签 = 朝向标签」100% 匹配，且禁止截断主角与核心 Boss 的完整招式列表。
- **统一角色工作台优先级**：
  - M8 首屏须将**主角置顶为第 1 位**，支持按「主角 / 核心伙伴 / Boss / 3D 场景与机关」筛选，自动按所选对象切换 2D 逐帧工作台（动作下拉 + 独立方向罗盘）或 Three.js 3D 视口，并支持从 M5 技能卡一键跳转直达对应真实动作播放。
- **3D 游戏 / 3D 角色、Boss、动物/变身形态与实景地形**：
  - 统一导出为自包含二进制 **`.glb`（glTF 2.0）**（内嵌贴图、网格、骨骼/节点层次与 `animations[]` 轨道）；导出后必须数学自检蒙皮绑定误差与关键帧坐标系，避免爆模；
  - **多武器/多流派全量 Moveset 分包与手持兵器挂载铁律（严禁抽样混装与空手挥舞）**：
    - 凡是主角拥有多种独立武器模组/战灰流派的 3D 动作游戏（如《影之刃零》25+ 主兵器、《艾尔登法环》30+ 武器大类、《仁王》《黑神话》等），**严禁把几十把武器的动作抽样 15~20 条揉进单个“全武器包”**！
    - 必须先程序化扫描武器配置表、能力目录或动作蒙太奇表，产出标准清单 `_ai_engineering_vault/datasets/weapon_moveset_inventory.json`（含 `expected_movesets[]` 与 `min_coverage_ratio: 0.90`），供 `validate_export.py` 自动强校验；
    - 严格执行 **「1 套独立武器模组 = 1 个独立 3D `.glb`（`category: "weapon_moveset"`）」**，收录该武器 100% 实证核心招式（轻击连段、重击、衍生、蓄力、闪避/冲刺斩、切武器派生、绝技、处决）；
    - **强制挂载真实 3D 武器网格**：导出器必须读取该武器的 3D 静态/骨骼网格（单持挂右手 `weapon_r`，双持同时挂 `weapon_r` + `weapon_l`），绑定到对应武器驱动骨，并在 M8 条目设置 `weapon_mesh_attached: true`——**严禁主角空手比划刀剑动作**；
    - **强制共享单套 Skin + 静止骨/面部表情骨裁剪**：多部件 `SkinParts` 合体必须合并到同一份 `Skin`（杜绝 4 部件复制 4 份 1,100 根骨骼膨胀成 4,500+ 骨骼），并在烘焙动画曲线时裁剪不参与战斗形变的面部微表情骨与全帧静止辅骨，将单个含 15~35 条完整动作的武器 `.glb` 压缩至 **3~9 MB**，兼顾全量覆盖与浏览器秒开流畅度；
    - **全对象全量零截断 × 分类纯动画流式包 (`animation_packs`) 铁律**：
      - 严禁只按武器切分而遗漏主角基础动作（待机、行走、奔跑、冲刺、启停转向、跳跃滞空、闪避翻滚、轻功攀爬、八向受击、死亡、处决、全部副武器/影武），也严禁对 Boss / 精英 / 敌兵 / NPC 仅抽样 5~10 条敷衍交差！
      - 对多阶段 Boss（如一阶段与二阶段变身态），必须核查其 `AnimMontage` / `Ability` / `AnimBP` 是否**跨目录复用了基础形态的移动、待机或受击动作**，并在导出时通过同源骨骼名映射完整归档；伴生召唤物（如巨龙、分身、独立机关）须单列 3D 模型导出。
      - 为兼顾**全游戏数千至上万条动作 100% 零截断覆盖**与浏览器秒开流畅度，单实体动作超过 30 条时统一采用 **「1 份轻量化基础网格 GLB（默认首包必须精选待机/行走/奔跑/冲刺/跳跃/爬梯/闪避/弹反等最常用基础动作，严禁放一堆受击充数）+ 若干分类纯动画包 (`media/models_3d/animpacks/*.glb`，含 `clip_names[]` 支持前端跨包全局搜索直达)」**，前端按需流式加载并自动支持分类包切换与跨包关键词搜索。
    - **主角全部换装皮肤 × UE5 外袍布料渲染件 × 100% 实机级外观还原铁律（防镂空 / 真人脸 / 真发色 / 影棚 IBL）**：
      - 必须核查外观/时装表（如 `DT_PBZAppearanceTable` / `DT_Skin` / `DT_Costume`），将主角全部可解锁正式皮肤套装逐套导出为独立 3D 模型并共享主角全部流式动画包；每套皮肤必须补全官方表中的**全部组件**（内衬素体 + Chaos Cloth `*_render` 外袍/长裙/披风 + **围巾护领 `Scarf`** + 头部 + **眉毛睫毛片 `BrowLashCard`** + 头发 + 发饰），并自动过滤无材质绑定或绑定 `/Engine/EngineMaterials/WorldGridMaterial` 的 `*_sim` 纯物理模拟代理片，以及 WebGL 中易发灰遮挡眼球的 `EyeOcclusion`/`LacrimalFluid` 辅助阴影壳；
      - **严禁衣物镂空（零破洞红线）**：解析 UE5 Material Layers（`MAI_Cloth` / `MAI_Skin` / `MAI_Equipment_Mask`）时，必须屏蔽 `/Engine/`、`Placeholder*`、`Plane002AlphaMap`、`MaterialIcon_*` 等父模板占位遮罩贴图；凡实体衣物/甲片/皮肤子材质未显式绑定专用非占位 Alpha 时，**强制导出为 `AlphaMode.OPAQUE`**，彻底根除继承父模板占位图导致裤子/衣摆镂空 50% 的恶性失真；
      - **人脸 2:1 双状态合并图自动裁切 + 写实皮肤/眼球还原**：遇到 `HeadMerged` / `HealthPercentage` 类的 2:1 横向双状态脸图（左健康/右重伤），必须对 BaseColor 与 Normal 同步裁取左半 `[0..W/2]` 健康高清单脸，杜绝两张脸挤成畸形脸；对无 `ARM` 的皮肤材质使用自然皮肤粗糙度（`~0.46`）或同目录 `*_Head_*_ARM`，严禁回退 `0.92` 干灰蜡像；对 `MA_EyeRefractive` 眼球材质自动将 `IrisBaseColor` 按 `IrisUVRadius` 合成于 `ScleraBaseColor` 中心（粗糙度 `~0.08`）；
      - **发丝/眉毛/睫毛真实 Alpha、增密补偿与 `RootColor/TipColor` 染发**：优先采用 `Alpha(NoVT)`，遇到占位 `Hair/alpha` 时自动按同目录同前缀匹配 1:1 UV 对齐的 `*_Alpha` / `*_Alpha_NonVT`，并对发丝 Alpha 施加幂次增密补偿（如 `alpha^0.48` + `alphaCutoff≈0.22`）替代 UE5 `DensityOffsetPower` + Dithered TAA 防止 WebGL 下发丝被裁稀变秃，再依据 `RootColor` / `TipColor`（线性转 sRGB）对灰度发片贴图着色，杜绝乌黑长发发白发灰；
      - **部位加权 LOD 保底（绝不把人脸和头发砍成 LOD4 糊模）**：主角与核心人物导出时按部位加权分配预算（头部保底 LOD1/LOD2 `38K–50K` 面、头发保底 LOD2/LOD3 `26K–42K` 面、外袍/围巾/眉睫保持全量 `LOD0`），并与 M8 前端内置纯离线 **Studio PMREM IBL 环境反射 + ACESFilmic 色调映射 + 一键面部特写与光照预设** 配合，完成后必须视觉截图肉眼核验「零镂空、人脸还原、发色自然、布料与金属有 PBR 光泽」。
    - 同时专项排查并导出主角通用移动/轻功/弹反包、副武器/影之武装动作包，以及全部动物化形与可操控变身形态，并将全量原始动作清单落盘至 `_ai_engineering_vault/datasets/`。
  - **真实 FPS 校准与二进制时长核验（严防 2× 慢动作）**：使用 `adapters/common/blender_ueformat_pro.py` 读取每条 `.ueanim` 元数据的真实 `frames_per_second`（24/30/60/120fps）并统一归一化到 60fps 基准轴；导出后**必跑** `adapters/common/glb_fps_audit.py <export_dir>/media/models_3d` 校验每条轨道的二进制真实秒数，杜绝 60fps 动画按 30fps 导出导致播放速度慢一半的畸变；
  - 除 Boss 本体外，还应尽量导出具代表性的**标志性城镇/城堡/Boss 战舞台 3D 地形模型**供策划审查空间尺度与动线；
  - 工作台 Three.js 视口保证支持：**角色/地形切换、动作轨道关键词实时过滤与切换、播放/暂停、进度条逐帧拖动、0.25×/0.5×/1×/1.5×/2× 调速、360° 轨道旋转缩放、线框切换**。
- **2D 游戏 / 2D 精灵角色（如《伊苏》人形角色、《空/零/碧之轨迹》角色）**：
  - 必须把原始精灵包/图集**剥离为单帧透明 PNG 序列**，按角色与动作分组写入 `sprites_2d/`，**默认首选正面朝向（facing camera）**作为缩略图与首帧预览；
  - 在 `characters_2d[]` 中登记每条动作的 `fps`、`direction`、`frames[{url, duration_ticks, tag}]`，标签须使用纯策划中文（不含底层脚本后缀）；
  - 工作台 Canvas 播放器保证支持：**角色切换、动作切换、方向罗盘切换、播放/暂停、上一帧/下一帧步进、FPS 倍速、背景网格切换**。
- **特效（VFX）预制体深度拆解与 3D 实时刀光预览台**：
  - 不可仅满足于导出若干静态粒子贴图截图！对于 UE5（Niagara + DBC + MaterialInstance）或 Unity（VFX Graph / Shuriken Prefab），应优先使用 `adapters/unreal_template/extract_ue5_vfx_prefabs.py` 递归拆解核心技能与刀光特效的四层结构：**发射器与渲染器树（Ribbon 刀光丝带 / Mesh 3D 弧面网格 / Sprite Flipbook 序列帧 / Decal 法阵）→ 材质混合模式/HDR 颜色/UV 滚动与噪波参数 → 3D 特效网格（`.glb`）与全部贴图通道（`.png`）**；
  - 为每套核心特效在 `<export_dir>/vfx_prefabs/<vfx_id>/` 生成自包含可复用包（含 `prefab_recipe.json`、`meshes/*.glb`、`textures/*.png`、`source_json/*.json` 与 `复用指南_UE5与Unity.md`），并输出标准汇总索引 `<export_dir>/vfx_prefabs/vfx_studio_catalog.json`；
  - 只要导出包内存在 `vfx_prefabs/vfx_studio_catalog.json`，M8 工作台会自动亮出「打开 3D 实时特效与刀光预制体预览台 ↗」按钮，直连框架内置通用的 `/vfx_studio.html?game=<game_id>` 实时 WebGL 着色器预览台；同时可将最具代表性的 3D 刀光/冲击波/闪电 `.glb` 网格以 `category: "vfx"` 直接挂入 M8 主工作台。
- **实机录屏挂载（M5 联动）**：
  - 每个技能卡自带标准化 `video_clip_url` 槽位；未放录屏时，工作台自动渲染可播放的「前摇→预警→生效→收招」动态帧时间轴，绝不留空窗。
  - 若用户录了一整段 Boss 战长视频，可用 `exporters/slice_gameplay_clips.py` 配合 `ffmpeg` 按时间戳表一键切分到 `media/clips/`。
