"""Native installed Qt workload and actual 1080p demonstration; no simulated timings."""
import csv
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import numpy as np
from aetherfluid import experiment,Project,run,export
from aetherfluid.exports import Timeline,export_probe
from aetherfluid.viz import View
from aetherfluid.storage import write_json,sha_file

def main():
    out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QTimer
    from aetherfluid.studio import create_window
    from aetherfluid.capabilities import binary
    from PIL import Image
    app=QApplication.instance() or QApplication([])
    win=create_window()
    try:
        with tempfile.TemporaryDirectory(prefix="AetherFluid desktop qualification ") as tmp:
            root=Path(tmp);win.run_dir=root/"worker"
            results={};captures=[]
            for name in ("vortex-dye","cavity","closed-dye"):
                result=run(experiment(name,nx=128 if name=="vortex-dye" else 48,duration_s=.6,sample_period_s=.025),output=root/name)
                results[name]=result;win.set_project(result.project);win.attach(result)
                win.vector.setChecked(name!="closed-dye")
                for w,h in ((1280,720),(1920,1080)):
                    win.resize(w,h);win.show();app.processEvents();win.canvas.draw()
                    from PySide6.QtGui import QFontMetrics
                    shot=out/f"{name}-{w}x{h}.png";pix=win.grab();assert pix.save(str(shot))
                    with Image.open(shot) as im:actual=im.size
                    record={"file":shot.name,"requested":[w,h],"actual_pixels":list(actual),
                            "window_logical":[win.width(),win.height()],"minimum_hint":[win.minimumSizeHint().width(),win.minimumSizeHint().height()],
                            "device_pixel_ratio":pix.devicePixelRatio(),"font":app.font().family(),"font_has_latin":QFontMetrics(app.font()).inFont("A")}
                    captures.append(record);write_json(out/"capture-geometry.json",captures)
                    assert actual==(w,h),record
                    assert record["font_has_latin"],record
            stored=results["vortex-dye"]
            win.set_project(stored.project);win.attach(stored);win.vector.setChecked(True);app.processEvents();win.canvas.draw()
            g=stored.project.grid
            win.on_probe(SimpleNamespace(inaxes=win.axes,xdata=g.lx_m*.35,ydata=g.ly_m*.4))
            export_probe(stored,out/"probe.csv",win.field.currentText(),g.lx_m*.35,g.ly_m*.4)
            # A real concurrent CPU worker with an intentionally small admitted dt.
            d=experiment("vortex-dye",nx=128,duration_s=1,sample_period_s=.25).to_dict()
            d["solver"]["timestep"]["max_dt_s"]=.00002
            win.set_project(Project.from_dict(d));win.start_run();win.follow_live=False
            worker=win.worker;assert worker is not None
            try:
                delays=[];batches=[]
                def batch(n):
                    samples=[];last=time.perf_counter();start=last
                    for i in range(n):
                        if not worker.isRunning():raise RuntimeError("concurrent workload ended early")
                        due=last+.033
                        while time.perf_counter()<due:
                            app.processEvents();time.sleep(.001)
                        now=time.perf_counter();samples.append(max(0,now-due)*1000)
                        win.seek.setValue((i+1)%len(stored.times));app.processEvents()
                        last=now
                    return {"elapsed_s":time.perf_counter()-start,"frames":n,"timer_delays_ms":samples}
                for _ in range(3):batch(5)
                for _ in range(10):
                    b=batch(20);batches.append(b);delays.extend(b["timer_delays_ms"])
                fps=sum(b["frames"] for b in batches)/sum(b["elapsed_s"] for b in batches)
                p95=float(np.quantile(delays,.95))
                w4={"frames_per_second":fps,"timer_p95_ms":p95,"target_met":fps>=20 and p95<100,
                    "batches":batches,"warmups":3,"worker_active":True,"note":"Offscreen Qt raster event-loop scheduling, not monitor presentation FPS."}
            finally:
                win.cancel_run();assert worker.wait(15000);app.processEvents()
            start=time.perf_counter()
            film=export(stored,kind="mp4",path=out/"demo.mp4",view=View("vorticity","diverging",vectors=True),timeline=Timeline("30",hold_s=2.4),width=1920,height=1080)
            elapsed=time.perf_counter()-start
            meta=json.loads(film.with_suffix(".mp4.json").read_text())
            ff=json.loads(subprocess.check_output([binary("ffprobe"),"-v","error","-count_frames","-select_streams","v:0","-show_streams","-of","json",str(film)],timeout=120))["streams"][0]
            assert ff["width"]==1920 and ff["height"]==1080 and int(ff["nb_read_frames"])==90
            assert meta["ffprobe"]["avg_frame_rate"]=="30/1"
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"benchmarks"))
            from run import rss
            peak,method=rss()
            write_json(out/"workloads.json",{"revision":os.environ.get("AETHERFLUID_GIT_REVISION"),"platform":platform.platform(),"python":sys.version,"cpu":platform.processor(),"logical_cores":os.cpu_count(),
                "W4":w4,"W5":{"elapsed_s":elapsed,"bytes":film.stat().st_size,"sha256":sha_file(film),"codec":ff["codec_name"],"decoded_frames":int(ff["nb_read_frames"]),"peak_rss_bytes":peak,"rss_method":method,"note":"Single end-to-end demo; cumulative process peak includes prior UI workload, excludes FFmpeg child RSS."}})
    finally:win.close();app.processEvents()

if __name__=="__main__":main()
