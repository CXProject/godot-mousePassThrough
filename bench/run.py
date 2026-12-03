"""Build an isolated, instrumented Godot project and run the fixed core traces."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
BASE = "ec948d78cf5d217500786b8b0537579057ecf27f"
LOADS = ("small", "dynamic", "dense", "sparse")


def insert(path, old, new):
    source = path.read_text(encoding="utf-8-sig")
    if source.count(old) != 1:
        raise ValueError(f"unexpected instrumentation boundary in {path}: {old}")
    path.write_text(source.replace(old, new), encoding="utf-8")


def stage(src, dest, baseline, desktop=False):
    dest.mkdir()
    shutil.copytree(src / "addons", dest / "addons")
    shutil.copy(src / "TransparentGame.csproj", dest)
    shutil.copy(HERE / "CoreReplay.cs.txt", dest / "CoreReplay.cs")
    project = (src / "project.godot").read_text().replace("uid://cuu7bj6kjmbra", "res://addons/pass_through_manager/PassthroughManager.cs")
    (dest / "project.godot").write_text(project)
    (dest / "replay.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://CoreReplay.cs" id="1"]\n[node name="Replay" type="Node2D"]\nscript = ExtResource("1")\n')
    manager = dest / "addons/pass_through_manager/PassthroughManager.cs"
    clock = "System.Diagnostics.Stopwatch.GetTimestamp()"
    if desktop:
        shutil.copy(HERE / "desktop_scene.gd", dest)
        (dest / "desktop.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://desktop_scene.gd" id="1"]\n[node name="Test" type="Node"]\nscript = ExtResource("1")\n')
    elif baseline:
        insert(manager, "var mouseScreenPos = GetViewport().GetMousePosition();", "var mouseScreenPos = GetViewport().GetMousePosition(); mouseScreenPos = CoreReplay.Cursor;")
        insert(manager, "IQuadTreeItem hitItem = null;", f"CoreReplay.QueryStart = {clock};\n        IQuadTreeItem hitItem = null;")
        insert(manager, "foreach (var item in candidates)", "CoreReplay.Candidates = candidates.Count;\n            foreach (var item in candidates)")
        insert(manager, "_provider.SetClickthrough(hitItem == null);", f"CoreReplay.QueryTicks = {clock} - CoreReplay.QueryStart;\n        CoreReplay.Through = hitItem == null;\n        _provider.SetClickthrough(hitItem == null);")
        bridge = manager.parent / "Utils/Win32APIBridge.cs"
        insert(bridge, "var current = ", "CoreReplay.Reads++;\n        var current = ")
        insert(bridge, "SetWindowLong(handler.point, GwlExStyle, desired);", "{ CoreReplay.Writes++; SetWindowLong(handler.point, GwlExStyle, desired); }")
    else:
        insert(manager, "cursor ??= DisplayServer.MouseGetPosition();", "if (!cursor.HasValue) { cursor = DisplayServer.MouseGetPosition(); cursor = CoreReplay.Desktop; }")
        insert(manager, "return Hit(binding, point);", f"CoreReplay.QueryStart = {clock};\n        var result = Hit(binding, point);\n        CoreReplay.QueryTicks = {clock} - CoreReplay.QueryStart;\n        return result;")
        insert(manager.parent / "ClickableItems/CanvasAreas.cs", "if (area.Contains(point))", "CoreReplay.Candidates++;\n            if (area.Contains(point))")
        insert(manager, "            binding.Provider.SetClickthrough(through);", "            CoreReplay.Through = through;\n            binding.Provider.SetClickthrough(through);")
        bridge = manager.parent / "Providers/WindowsPassthroughProvider.cs"
        insert(bridge, "uint current = ", "CoreReplay.Reads++;\n        uint current = ")
        insert(bridge, "SetWindowLong(handle, ExStyle, desired);", "{ CoreReplay.Writes++; SetWindowLong(handle, ExStyle, desired); }")
    subprocess.run(["dotnet", "build", "-c", "ExportRelease", "-p:GodotTargetPlatform=windows"], cwd=dest, check=True)
    # Editor executable loads the Debug directory when launching loose projects.
    bins = dest / ".godot/mono/temp/bin"
    shutil.copytree(bins / "ExportRelease", bins / "Debug")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--godot", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--baseline-only", action="store_true")
    p.add_argument("--rounds", type=int, default=7)
    p.add_argument("--headless", action="store_true")
    p.add_argument("--samples", type=int, default=5000)
    a = p.parse_args()
    revision = subprocess.check_output(["git", "-C", a.baseline, "rev-parse", "HEAD"], text=True).strip()
    if revision != BASE or subprocess.check_output(["git", "-C", a.baseline, "status", "--porcelain", "--", "addons", "project.godot", "TransparentGame.csproj"]):
        raise ValueError("baseline must contain the unchanged reference sources")
    a.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        builds = {"baseline": a.baseline}
        if not a.baseline_only:
            builds["candidate"] = HERE.parent
        for name, src in builds.items():
            stage(src, Path(tmp) / name, name == "baseline")
        for r in range(1, a.rounds + 1):
            for name in (list(builds) if r % 2 else list(reversed(builds))):
                for load in LOADS:
                    target = (a.out / f"{r}-{name}-{load}.csv").resolve()
                    if target.exists():
                        raise FileExistsError(target)
                    subprocess.run([a.godot, *(["--headless"] if a.headless else []),
                                    "--path", Path(tmp) / name, "--rendering-method", "gl_compatibility",
                                    "res://replay.tscn"], env={**os.environ, "PT_LOAD": load,
                                    "PT_SAMPLES":str(a.samples), "PT_OUTPUT": str(target)}, timeout=100, check=True)
                    if not target.exists():
                        raise RuntimeError(f"missing trace {target}")


if __name__ == "__main__":
    main()
