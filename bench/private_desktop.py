"""Run a command on a fresh Win32 desktop and restore the current desktop on exit."""
import ctypes as c
from ctypes import wintypes as w
import subprocess
import sys
import uuid

u = c.WinDLL("user32", use_last_error=True)
k = c.WinDLL("kernel32", use_last_error=True)
u.OpenInputDesktop.argtypes = [w.DWORD, w.BOOL, w.DWORD]
u.OpenInputDesktop.restype = w.HANDLE
u.CreateDesktopW.argtypes = [w.LPCWSTR, w.LPVOID, w.LPVOID, w.DWORD, w.DWORD, w.LPVOID]
u.CreateDesktopW.restype = w.HANDLE
u.SwitchDesktop.argtypes = u.CloseDesktop.argtypes = [w.HANDLE]


class Startup(c.Structure):
    _fields_ = [("size", w.DWORD), ("reserved", w.LPWSTR), ("desktop", w.LPWSTR),
                ("title", w.LPWSTR), *[(x, w.DWORD) for x in
                ("x", "y", "cx", "cy", "cols", "rows", "fill", "flags")],
                ("show", w.WORD), ("bytes", w.WORD), ("data", w.LPVOID),
                ("stdin", w.HANDLE), ("stdout", w.HANDLE), ("stderr", w.HANDLE)]


class Process(c.Structure):
    _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]


def run(args):
    name = "PT-" + uuid.uuid4().hex
    original = u.OpenInputDesktop(0, False, 0x100)
    if not original:
        raise c.WinError(c.get_last_error())
    desktop = u.CreateDesktopW(name, None, None, 0, 0x1ff, None)
    if not desktop:
        u.CloseDesktop(original)
        raise c.WinError(c.get_last_error())
    try:
        if not u.SwitchDesktop(desktop):
            raise c.WinError(c.get_last_error())
        s = Startup(size=c.sizeof(Startup), desktop=name)
        proc = Process()
        line = c.create_unicode_buffer(subprocess.list2cmdline([sys.executable, *args, "--desktop-name", name]))
        if not k.CreateProcessW(None, line, None, None, False, 0x08000000, None, None, c.byref(s), c.byref(proc)):
            raise c.WinError(c.get_last_error())
        try:
            k.WaitForSingleObject(w.HANDLE(proc.process), 0xffffffff)
            code = w.DWORD()
            k.GetExitCodeProcess(w.HANDLE(proc.process), c.byref(code))
            return code.value
        finally:
            k.CloseHandle(w.HANDLE(proc.thread))
            k.CloseHandle(w.HANDLE(proc.process))
    finally:
        restored = u.SwitchDesktop(original)
        u.CloseDesktop(desktop)
        u.CloseDesktop(original)
        if not restored:
            raise c.WinError(c.get_last_error())


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
