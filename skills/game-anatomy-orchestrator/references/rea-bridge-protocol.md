# REA 外部逆向衔接与 `_ai_engineering_vault/` 沉淀协议

**GameAnatomy-Studio** 不内嵌逆向工具本身，而是通过标准职责分工对接每台电脑独立安装的 **REA（`reverse-engineer-anything`）** 与 **`game-mechanics-deep-re`**。

## 1. 职责分工边界

| 层级 | 负责工具 | 产出物落盘目录 | 对策划可见性 |
|---|---|---|---|
| **底层静态/资产取证** | `reverse-engineer-anything` (REA MCP / CLI) + `adapters/<engine>/` | `exports/<game>/_ai_engineering_vault/rea_evidence/` | 默认隐藏 |
| **代码/公式/战斗复刻深挖** | `game-mechanics-deep-re` | `exports/<game>/_ai_engineering_vault/reports/` & `blueprints/` | 默认隐藏（右上角透视开关按需查看；AI 复刻原型时直接读取） |
| **纯策划拆解与可视化** | `game-anatomy-orchestrator` | `exports/<game>/designer_data/` + `markdown_book/` + `media/` | 策划主视角（100% 零代码净土） |

## 2. 按目标游戏引擎自动路由 REA

1. **原生 C++/DX/Vulkan 游戏（如伊苏 / 战神 PC / 传统老游戏）**：
   - REA 调用 `open_binary`（Ghidra / IDA / Kuna）批量导出函数反编译、RTTI 虚表与静态数据表；
   - 配合只读 VFS 解包脚本读取配置表、台词脚本、3D 模型与 2D 精灵。
2. **Unity 游戏（Mono / IL2CPP）**：
   - Mono：REA `inspect_managed_artifact` / `inventory_managed_features`；
   - IL2CPP：REA `inspect_il2cpp_metadata` 关联 `GameAssembly.dll` 还原类/方法/偏移；
   - 资产层：UnityPy / AssetStudio 只读导出立绘、Sprite 序列帧与 3D 骨骼模型（`.glb`）。
3. **Unreal Engine 游戏（UE4 / UE5）**：
   - 代码层：REA 分析主程序或 SDK 符号；
   - 资产层：FModel / CUE4Parse 只读读取 DataTable、本地化字符串表（`.locres`）、蓝图配置与 SkeletalMesh/AnimSequence（转 `.glb`）。
4. **Electron / JS / 网页或手游 APK**：
   - REA `analyze_javascript_application` 或 `inspect_android_package`。

## 3. `_ai_engineering_vault/` 标准目录结构

```text
exports/<game>/_ai_engineering_vault/
├── vault_index.json           # 符合 engineering_vault.schema.json，供工作台按需透视弹窗渲染
├── rea_evidence/              # REA Evidence Bundle IDs、摘要、反编译映射索引
├── reports/                   # 代码级深度分析报告（如全 Boss 逐帧反汇编、公式机器码核验）
├── datasets/                  # 原始精确配置表 JSON（combat_constants / hitbox_catalog 等）
└── blueprints/                # 面向 Unity / Unreal / Godot 的战斗与核心机制 1:1 复刻架构蓝图
```

## 4. 安全与合规红线

- 绝不修改 Steam / 主机镜像 / 游戏原始安装目录；所有解析均为本地只读分析。
- 绝不绕过 DRM 或反作弊；绝不把 `exports/` 或 `_ai_engineering_vault/` 提交到 `GameAnatomy-Studio` 公开仓库。
