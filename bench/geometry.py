import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from run import HERE, stage

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--godot",type=Path,required=True)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument("--lifecycle",action="store_true")
    modes.add_argument("--pair-headless",action="store_true")
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        for name,src in (("baseline",a.baseline),("candidate",HERE.parent)):
            if (a.lifecycle or a.pair_headless) and name=="baseline": continue
            project=Path(tmp)/name
            stage(src,project,name=="baseline",desktop=True)
            driver="LifecycleReplay" if a.lifecycle else "GeometryReplay"
            if a.pair_headless: driver="PairReplay"
            shutil.copy(HERE/(driver+".cs.txt"),project/(driver+".cs"))
            scene=project/"replay.tscn"
            scene.write_text(scene.read_text().replace("CoreReplay.cs",driver+".cs"))
            subprocess.run(["dotnet","build","-c","ExportRelease","-p:GodotTargetPlatform=windows"],cwd=project,check=True)
            bins=project/".godot/mono/temp/bin"
            shutil.copytree(bins/"ExportRelease",bins/"Debug",dirs_exist_ok=True)
            subprocess.run([a.godot,*([] if a.lifecycle else ["--headless"]),"--path",project,"res://replay.tscn"],timeout=20,check=True,
                env={**os.environ,"PT_VERSION":name,"PT_OUTPUT":str((a.out/(name+".csv")).resolve())})
