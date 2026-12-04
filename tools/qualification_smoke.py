"""Installed-package acceptance smoke, from outside the repository."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import numpy as np

def cli(cwd,*args):
    p=subprocess.run([sys.executable,"-m","aetherfluid",*args,"--json"],cwd=cwd,check=True,capture_output=True,text=True,encoding="utf-8")
    return json.loads(p.stdout)

def main():
    out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
    from aetherfluid import experiment,run,open_run,frame
    from aetherfluid.storage import sha_file
    import aetherfluid
    assert "site-packages" in str(Path(aetherfluid.__file__).resolve())
    assert not any(x.startswith("PySide6") for x in sys.modules)
    with tempfile.TemporaryDirectory(prefix="AetherFluid qualification ") as tmp:
        cwd=Path(tmp)/"δοκιμή 流体";cwd.mkdir()
        doctor=cli(cwd,"doctor");assert doctor["desktop"] and doctor["ffmpeg"] and doctor["ffprobe"]
        cli(cwd,"init","--experiment","taylor-green","--nx","16","--duration",".1","--sample-period",".05","--output","project.afluid")
        cli(cwd,"validate","project.afluid")
        cli(cwd,"run","project.afluid","--output","run")
        cli(cwd,"inspect","run")
        ref=cli(cwd,"compare","run","--reference","taylor-green")
        sdk=run(experiment("taylor-green",nx=16,duration_s=.1,sample_period_s=.05),output=cwd/"sdk")
        result=open_run(cwd/"run");assert result.project.sha256==sdk.project.sha256
        for key in ("u","v","pressure"):
            np.testing.assert_array_equal(frame(result,-1,key).data,frame(sdk,-1,key).data)
        artifacts={}
        for kind,name in (("png","field.png"),("svg","field.svg"),("mp4","film.mp4"),("scientific","exchange")):
            start=time.perf_counter()
            cli(cwd,"export","run","--kind",kind,"--output",str(out/name),"--width","640","--height","360","--fps","10")
            p=out/name;assert p.exists()
            artifacts[kind]={"elapsed_seconds":time.perf_counter()-start}
            if p.is_file():artifacts[kind].update(bytes=p.stat().st_size,sha256=sha_file(p))
        cli(cwd,"sweep","project.afluid","--param","fluid.nu_m2_s","--values",".01,.02","--output","sweep")
        cli(cwd,"resume","run/checkpoints/latest.json","--output","resume")
        from PySide6.QtWidgets import QApplication
        from aetherfluid.studio import create_window
        app=QApplication.instance() or QApplication([])
        window=create_window();window.set_project(result.project);window.attach(result)
        for width,height in ((1280,720),(1920,1080)):
            window.resize(width,height);window.show();app.processEvents();window.canvas.draw()
            shot=out/f"studio-{width}x{height}.png"
            assert window.grab().save(str(shot))
        window.close()
        (out/"smoke.json").write_text(json.dumps({"doctor":doctor,"reference":ref,"sdk_cli_equal":True,"exports":artifacts,"revision":os.environ.get("AETHERFLUID_GIT_REVISION") or os.environ.get("GITHUB_SHA")},indent=2),encoding="utf-8")

if __name__=="__main__":main()
