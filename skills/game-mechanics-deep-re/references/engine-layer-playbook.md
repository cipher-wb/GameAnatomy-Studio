# 多引擎六层逆向工具映射手册

将「六层全链路深度逆向工作流」迁移到不同游戏引擎时，按目标技术栈查表定位每一层的核心入口与工具链。

| 逆向层级 | Native C/C++（自研引擎 / DX / OpenGL） | Unity（Mono / IL2CPP） | Unreal Engine（UE4 / UE5） | 脚本 / 虚拟机 / 独立引擎（Godot / GameMaker / RPG Maker） |
|---|---|---|---|---|
| **Layer 1：二进制与资源包摸底** | `rea` + Ghidra 全量反编译；PE/ELF 节表与 RTTI 恢复虚表；逆向文件打开函数定位 VFS 归档/解压/解密算法 | Mono：ILSpy/dnSpy 直接反编译 `Assembly-CSharp.dll`；IL2CPP：Il2CppDumper + Ghidra；资产用 UnityPy / AssetStudio 提取 | FModel / UnrealPak 解包 `.pak` / `.utoc`；Dumper-7 / UE4SS 导出 SDK 类布局；主二进制交 Ghidra | Godot：GDRE Tools 解包 `.pck` 反编译 GDScript；GameMaker：UndertaleModTool 导出 GML；RPG Maker：直接读 JSON/JS |
| **Layer 2：配置表与静态常量** | 解析自定义 `.DAT`/`.BIN` 与 `.rdata` 静态查表数组（Python `struct` + PE VA→FileOffset 转换） | 读取 `ScriptableObject`、Addressables JSON/CSV、二进制配置资产与 `static readonly` 表 | 解析 `DataTable` / `CurveTable` / `DataAsset` (`.uasset`) | 解析 `data/*.json`、`.tres`/`.tscn` 或内嵌表格常量 |
| **Layer 3：AI 状态机与决策层** | 追踪虚表 `Update` / AI 分发 `switch` 表；标注对象偏移（HP、坐标、状态机变量、冷却、受击计数、难度全局变量） | 搜索 `MonoBehaviour` / `StateMachine` / Behavior Designer / NodeCanvas 类与 `FixedUpdate`/`Update` | 拆解 `UBehaviorTree` / `UBlackboardData`、`AAIController` 与 `BP_*_AI` 蓝图字节码 | 直接阅读角色/Boss 状态机脚本 (`_physics_process` / `Step` 事件) |
| **Layer 4：动作帧表与技能时间轴** | 定位动作脚本虚拟机（如 `.ASO`/`.ANM`/帧事件表），编写 Python 反汇编器输出带帧时间戳的完整指令流 | 提取 `AnimationClip` `AnimationEvent`、Timeline `.playable`、自定义帧数据 SO 或 Animator StateMachine | 解析 `UAnimMontage` / `UAnimSequence` 中的 `AnimNotify` & `AnimNotifyState`（精确到秒/帧的判定窗口） | 读 `AnimationPlayer` Call-Method Track、Sprite 帧事件或自定义技能 JSON |
| **Layer 5：判定体与投射物物理** | 追踪统一投射物管理类与特效/碰撞定义文件（如 `.EF2`），提取球/胶囊半径、速度/加速度、追踪窗、穿透与 `powerBonus` | 检查 `Collider`/`OverlapSphere`/`Physics.Raycast`、投射物 Prefab 组件脚本与伤害回调接口 | 检查 `UProjectileMovementComponent`、Collision Shape 组件、GameplayAbility (GAS) 与 GameplayEffect | 读 Area2D/3D CollisionShape、`move_and_slide` 与子弹脚本物理更新 |
| **Layer 6：原始指令核验与复刻** | 对可疑反编译片段（如浮点截断、x87 FPU 顺序、隐式跳转）直接核对原始 x86/x64 汇编；写 Python/C# 单元测试验证公式 | 核对关键方法的 IL / ARM64/x64 汇编（特别注意 IL2CPP 泛型共享与内联） | 核对 Blueprint VM / C++ 原生覆盖函数中的优先级与 Modifier 叠加顺序 | 核对脚本浮点精度、帧率步长（固定 60Hz vs `delta`）与状态切换时序 |

## 实用经验：识别隐藏细节的 6 个高频检查点

1. **浮点转整型截断**：反编译器常把 `(int)(a / b)` 写成 `ROUND(a / b)`，务必看原始指令是否设置了向零截断（x86 `_ftol` / `cvttss2si`）。
2. **固定帧步长与顿帧隔离**：确认逻辑是 60Hz 固定步长还是 `dt` 驱动；检查受击顿帧是否仅冻结敌人而不冻结主角/镜头。
3. **追踪弹的轴向锁定**：许多 2.5D/3D 动作游戏会在追踪目标坐标时故意覆写 `target.Y = proj.Y`（锁死水平面以允许玩家跳跃躲避）。
4. **反贪刀与熔断计数器**：搜索 Boss 受击函数里对“连续受击次数”、“单轮累计失血占比（如 `>20%`）”、“惩罚窗内命中数”的隐藏计数器。
5. **全局难度与隐藏救济（DDA）**：搜索引用难度全局变量的全部交叉引用，特别留意“死亡次数计数”和“低难度单独减防/改抗性”的隐藏分支。
6. **未调用废案与手填差异**：反汇编完整动作表时，经常能发现 AI 从未调用的废案技能、或同类弹幕中某一发参数手填不一致的彩蛋——一并记录可大幅提升分析可信度。
