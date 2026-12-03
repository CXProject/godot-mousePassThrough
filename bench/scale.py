import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from run import HERE, insert, stage

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)/"candidate"
        stage(HERE.parent, project, False)
        shutil.copy(HERE/"WindowReplay.cs.txt", project/"WindowReplay.cs")
        manager = project/"addons/pass_through_manager/PassthroughManager.cs"
        insert(manager, "cursor = DisplayServer.MouseGetPosition();", "WindowReplay.Samples++; cursor = DisplayServer.MouseGetPosition();")
        insert(manager, "var result = Hit(binding, point);", "WindowReplay.Queries[WindowReplay.Ids[binding.Window]]++; var result = Hit(binding, point);")
        insert(project/"replay.tscn", "CoreReplay.cs","WindowReplay.cs")
        subprocess.run(["dotnet","build","-c","ExportRelease","-p:GodotTargetPlatform=windows"], cwd=project,check=True)
        bins=project/".godot/mono/temp/bin"
        shutil.copytree(bins/"ExportRelease",bins/"Debug",dirs_exist_ok=True)
        layouts = [f"{n}-{budget}-{layout}" for n in (1,2,4) for budget in ("total","per") for layout in ("apart","overlap")]
        for layout in [*layouts,"2-pair-overlap"]:
            subprocess.run([args.godot,"--path",project,"res://replay.tscn"],timeout=60,check=True,
                env={**os.environ,"PT_LAYOUT":layout,"PT_OUTPUT":str((args.out/layout).resolve())})
