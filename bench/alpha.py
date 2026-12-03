"""Verify alpha hit tests on a non-active Windows desktop. Pass the path to Godot .NET."""
import ctypes as c
from ctypes import wintypes as w
import subprocess, sys, uuid, shutil, tempfile
from pathlib import Path
repo=Path(__file__).resolve().parent.parent

from private_desktop import u,k,Startup,Process
from run import stage
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/"candidate"
    stage(repo,root,False,desktop=True)
    shutil.copy(repo/"bench/alpha_replay.gd",root/"alpha_replay.gd")
    scene=(root/"addons/pass_through_manager/Examples/testScene_alpha_animation.tscn").read_text().replace("res://addons/pass_through_manager/Examples/alpha_animation.gd","res://alpha_replay.gd")
    (root/"alpha_test.tscn").write_text(scene)
    name="PT-render-"+uuid.uuid4().hex
    handle=u.CreateDesktopW(name,None,None,0,0x1ff,None)
    if not handle: raise c.WinError()
    try:
        proc=Process()
        startup=Startup(size=c.sizeof(Startup),desktop=name)
        log=root/"render.log"
        args=[sys.argv[1],"--path",str(root),"--log-file",str(log),"res://alpha_test.tscn"]
        cmd=c.create_unicode_buffer(subprocess.list2cmdline(args))
        if not k.CreateProcessW(None,cmd,None,None,False,0x08000000,None,None,c.byref(startup),c.byref(proc)): raise c.WinError()
        try:
            if k.WaitForSingleObject(w.HANDLE(proc.process),30000)!=0:
                k.TerminateProcess(w.HANDLE(proc.process),2)
                k.WaitForSingleObject(w.HANDLE(proc.process),5000)
            code=w.DWORD()
            k.GetExitCodeProcess(w.HANDLE(proc.process),c.byref(code))
            output=log.read_text(encoding="utf8") if log.exists() else "missing render log"
            print(output)
            if code.value or "0 failures" not in output or "ERROR:" in output: raise SystemExit(1)
        finally:
            k.CloseHandle(w.HANDLE(proc.process))
            k.CloseHandle(w.HANDLE(proc.thread))
    finally: u.CloseDesktop(handle)
