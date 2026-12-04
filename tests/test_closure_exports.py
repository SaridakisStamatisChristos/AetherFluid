"""Independent decoded-video and scientific-bundle acceptance."""
import json
import shutil
import subprocess
import numpy as np
import pytest
from aetherfluid import experiment,run,frame,open_exchange,export
from aetherfluid.exports import Timeline,timeline_plan
from aetherfluid.viz import View,scene,range_for
from aetherfluid.capabilities import binary

@pytest.mark.skipif(not(binary("ffmpeg") and binary("ffprobe")),reason="local encoder absent")
def test_decoded_frames_match_scientific_states(tmp_path):
    r=run(experiment("translation",nx=24,duration_s=.3,sample_period_s=.1),output=tmp_path/"run")
    view=View("dye","viridis");timeline=Timeline("30",hold_s=2.7)
    _,plan=timeline_plan(r,timeline)
    assert plan==timeline_plan(r,timeline)[1] and len(plan)==90
    w,h=1920,1080
    path=export(r,kind="mp4",path=tmp_path/"film.mp4",view=view,timeline=timeline,width=w,height=h)
    meta=json.loads(path.with_suffix(".mp4.json").read_text())
    assert meta["frames"]==plan
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    limits=range_for(r,view)
    sample=[0,3,8,89]
    # One decode process, only the four selected output frames in memory.
    filt="+".join(f"eq(n\\,{i})" for i in sample)
    raw=subprocess.check_output([binary("ffmpeg"),"-v","error","-i",str(path),"-vf","select="+filt,"-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","-threads","1","pipe:1"],timeout=120)
    images=np.frombuffer(raw,dtype=np.uint8).reshape(len(sample),h,w,3)
    for n,i in enumerate(sample):
        fig,_=scene(r,plan[i]["source_index"],view,limits);fig.set_size_inches(w/100,h/100);fig.set_dpi(100)
        canvas=FigureCanvasAgg(fig);canvas.draw();expected=np.asarray(canvas.buffer_rgba())[:,:,:3]
        delta=abs(images[n].astype(np.int16)-expected.astype(np.int16))
        assert delta.mean()<8 and np.quantile(delta,.95)<30

def test_exchange_all_fields_independent_mass_divergence(tmp_path):
    r=run(experiment("vortex-dye",nx=16,duration_s=.03,sample_period_s=.015),output=tmp_path/"run")
    other=open_exchange(export(r,kind="scientific",path=tmp_path/"exchange"))
    g=r.project.grid
    for i in range(len(r.times)):
        for k in r.manifest["frames"][i]["fields"]:
            a=frame(r,i,k);b=frame(other,i,k)
            assert (a.location,a.unit,a.time_s)==(b.location,b.unit,b.time_s)
            np.testing.assert_array_equal(a.data,b.data)
        u=frame(other,i,"u").data;v=frame(other,i,"v").data
        div=(u[:,1:]-u[:,:-1])/g.dx+(v[1:,:]-v[:-1,:])/g.dy
        np.testing.assert_allclose(div,frame(other,i,"divergence").data,atol=1e-10,rtol=0)
        assert abs(frame(other,i,"dye").data.sum()*g.dx*g.dy-frame(r,0,"dye").data.sum()*g.dx*g.dy)<=1e-10

def test_probe_csv_and_export_cancellation(tmp_path):
    import csv
    from aetherfluid.exports import export_probe
    from aetherfluid.errors import Cancelled
    r=run(experiment("translation",nx=8,duration_s=.03,sample_period_s=.015),output=tmp_path/"run")
    p=export_probe(r,tmp_path/"probe.csv","dye",.2,.3)
    with p.open(newline="") as f:rows=list(csv.DictReader(f))
    assert len(rows)==len(r.times)
    for i,row in enumerate(rows):
        assert float(row["value"])==frame(r,i,"dye").data[2,1]
        assert float(row["time_s"])==r.times[i]
    if binary("ffmpeg") and binary("ffprobe"):
        seen=[]
        with pytest.raises(Cancelled):
            export(r,kind="mp4",path=tmp_path/"cancel.mp4",view=View("dye","viridis"),timeline=Timeline("30",hold_s=1),width=320,height=180,cancel=lambda:bool(seen),on_progress=lambda n,total:seen.append(n))
        assert seen==[1] and not list(tmp_path.glob("*.mp4")) and not list(tmp_path.glob("*.mp4.json"))

def test_chocolatey_codec_shim_resolution(tmp_path):
    from aetherfluid.capabilities import direct_chocolatey_binary
    root=tmp_path/"Chocolatey";shim=root/"bin"/"ffmpeg.exe"
    shim.parent.mkdir(parents=True);shim.touch()
    real=root/"lib"/"ffmpeg"/"tools"/"ffmpeg-9.1"/"bin"/"ffmpeg.exe"
    real.parent.mkdir(parents=True);real.touch()
    assert direct_chocolatey_binary(shim,"ffmpeg")==str(real.resolve())
    assert direct_chocolatey_binary(real,"ffmpeg")==str(real)
