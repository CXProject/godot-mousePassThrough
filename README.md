# PassthroughManager 2.2 · Godot 原生窗口鼠标穿透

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

可注册 Control、Polygon2D、CollisionPolygon2D、CollisionShape2D，以及按透明像素命中的 Sprite2D 和 AnimatedSprite2D。手动修改区域几何或节点、祖先的变换后，调用 `UpdateClickArea` 刷新单个区域，或用 `UpdateAllClickArea` 批量刷新。相机和 CanvasLayer 的变换在查询时读取。普通热点随节点隐藏而停用，节点离树时自动注销。显式注销可用 `UnregisterClickArea`。四个按类型注册的原有入口继续可用。

### 只用几何做热点

把专用的 `Polygon2D`、`CollisionPolygon2D` 或 `CollisionShape2D` 隐藏，再用 `RegisterGeometryClickArea` 注册。节点停止绘制，热点仍按几何命中。节点自身可以隐藏，上层隐藏和碰撞节点的 `Disabled` 状态仍会停用热点。要恢复普通注册规则，先注销再调用 `RegisterClickArea`。

GDScript

```gdscript
func _ready() -> void:
	$ClickPolygon.hide()
	PassthroughManager.RegisterGeometryClickArea($ClickPolygon)
```

C#

```csharp
var polygon = GetNode<Polygon2D>("ClickPolygon");
polygon.Hide();
PassthroughManager.Instance.RegisterGeometryClickArea(polygon);
```

## 运行示例

在 Godot .NET 编辑器中构建项目，打开下列场景并按 **F6**。观察真正的桌面穿透或多个原生窗口时，请关闭编辑器的嵌入游戏窗口选项，使用独立游戏窗口。

| 场景 | 可以尝试的操作 |
| --- | --- |
| [基础拖拽](addons/pass_through_manager/Examples/testScene.tscn) | 左键抓住图标多边形并拖动，观察轮廓随图标移动。 |
| [相机与 CanvasLayer](addons/pass_through_manager/Examples/testScene_with_cam.tscn) | 在图标上滚轮缩放、按住右键平移。比较世界中的图标与画布层中的图标。 |
| [Control 热区](addons/pass_through_manager/Examples/testScene_with_controlitem.tscn) | 点击按钮、移入或移出色块，查看矩形热区和颜色反馈。 |
| [可见与隐藏的几何热点](addons/pass_through_manager/Examples/testScene_shapes.tscn) | 上排绘制多边形和胶囊，下排是隐藏的纯几何热点。点击任一热点会旋转所在排的形状。关闭 `DebugLayer/ClickAreas` 可对比两排的显示和命中行为。 |
| [透明图片、帧动画与骨骼变形](addons/pass_through_manager/Examples/testScene_alpha_animation.tscn) | 蓝色图片包含透明孔洞，右侧金色网格由双骨骼驱动，绿色多边形由 AnimationPlayer 改写顶点。点击有色部分暂停或继续动画。 |
| [两个独立交互窗](addons/pass_through_manager/Examples/testScene_two_windows.tscn) | 在部分重叠的 A、B 窗口点击热区，只有收到点击的窗口旋转图形。关闭 B 后 A 可继续交互。 |
| [整窗交互锁](addons/pass_through_manager/Examples/window_input_locks.tscn) | 同时开启 A、B 两把锁，点击测试区。关闭 A 后计数仍会增加，关闭 B 后测试区的点击穿透。 |
| [显示窗与交互窗配对](addons/pass_through_manager/Examples/paired_windows.tscn) | 点击琥珀色表面切换颜色，表面外由显示窗穿透。 |

### 在自己的场景显示可点击区域

在目标窗口下新建一个 **CanvasLayer**，将 **Layer** 设为 100（或高于自己的 UI 层），再添加 **Node2D**，挂上 [test_pass_through_editor.cs](addons/pass_through_manager/Examples/test_pass_through_editor.cs)。运行场景即可看到这个窗口已注册的区域。Control 和多边形显示轮廓，CollisionShape2D 使用其形状资源绘制。默认绿色，鼠标命中时变成金色。颜色可在 Inspector 中调整，隐藏该 Node2D 即可关闭显示。该脚本仅负责绘图；注册、更新仍由业务脚本负责。

## 透明像素、骨骼和变形动画

**静态图片和逐帧动画**直接注册显示节点。鼠标对应的源像素 Alpha 大于 0 时命中，透明孔洞可以穿透。支持精灵的居中、偏移、翻转、帧表和图集。切帧与节点变换会在查询时读取。已有 `TextureRect` 按 `Control` 的矩形规则处理。

```gdscript
PassthroughManager.RegisterClickArea($Sprite2D)
PassthroughManager.RegisterClickArea($AnimatedSprite2D)
```

**按节点关闭逐像素判定。** 注册后调用 `PassthroughManager.SetSpritePixelHitTest($Sprite2D, false)`，当前帧矩形内的透明孔洞也会命中，矩形外仍可穿透。传 `true` 可立即恢复逐像素判定。两种模式都跟随当前帧的尺寸、位置和旋转；隐藏或完全淡出的节点均跳过。矩形模式跳过像素读取，调试层显示矩形轮廓。该方法也适用于 `AnimatedSprite2D`，成功时返回 `true`。示例根节点在 Inspector 中分别提供 **Image Pixel Hit Test** 和 **Flipbook Pixel Hit Test** 两个开关。

**骨骼蒙皮、顶点变形或着色器改变透明度**时，将角色绘制到开启 `transparent_bg` 的 `SubViewport` 中，用外层 `Sprite2D` 显示它。设置视口尺寸以覆盖角色所有姿势，角色变形、遮罩和材质放在视口内。注册外层精灵即可按最近完成渲染的合成画面判定。其他已注册区域若覆盖透明孔洞，该位置仍可命中。

```gdscript
# Character 内包含 Skeleton2D、带权重的 Polygon2D、AnimationPlayer 等。
$Character.transparent_bg = true
$Rendered.texture = $Character.get_texture()
PassthroughManager.RegisterClickArea($Rendered)
```

普通纹理缓存 CPU 图像，收到资源变化通知后重新读取。对 `ViewportTexture`，只有查询落入纹理范围才需要读回；同一纹理在同一渲染帧共享一次读回结果。GPU 读回会产生同步成本，宜将视口限定在角色需要的范围。实时精灵热区与自定义热区独立于静态网格分桶，查询成本随这类区域数量增长。

**自定义 C# 判定**可在自己的 `CanvasItem` 派生类上实现 [IPassthroughHitArea](addons/pass_through_manager/ClickableItems/IPassthroughHitArea.cs)，再调用同一个 `RegisterClickArea(node)`。用 `GetLocalClickBounds()` 返回涵盖整个热区的局部矩形，用 `ContainsLocalClickPoint(Vector2 point)` 判定矩形内的点。自定义实现优先于内置节点类型。调试脚本显示该自定义区域的包围框。

## 多窗用法

子窗需设置 `force_native = true`。让窗口进入场景树后调用 `BindWindow(window, mode)`，成功时返回 true。区域按照自身所在的 Window 注册。各窗口共用每步一次的桌面光标采样。

| mode | 行为 |
| --- | --- |
| 0 · Hotspots | 命中可用热区、正在拖动或持有整窗交互锁时接收鼠标 |
| 1 · AlwaysThrough | 整窗穿透，包括可见装饰 |
| 2 · WindowBounds | 系统按窗口有效输入表面分发，透明像素遵循系统规则 |

再次绑定可切换模式。`UnbindWindow(window)` 会清除该窗口的区域、拖动状态和交互锁，并恢复后端接管的样式位。关闭窗口会自动解绑。迁移原有单窗口代码时可继续传入相机、四叉树深度和容量参数。`keepExistingAreas = false` 清除所指窗口的注册区域。

配对示例中的显示窗负责装饰，交互窗使用可见的琥珀色表面接收鼠标。宿主通过 transient 关系、屏幕、位置、大小和内容缩放维持配对；点击交互表面会改变颜色。见 [paired_windows.tscn](addons/pass_through_manager/Examples/paired_windows.tscn)。

### 整窗交互锁

在已绑定的 `Hotspots` 窗口中，业务节点可以临时让整个窗口接收鼠标。每个持有者只释放自己的锁，同一持有者重复申请只计一次。最后一把锁释放后，窗口立即按当前拖拽和热点重新决定是否穿透。可用 `HasWindowForceClickableLock(window)` 查询当前是否存在业务锁。

GDScript

```gdscript
func set_interaction_open(is_open: bool) -> void:
	PassthroughManager.SetWindowForceClickable(get_window(), self, is_open)
```

C#

```csharp
PassthroughManager.Instance.SetWindowForceClickable(GetWindow(), this, isOpen);
```

持有者离树会自动释放自己的锁。窗口失焦或暂时隐藏会结束拖拽，仍持有的业务锁在重显时继续生效。解绑或切出 `Hotspots` 会清空该窗口的业务锁。

## 工作流程与命中原理

### 从注册热区到系统分发点击

1. **绑定窗口并注册节点。** `BindWindow` 为原生窗口保存输入模式、拖拽状态和平台后端。`RegisterClickArea` 按节点所属窗口和画布收集热区，并缓存局部几何、节点变换的逆矩阵，以及包住该区域的画布坐标矩形。
2. **把桌面光标换算到各窗口。** 在每次 `_Process` 中，需要查询热区的可见窗口共用一次桌面光标采样。先减去窗口在桌面上的位置，再用窗口变换的逆矩阵得到 Viewport 坐标。光标在窗口范围外时直接穿透；在范围内时，再用各画布当前的逆变换得到画布坐标。这样，同一个屏幕位置可以分别对应相机中的世界物体和固定在 CanvasLayer 上的 UI。
3. **决定整个窗口是否接收输入。** 热区模式下，持锁、拖拽或命中任一热点时，后端会将窗口设为可接收。其余位置穿透。`AlwaysThrough` 和 `WindowBounds` 直接按模式设置，跳过热区查询。在 Windows 上，后端按需更新窗口扩展样式，系统随后按窗口叠放顺序和有效输入表面分发实际点击。热区状态按帧更新，光标刚跨过边缘就按下时，系统可能仍使用上一帧的状态。
4. **保持拖拽并清理绑定。** 在热区或业务锁覆盖的窗口内按下鼠标后，起始窗口在拖出热区时继续接收输入。相关按键全部释放或失焦时，恢复按业务锁和位置判定。区域节点离树会自动注销。窗口隐藏时暂停后端，重显时立即重新应用输入模式，解绑时恢复接管的样式位。

### 怎样判断一个点命中了热区

**先筛候选，再检查形状。** 每个画布起初逐个检查注册区域，命中第一个就返回。注册数首次达到 **256** 时，该画布建立 **64 × 64 画布单位**的均匀网格。每个区域按包围盒加入它覆盖的格子。查询时只访问光标所在格子，并在需要时检查单独存放的超大区域。

对候选区域，先用画布坐标包围盒快速排除，再把点变换到节点的局部坐标。可见性按区域注册方式判定，变换不可逆或被禁用的碰撞区域会跳过。例如，光标落在旋转按钮外接矩形的角落时，仍须通过按钮局部矩形的检查才能命中。

| 注册的节点 | 局部坐标中的判断 |
| --- | --- |
| `Control` | 点是否落在从局部原点到控件 `Size` 的矩形内。 |
| `Polygon2D`、`CollisionPolygon2D` | 用 `Geometry2D.IsPointInPolygon` 检查点是否在多边形内；`Polygon2D` 同时计入 `Offset`。 |
| `CollisionShape2D` | 矩形检查局部边界，圆形比较到圆心的距离平方与半径平方；胶囊等其他形状交给 Godot 的 `Shape2D.Collide` 做点碰撞检测。 |

**何时刷新。** 修改节点或祖先的变换、控件尺寸、多边形顶点或碰撞形状后，对受影响的节点调用 `UpdateClickArea(node)`，批量修改可调用 `UpdateAllClickArea()`。刷新会重算几何与包围盒，必要时更新网格归属。仅移动或缩放相机时，下一次查询会读取新的画布变换，无需刷新各个区域。

实现可参阅[窗口与坐标转换](addons/pass_through_manager/PassthroughManager.cs)、[候选区域索引](addons/pass_through_manager/ClickableItems/CanvasAreas.cs)和[局部几何检测](addons/pass_through_manager/ClickableItems/ClickArea.cs)。

## 诊断与平台

`HasClickAreaAtPoint(point)` 接受主窗口的 Viewport 坐标。其他窗口使用 `HasWindowClickAreaAtPoint(window, point)`。原先通过 `manager.QuadTree.GetHitItem` 调试的调用方应迁移到上述接口。原有 `QuadTreeUpdate` 信号表示注册区域已更新，调试示例按注册几何绘制整个热区，并高亮鼠标命中处。`IsMainWindowDragActive` 反映通过 `Initialize` 指定的主窗口是否正因拖拽保持输入。旧 `ForceClickable` 是返回同一状态的弃用别名。

`BackendCapability` 在 Windows 桌面返回 `win32-layered`。每个绑定单独保存并恢复 WS_EX_LAYERED 和 WS_EX_TRANSPARENT。X11、macOS 返回 `godot-polygon-unverified`，使用 Godot 的窗口输入多边形；其他显示后端（包括 headless）返回 `unsupported`。

基准场景、原始数据和复测方式见 [验收报告](bench/REPORT.md)。

## 更新日志

### v2.2.0

- 增加纯几何热点注册，隐藏的多边形和碰撞形状可以继续接收点击。
- 恢复每个窗口的多持有者整窗交互锁。
- 新增 `IsMainWindowDragActive`，从旧 `ForceClickable` 读取拖拽状态的代码可迁移到该属性。

### v2.1.0

新增 `Sprite2D`、`AnimatedSprite2D` 的逐像素热区以及 `IPassthroughHitArea` 自定义判定接口。支持以透明视口的渲染结果跟随骨骼和顶点变形。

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
