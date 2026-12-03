#if GODOT_WINDOWS
using Godot;
using System;
using System.Runtime.InteropServices;

public sealed class WindowsPassthroughProvider : IPassthroughProvider
{
    private const int ExStyle = -20;
    private const uint Transparent = 0x20, Layered = 0x80000, Owned = Transparent | Layered;
    private readonly Window window;
    private IntPtr handle;
    private uint original;
    // Property belongs to this HWND lifetime, including when Windows recycles its numeric value.
    private readonly string marker = "GodotPassthrough-" + Guid.NewGuid().ToString("N");

    [DllImport("user32", EntryPoint="GetWindowLongW")] private static extern uint GetWindowLong(IntPtr hwnd, int index);
    [DllImport("user32", EntryPoint="SetWindowLongW")] private static extern int SetWindowLong(IntPtr hwnd, int index, uint value);
    [DllImport("user32", CharSet=CharSet.Unicode)] private static extern bool SetProp(IntPtr hwnd, string name, IntPtr value);
    [DllImport("user32", CharSet=CharSet.Unicode)] private static extern IntPtr GetProp(IntPtr hwnd, string name);
    [DllImport("user32", CharSet=CharSet.Unicode)] private static extern IntPtr RemoveProp(IntPtr hwnd, string name);

    public WindowsPassthroughProvider(Window window) { this.window = window; }

    public void SetClickthrough(bool through)
    {
        var id = window.GetWindowId();
        var next = id < 0 ? IntPtr.Zero : (IntPtr)DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, id);
        if (next != handle || (handle != IntPtr.Zero && GetProp(handle, marker) == IntPtr.Zero)) {
            Dispose();
            if (next == IntPtr.Zero || !SetProp(next, marker, (IntPtr)1)) return;
            handle = next;
            original = GetWindowLong(handle, ExStyle) & Owned;
        }
        if (handle == IntPtr.Zero) return;
        uint current = GetWindowLong(handle, ExStyle);
        uint desired = (current & ~Owned) | Layered | (through ? Transparent : 0);
        if (desired != current) SetWindowLong(handle, ExStyle, desired);
    }

    public void Dispose()
    {
        if (handle != IntPtr.Zero && RemoveProp(handle, marker) != IntPtr.Zero) {
            uint style = GetWindowLong(handle, ExStyle);
            uint restored = (style & ~Owned) | original;
            if (restored != style) SetWindowLong(handle, ExStyle, restored);
        }
        handle = IntPtr.Zero;
    }
}
#endif
