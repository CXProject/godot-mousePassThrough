# PassthroughManager 2.0 · Godot 原生窗口鼠标穿透

同一场景可以有多个透明原生窗口。每个窗口独立决定哪些位置接收鼠标，并在热区按下后保持接收，直到松开或失焦。插件基于 Godot .NET 4.6.1。

## 安装与单窗用法

1. 将 `addons/pass_through_manager` 复制到项目并编译 C# 项目。
2. 在项目设置的全局单例中添加 `PassthroughManager.cs`，命名为 `PassthroughManager`。
3. 开启窗口与视口透明，允许每像素透明。示例采用 Compatibility 渲染器。

```gdscript
func _ready() -> void:
	PassthroughManager.BindWindow(get_window(), 0)
	PassthroughManager.RegisterClickArea($GrabHandle)

func move_handle(position_in_parent: Vector2) -> void:
	$GrabHandle.position = position_in_parent
	PassthroughManager.UpdateClickArea($GrabHandle)
```

可注册 Control、Polygon2D、CollisionPolygon2D 和 CollisionShape2D。手动修改区域几何或节点、祖先的变换后，调用 `UpdateClickArea` 刷新单个区域，或用 `UpdateAllClickArea` 批量刷新。相机和 CanvasLayer 的变换在查询时读取。隐藏的节点会跳过命中，节点离树时自动注销。显式注销可用 `UnregisterClickArea`。四个按类型注册的原有入口继续可用。

## 运行示例

在 Godot .NET 编辑器中构建项目，打开下列场景并按 **F6**。观察真正的桌面穿透或多个原生窗口时，请关闭编辑器的嵌入游戏窗口选项，使用独立游戏窗口。

| 场景 | 可以尝试的操作 |
| --- | --- |
| [基础拖拽](addons/pass_through_manager/Examples/testScene.tscn) | 左键抓住图标多边形并拖动，观察轮廓随图标移动。 |
| [相机与 CanvasLayer](addons/pass_through_manager/Examples/testScene_with_cam.tscn) | 在图标上滚轮缩放、按住右键平移。比较世界中的图标与画布层中的图标。 |
| [Control 热区](addons/pass_through_manager/Examples/testScene_with_controlitem.tscn) | 点击按钮、移入或移出色块，查看矩形热区和颜色反馈。 |
| [多边形与胶囊](addons/pass_through_manager/Examples/testScene_shapes.tscn) | 点击蓝色凹多边形或胶囊，两者旋转 15°。脚本展示几何变化后的刷新方式。 |
| [两个独立交互窗](addons/pass_through_manager/Examples/testScene_two_windows.tscn) | 在部分重叠的 A、B 窗口点击热区，只有收到点击的窗口旋转图形。关闭 B 后 A 可继续交互。 |
| [显示窗与交互窗配对](addons/pass_through_manager/Examples/paired_windows.tscn) | 点击琥珀色表面切换颜色，表面外由显示窗穿透。 |

### 在自己的场景显示可点击区域

在目标窗口下新建一个 **CanvasLayer**，将 **Layer** 设为 100（或高于自己的 UI 层），再添加 **Node2D**，挂上 [test_pass_through_editor.cs](addons/pass_through_manager/Examples/test_pass_through_editor.cs)。运行场景即可看到这个窗口已注册的区域。Control 和多边形显示轮廓，CollisionShape2D 使用其形状资源绘制。默认绿色，鼠标命中时变成金色。颜色可在 Inspector 中调整，隐藏该 Node2D 即可关闭显示。该脚本仅负责绘图；注册、更新仍由业务脚本负责。

## 多窗用法

子窗需设置 `force_native = true`。让窗口进入场景树后调用 `BindWindow(window, mode)`，成功时返回 true。区域按照自身所在的 Window 注册。各窗口共用每步一次的桌面光标采样。

| mode | 行为 |
| --- | --- |
| 0 · Hotspots | 在可用热区或本窗口拖动期间接收鼠标 |
| 1 · AlwaysThrough | 整窗穿透，包括可见装饰 |
| 2 · WindowBounds | 系统按窗口有效输入表面分发，透明像素遵循系统规则 |

再次绑定可切换模式。`UnbindWindow(window)` 会清除该窗口的区域及拖动状态，并恢复后端接管的样式位。关闭窗口会自动解绑。迁移原有单窗口代码时可继续传入相机、四叉树深度和容量参数。`keepExistingAreas = false` 清除所指窗口的注册区域。

配对示例中的显示窗负责装饰，交互窗使用可见的琥珀色表面接收鼠标。宿主通过 transient 关系、屏幕、位置、大小和内容缩放维持配对；点击交互表面会改变颜色。见 [paired_windows.tscn](addons/pass_through_manager/Examples/paired_windows.tscn)。

## 诊断与平台

`HasClickAreaAtPoint(point)` 接受主窗口的 Viewport 坐标。其他窗口使用 `HasWindowClickAreaAtPoint(window, point)`。原先通过 `manager.QuadTree.GetHitItem` 调试的调用方应迁移到上述接口。原有 `QuadTreeUpdate` 信号表示注册区域已更新，调试示例按注册几何绘制整个热区，并高亮鼠标命中处。`ForceClickable` 反映主窗口正在保持的拖动。

`BackendCapability` 在 Windows 桌面返回 `win32-layered`。每个绑定单独保存并恢复 WS_EX_LAYERED 和 WS_EX_TRANSPARENT。X11、macOS 返回 `godot-polygon-unverified`，使用 Godot 的窗口输入多边形；其他显示后端（包括 headless）返回 `unsupported`。

基准场景、原始数据和复测方式见 [验收报告](bench/REPORT.md)。

## 更新日志

### v2.0.0

从 **1.1.2** 升级时，优先检查直接访问四叉树、使用自定义后端、传世界坐标做命中查询，以及用 C# 命名参数注册热区的代码。

#### 破坏性更新：已移除的 API

| 1.1.2 中的 API | 2.0.0 迁移方式 |
| --- | --- |
| `PassthroughManager.QuadTree`、`QuadTree`、`QuadTreeNode`、`IQuadTreeItem` | 注册和维护改用 `RegisterClickArea`、`UpdateClickArea`、`UnregisterClickArea`。只需判断某点是否命中时，用 `HasWindowClickAreaAtPoint(window, point)`。原来依赖 `GetHitItem` 的返回对象、`GetHitItems` 的列表或 `QueryByRect` 的矩形查询的调用方，需要自行维护对象集合；2.0 的公开点查询只返回 `bool`。 |
| `ControlItem`、`PolygonItemBase`、`Polygon2DItem`、`CollisionPloygon2DItem`（旧版拼写）、`CollisionShape2DItem` | 将对应的 Godot 节点直接传给 `RegisterClickArea(node)`。自定义 `IQuadTreeItem` 实现需改用受支持的节点几何。 |
| `Win32APIBridge`、`WindowHandler`，包括旧的句柄注册、强制或过滤样式、`RefreshStyle` 方法 | 穿透控制改用 `BindWindow(window, mode)` 和 `UnbindWindow(window)`。若宿主还管理其他 Win32 样式位，这部分由宿主负责。 |
| 示例脚本 `test_pass_through_editor.RefreshQuadTreeDraw()` | 删除旧信号连接与手动刷新调用。保留场景中的调试节点即可，可见时会逐帧绘制当前窗口的热区。 |

#### 破坏性更新：接口和调用方式变化

- **自定义后端**：`IPassthroughProvider` 现在继承 `IDisposable`，移除了 `Window` 属性和 `Initialize(Window)`。实现方在构造时接收窗口，提供 `SetClickthrough(bool through)`，并在 `Dispose()` 释放绑定。
- **内置后端**：`WindowsPassthroughProvider` 和 `DefaultPassthroughProvider` 现为 `sealed`，已移除无参构造、公开的 `Window` 属性和 `Initialize(Window)`。直接构造时分别使用 `new WindowsPassthroughProvider(window)`（Windows 构建）和 `new DefaultPassthroughProvider(window, supported)`。原先继承它们的类型需改为实现接口。
- **C# 命名参数**：四个注册方法的参数统一命名为 `node`。旧代码中的 `RegisterControlClickArea(ctrl: …)`、`RegisterPolygon2DClickArea(poly: …)`、`RegisterCollisionPolygon2DClickArea(poly: …)`、`RegisterCollisionShape2DClickArea(shape: …)` 改用 `node:` 或位置参数。`SetClickthrough(clickthrough: true)` 同理改为 `SetClickthrough(true)`。

#### 保留的兼容 API 与行为变化

| API | 升级时需要注意 |
| --- | --- |
| `Initialize(window, camera, maxDepth, maxItemCount, keepExistingAreas)` | 签名保留。**已废弃的调优参数** `maxDepth`、`maxItemCount` 仍可传入，但不再生效。`keepExistingAreas = false` 只清除指定窗口的区域。新代码建议使用 `BindWindow`。 |
| `Camera`、`SetMainCamera(camera)`、`Initialize` 的 `camera` 参数 | 作为兼容入口保留，仅保存相机引用。命中跟随目标 Viewport 和 CanvasLayer 的实际变换。 |
| `HasClickAreaAtPoint(pos)` | **坐标语义变化**：传主窗口的 Viewport 坐标。过去为世界区域传世界坐标的代码需要转换。例如检测鼠标时用 `window.get_mouse_position()`；指定子窗时用 `HasWindowClickAreaAtPoint(window, point)`。 |
| `RegisterClickArea` 及四个按类型注册入口 | 节点需已入树且直属的 Viewport 为可绑定的原生 Window。可在节点的 `_ready()` 中注册。离树时自动注销，重新入树后需要重新注册；重复注册会刷新已有几何。 |
| `QuadTreeUpdate`、`ForceClickable` | 旧信号名保留，表示注册区域发生更新。旧的树结构已移除。`ForceClickable` 现在反映通过 `Initialize` 指定的主窗口是否持有拖拽。 |

新增 `BindWindow`、`UnbindWindow`、`InputMode`、`HasWindowClickAreaAtPoint` 和 `BackendCapability`。使用例见上方的「运行示例」与「多窗用法」。

### v1.1.2

- 优化 Windows 鼠标穿透。仅在实际窗口样式与目标样式不同时写入，减少每帧重复调用 `SetWindowLong` 的开销。Godot 修改置顶等窗口标志后，插件仍会按需恢复穿透样式。
- 示例项目默认限制为 60 FPS，减少透明窗口的渲染开销。宿主项目可在自己的项目设置中选择帧率上限。

### v1.1.1

**新增 Control 点击区域支持**

- 新增 `ControlItem`，使用 `Control.GetGlobalRect()` 获取全局矩形范围，支持 `Button`、`ColorRect` 等 `Control` 派生节点的鼠标穿透命中检测
- 新增 `RegisterControlClickArea(Control ctrl)`，用于注册 UI 点击区域
- 新增统一入口 `RegisterClickArea(CanvasItem root)`，可自动识别并注册 `Control`、`Polygon2D`、`CollisionPolygon2D` 和 `CollisionShape2D`
- `UpdateClickArea` 与 `UnregisterClickArea` 的参数类型扩展为 `CanvasItem`，Control 节点也可使用相同的更新和注销流程
- 新增 `HasClickAreaAtPoint(Vector2 pos)`，便于测试和调试已注册区域的命中结果
- 完善 `testScene_with_controlitem.tscn` 示例：按钮点击与鼠标进入色块时会交替换色，并在启动时自动验证 Control 点击区域

### v1.1.0

**fix bug: CollisionShape2DItem memory leak**
- 修复 `CollisionShape2DItem.IsHit()` 方法中的内存泄漏：原实现每次命中检测都通过 `new CircleShape2D` 创建临时点形状对象，高频调用下导致持续分配和 GC 压力
- **优化方案**：将点形状对象提升为类级别 `readonly` 字段 `_point_shape`，在实例化时创建一次并复用，避免重复分配

**fix bug: Camera 属性安全性**
- 修复 `Camera` 公共属性的安全性问题：将内部存储字段改为私有 `_camera`，getter 添加 `GodotObject.IsInstanceValid()` 校验，防止访问已释放的相机节点导致异常

**架构重构：世界空间四叉树 + 相机查询过滤**
- 将四叉树从与相机绑定的视口空间改为独立的世界空间构建，相机仅作为每帧查询过滤器
- 新增 `QueryByRect(Rect2)` 方法，支持按矩形范围批量查询候选区域
- 命中检测改为两阶段流程：先通过相机视口矩形裁剪筛选候选区域，再对候选执行精确的点命中测试
- 移除 `RebuildData` 中对相机位置/缩放的依赖，`SetMainCamera` 不再触发四叉树重建

**四叉树动态扩缩容**
- **延迟初始化**：根节点在首次 Insert 时才按物体范围创建，避免预设大范围浪费深度层
- **动态扩展（ExpandRootToFit）**：物体超出根节点范围时自动向上包裹新父节点，保证至少 2 倍大小以容纳旧子树；若偏移导致无法放入任何象限则兜底重插入所有物品
- **智能收缩（ShrinkRoot）**：所有内容集中在单个子象限时提升为新根；若根节点持有跨象限物品则阻止收缩，防止数据丢失
- 收缩逻辑已集成到 `UnregisterClickArea`、`UpdateClickArea`、`UpdateAllClickArea`

**CanvasLayer 支持**
- 新增双路径存储架构，同时支持屏幕空间物品和世界空间物品：
  - `FollowViewport = false` 的 CanvasLayer 节点归入屏幕空间列表，使用视口坐标命中检测
  - `FollowViewport = true` 的 CanvasLayer 节点归入世界四叉树，使用世界坐标命中检测
- 新增 `CheckCanvasLayer` 方法，自动检测节点所属 CanvasLayer 类型并分类存储
- 命中检测改为两阶段流程：先遍历屏幕空间物品（优先级更高），再通过四叉树查询世界空间物品
- 注册 `FollowViewportScale != 1.0` 的物品时输出警告日志，提示点击检测可能不准确
- `IQuadTreeItem` 接口新增 `RootNode` 属性，支持从物品侧向上查找父级 CanvasLayer

**API 变化**
- **`SetMainCamera` 签名简化**: 移除 `keepExistingAreas` 参数，仅保留 `Camera2D camera` 参数

---

## 参考

[Godot Clickthrough Addon](https://github.com/Darnoman/Godot-Clickthrough-Addon)
