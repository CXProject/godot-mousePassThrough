"""Log the Win32 messages received by the independent underlay process."""
import ctypes as c
from ctypes import wintypes as w
import time

from private_desktop import k, u

Proc = c.WINFUNCTYPE(c.c_ssize_t,w.HWND,w.UINT,w.WPARAM,w.LPARAM)


class WindowClass(c.Structure):
    _fields_ = [("style",w.UINT),("proc",Proc),("class_extra",c.c_int),
                ("window_extra",c.c_int),("instance",w.HANDLE),("icon",w.HANDLE),
                ("cursor",w.HANDLE),("brush",w.HANDLE),("menu",w.LPCWSTR),("name",w.LPCWSTR)]


def receiver(path):
    u.DefWindowProcW.argtypes = [w.HWND,w.UINT,w.WPARAM,w.LPARAM]
    u.DefWindowProcW.restype = c.c_ssize_t
    k.GetModuleHandleW.restype = w.HANDLE
    u.CreateWindowExW.restype = w.HWND
    with open(path,"w",buffering=1) as log:
        @Proc
        def handler(hwnd,msg,wp,lp):
            if msg in (0x201,0x202):
                label = "down" if msg == 0x201 else "up"
                print(f"desktop,{label},{time.time_ns()//1000}",file=log)
                return 0
            return u.DefWindowProcW(hwnd,msg,wp,lp)
        wc = WindowClass(proc=handler,instance=k.GetModuleHandleW(None),brush=6,name="PTReceiverClass")
        if not u.RegisterClassW(c.byref(wc)):
            raise c.WinError()
        hwnd = u.CreateWindowExW(0,wc.name,"PT receiver",0x90000000,0,0,1024,700,None,None,w.HANDLE(wc.instance),None)
        if not hwnd:
            raise c.WinError()
        msg=w.MSG()
        while u.GetMessageW(c.byref(msg),None,0,0)>0:
            u.TranslateMessage(c.byref(msg))
            u.DispatchMessageW(c.byref(msg))
