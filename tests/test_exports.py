import json
import shutil
import xml.etree.ElementTree as ET
import numpy as np
import pytest
from aetherfluid import experiment,run,frame,open_run
from aetherfluid.exports import export,Timeline,timeline_plan
from aetherfluid.viz import View,trajectory,probe

def test_png_svg_bundle(tmp_path):
    r=run(experiment("translation",nx=8,duration_s=.03,sample_period_s=.015),output=tmp_path/"run")
    view=View("dye","viridis",vectors=True)
    png=export(r,kind="png",path=tmp_path/"a.png",view=view,width=640,height=480)
    from matplotlib.image import imread
    assert imread(png).shape[:2]==(480,640)
    svg=export(r,kind="svg",path=tmp_path/"a.svg",view=view,width=640,height=480)
    root=ET.parse(svg).getroot()
    assert root.tag.endswith("svg")
    assert any(e.tag.endswith("image") for e in root.iter())
    assert "t = 0.03 s" in "".join(root.itertext())
    bundle=export(r,kind="scientific",path=tmp_path/"bundle")
    from aetherfluid import open_exchange
    other=open_exchange(bundle)
    np.testing.assert_array_equal(frame(r,-1,"dye").data,frame(other,-1,"dye").data)
    assert other.project.sha256==r.project.sha256

def test_trajectory_periodic(tmp_path):
    r=run(experiment("translation",nx=8,duration_s=.4,sample_period_s=.1),output=tmp_path/"run")
    a=trajectory(r,(.95,.4),duration=.3,dt=.01,pathline=True)
    np.testing.assert_allclose(a[-1],[.1,.4],atol=1e-12)
    p=probe(r,0,"u",.3,.4);assert p["value"]==.5

@pytest.mark.skipif(not(shutil.which("ffmpeg") and shutil.which("ffprobe")),reason="local encoder absent")
def test_video(tmp_path):
    r=run(experiment("diffusion",nx=8,duration_s=.1,sample_period_s=.05),output=tmp_path/"run")
    timeline=Timeline("30",hold_s=2.9)
    fps,plan=timeline_plan(r,timeline)
    assert len(plan)==90
    path=export(r,kind="mp4",path=tmp_path/"demo.mp4",view=View("dye","viridis"),timeline=timeline,width=1920,height=1080)
    meta=json.loads(path.with_suffix(".mp4.json").read_text())
    assert meta["ffprobe"]["nb_read_frames"]=="90"
    assert meta["ffprobe"]["width"]==1920

def test_roundoff_at_periodic_face():
    from aetherfluid.viz import sample_velocity
    from aetherfluid.model import GridSpec,BoundarySpec
    from aetherfluid.numerics.mac import zeros
    g=GridSpec(8,8,1.,1.);b=BoundarySpec(True,True)
    u,v=zeros(g);u.fill(.5)
    x=np.nextafter(.0625,0.)
    np.testing.assert_array_equal(sample_velocity(u,v,g,b,(x,.4)),[.5,0.])

def test_exchange_corrupt_metadata(tmp_path):
    from aetherfluid import open_exchange
    from aetherfluid.errors import StorageError
    from aetherfluid.storage import read_json,write_json
    r=run(experiment("translation",nx=8,duration_s=.02),output=tmp_path/"run")
    bundle=export(r,kind="scientific",path=tmp_path/"bundle")
    path=bundle/"exchange.json";e=read_json(path);e["fields"][0]["location"]="unknown";write_json(path,e)
    with pytest.raises(StorageError):open_exchange(bundle)
