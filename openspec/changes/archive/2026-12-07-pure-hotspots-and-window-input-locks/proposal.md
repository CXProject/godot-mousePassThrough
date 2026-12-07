## Why

用多边形或碰撞形状定义热点时，隐藏节点也会停用热点，导致用户需要用零 Alpha 保留几何命中。多窗口重构移除了业务方按持有者强制窗口接收鼠标的能力，当前 `ForceClickable` 属性只反映主窗口的拖拽状态。

## What Changes

- 增加显式的纯热点注册方式。节点可关闭自身绘制，插件仍按其几何判定点击，并可在调试层查看热点。
- 恢复按窗口、按业务持有者控制的整窗交互锁。多个持有者可同时持锁，最后一个锁释放后恢复由当前拖拽和热点决定的行为。
- 新增 `IsMainWindowDragActive` 查询主窗口拖拽状态，保留 `ForceClickable` 作为弃用别名，并提供独立的窗口锁状态查询。
- 实现完成并通过验收后，将插件元数据版本更新至 2.2.0，并补充 README 用法和发布记录。

## Capabilities

### New Capabilities

### Modified Capabilities

- `window-passthrough` 增加纯几何热点和多持有者窗口交互锁，明确可见性、输入模式和生命周期规则。

## Impact

涉及热点注册、命中与调试绘制、每窗口输入决策、示例和 Windows 点击回放。现有单窗 Windows 后端已在 Godot 4.6.1 Compatibility 下验证能接收视口 Alpha 为零处的热点点击，可沿用该窗口架构。
