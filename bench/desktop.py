"""Native click replay. Invoke through private_desktop.py on an unattended Windows seat."""
import argparse
import csv
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import traceback

from run import HERE, stage
from private_desktop import require_unlocked_session, u


from receiver import receiver


def check_desktop(expected):
    if u.GetAsyncKeyState(0x1b) & 0x8000:
        raise InterruptedError("replay canceled with Escape")
    handle = u.OpenInputDesktop(0, False, 1)
    name = c.create_unicode_buffer(256)
    size = w.DWORD()
    try:
        if not handle or not u.GetUserObjectInformationW(w.HANDLE(handle), 2, name, c.sizeof(name), c.byref(size)) or name.value != expected:
            raise RuntimeError("test desktop is no longer active")
    finally:
        if handle:
            u.CloseDesktop(handle)


def wait_for(test, seconds=10):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if test():
            return
        time.sleep(.005)
    raise TimeoutError("test window or command did not become ready")


def replay(a, project, name, topology, block=0):
    prefix = a.out / f"{block+1}-{name}-{topology}"
    app = prefix.with_suffix(".godot-events")
    under = prefix.with_suffix(".desktop-events")
    command = prefix.with_suffix(".command")
    under_process = subprocess.Popen([sys.executable, __file__, "--receiver", under])
    game = None
    serial = 0
    active_seat = a.desktop_name.casefold() == "default"
    held = False
    last_point = None
    original = w.POINT()
    if active_seat:
        u.GetCursorPos(c.byref(original))
        u.WindowFromPoint.argtypes = [w.POINT]
        u.WindowFromPoint.restype = w.HWND

    def check_point(point):
        pid = w.DWORD()
        window = u.WindowFromPoint(w.POINT(*point))
        if window:
            u.GetWindowThreadProcessId(w.HWND(window), c.byref(pid))
        if pid.value not in (under_process.pid, game.pid):
            raise InterruptedError("another application covers the test area")

    def check_cursor():
        current = w.POINT()
        if not u.GetCursorPos(c.byref(current)):
            raise c.WinError()
        if last_point is not None and (current.x,current.y) != last_point:
            raise InterruptedError("operator moved the cursor")

    def lines(path):
        return path.read_text().splitlines() if path.exists() else []

    def send(command_name):
        nonlocal serial
        serial += 1
        pending = command.with_suffix(".pending")
        pending.write_text(f"{serial} {command_name}")
        os.rename(pending, str(command) + "." + str(serial))
        wait_for(lambda: f"ack,{serial}" in lines(app))

    def move(x, y):
        check_desktop(a.desktop_name)
        nonlocal last_point
        point = (origin.x + x - 120, origin.y + y - 120)
        if active_seat:
            check_cursor()
            check_point(point)
        if not u.SetCursorPos(*point):
            raise c.WinError()

        last_point = point

    def button(down):
        nonlocal held
        check_desktop(a.desktop_name)
        if active_seat:
            check_cursor()
            check_point(last_point)
            if down and any(u.GetAsyncKeyState(key) & 0x8000 for key in (1,2,4,16,17,18,91,92)):
                raise InterruptedError("operator is using the keyboard or mouse")
        u.mouse_event(2 if down else 4, 0, 0, 0, 0)
        held = down

    try:
        wait_for(lambda: u.FindWindowW(None, "PT receiver"))
        with prefix.with_suffix(".log").open("w") as log:
            game = subprocess.Popen([a.godot, "--path", project, "res://desktop.tscn"],
                env={**os.environ, "PT_TOPOLOGY": topology, "PT_EVENTS": str(app), "PT_COMMAND": str(command)},
                stdout=log, stderr=subprocess.STDOUT)
        wait_for(lambda: "ready" in lines(app))
        multi = topology == "multi"
        front = "A" if topology == "single" else "B"
        def overlay(tag):
            matches = []
            @c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
            def collect(handle, _):
                title = c.create_unicode_buffer(256)
                u.GetWindowTextW(handle, title, 256)
                if title.value.startswith("PT overlay " + tag) and u.IsWindowVisible(handle):
                    matches.append(handle)
                return True
            u.EnumWindows(collect, 0)
            if len(matches) != 1:
                raise RuntimeError(f"expected one visible {tag} window, found {matches}")
            return matches[0]
        hwnd = overlay(front)
        origin = w.POINT()
        u.ClientToScreen(hwnd, c.byref(origin))
        with prefix.with_suffix(".csv").open("x",newline="") as f:
            writer = csv.writer(f)
            writer.writerow(("round","case","interval_ms","expected","received","lost","extra","correct","down_us","up_us","style_delay_us","pre_release_exstyle","before_press_exstyle","press_x","press_y","window_x","window_y","before_cross_exstyle"))
            def click(r, case, target, expected, delay=.06, drag=False):
                move(370,280)
                time.sleep(.045 + ((r + block*a.repeats)*7 % 17)/1000)
                counts = len(lines(app)), len(lines(under))
                before_cross_style = u.GetWindowLongW(hwnd,-20)
                move(*target)
                crossed = time.perf_counter_ns()
                style_time = None
                deadline = crossed + int(delay*1e9)
                while time.perf_counter_ns() < deadline:
                    if style_time is None and not (u.GetWindowLongW(hwnd,-20) & 0x20):
                        style_time = (time.perf_counter_ns()-crossed)//1000
                    time.sleep(.0005)
                physical = w.POINT()
                if not u.GetCursorPos(c.byref(physical)) or (physical.x,physical.y)!=(origin.x+target[0]-120,origin.y+target[1]-120):
                    raise RuntimeError("cursor moved independently during the scheduled replay")
                current_origin = w.POINT()
                if not u.ClientToScreen(hwnd, c.byref(current_origin)):
                    raise RuntimeError("target window disappeared before button press")
                press_style = u.GetWindowLongW(hwnd,-20)
                down = time.time_ns()//1000
                button(True)
                time.sleep(.025)
                if drag:
                    move(255,170) if multi else move(385,295)
                    time.sleep(.045)
                pre_release_style = u.GetWindowLongW(hwnd,-20)
                up = time.time_ns()//1000
                button(False)
                time.sleep(.045)
                events = [s.split(",") for s in lines(app)[counts[0]:] + lines(under)[counts[1]:]
                          if len(s.split(",")) == 3]
                events.sort(key=lambda e: int(e[2]))
                actual = [e[0]+"/"+e[1] for e in events]
                writer.writerow((r,case,delay*1000,expected," ".join(actual),max(0,2-len(actual)),
                    max(0,len(actual)-2),actual == [expected+"/down",expected+"/up"],down,up,style_time,pre_release_style,press_style,
                    physical.x,physical.y,current_origin.x,current_origin.y,before_cross_style))
                f.flush()
                if not actual and case in ("blank","pair-blank"):
                    require_unlocked_session()
            for r in range(a.repeats):
                if topology == "pair":
                    click(r,"pair-hit",(170,170),"B")
                    click(r,"pair-blank",(375,285),"desktop")
                    send("move")
                    time.sleep(.05)
                    click(r,"pair-moved",(278,202),"B")
                    send("reset")
                    continue
                click(r,"steady",(170,170),front)
                click(r,"blank",(375,285),"desktop")
                click(r,"drag",(170,170),front,drag=True)
                for delay in (0,.004,.016):
                    click(r,"cross",(170,170),front,delay)
                if multi:
                    click(r,"lower",(255,170),"A")
                    send("hide")
                    hwnd = overlay("A")
                    click(r,"hidden",(170,170),"A")
                    send("show")
                    hwnd = overlay("B")
                    click(r,"shown",(170,170),"B")
                    send("close")
                    hwnd = overlay("A")
                    click(r,"closed",(170,170),"A")
                    send("recreate")
                    hwnd = overlay("B")
                    click(r,"rebuilt",(170,170),"B")
                else:
                    send("toggle")
                    click(r,"toggle",(170,170),front)
                    send("toggle")
        send("quit")
    finally:
        if held:
            u.mouse_event(4,0,0,0,0)
        if active_seat and last_point is not None:
            final = w.POINT()
            if u.GetCursorPos(c.byref(final)) and (final.x,final.y)==last_point:
                u.SetCursorPos(original.x,original.y)
        for proc in (game, under_process):
            if proc is not None and proc.poll() is None:
                proc.terminate()
                proc.wait()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--godot", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--desktop-name", required=True)
    p.add_argument("--repeats", type=int, default=100)
    p.add_argument("--pairs",type=int,default=1)
    p.add_argument("--topologies",nargs="+",default=["single","multi","pair"])
    a = p.parse_args()
    a.out = a.out.resolve()
    a.out.mkdir(parents=True, exist_ok=False)
    try:
        require_unlocked_session()
        check_desktop(a.desktop_name)
        with tempfile.TemporaryDirectory() as tmp:
            for name, src in (("baseline", a.baseline), ("candidate", HERE.parent)):
                project = Path(tmp)/name
                stage(src,project,name=="baseline",desktop=True)
            for block in range(a.pairs):
                order=("baseline","candidate") if block%2==0 else ("candidate","baseline")
                for name in order:
                    for topology in a.topologies:
                        if topology!="single" and name=="baseline": continue
                        replay(a,Path(tmp)/name,name,topology,block)
    except Exception:
        (a.out/"error.txt").write_text(traceback.format_exc())
        raise


if __name__ == "__main__":
    u.SetProcessDpiAwarenessContext(c.c_void_p(-4))
    if sys.argv[1] == "--receiver":
        receiver(sys.argv[2])
    else:
        main()
