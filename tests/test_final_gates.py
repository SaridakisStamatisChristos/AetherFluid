"""Independent wall, rotation, semantic field and resumed-budget discriminators."""
import math
from types import SimpleNamespace
import numpy as np
from aetherfluid import experiment,Project,run,frame,resume
from aetherfluid.numerics.mac import wall_ghost
from aetherfluid.storage import write_json
from aetherfluid.viz import View,scene,trajectory
from aetherfluid import viz

def test_wall_ghost_trace_and_reversed_lid(tmp_path):
    d=experiment("couette",nx=16,duration_s=.05,sample_period_s=.05).to_dict()
    d["boundary"]["top"]["tangential_speed_m_s"]=-.7
    r=run(Project.from_dict(d),output=tmp_path/"reverse")
    u=frame(r,-1,"u").data;v=frame(r,-1,"v").data
    for line,wall in ((u[0],0.),(u[-1],-.7)):
        np.testing.assert_allclose((line+wall_ghost(line,wall))/2,wall,atol=1e-14)
    y=(np.arange(16)+.5)/16
    np.testing.assert_allclose(u[:,0],-.7*y,atol=1e-12)
    assert np.max(abs(v))<=1e-12

def test_independent_rotation_and_render_orientation(monkeypatch,tmp_path):
    # Synthetic native-face velocities solely for an independent interior
    # trajectory oracle, not a supported solver experiment.
    p=experiment("cavity",nx=32,ny=24)
    g=p.grid;omega=1.
    u=np.broadcast_to(-omega*((np.arange(g.ny)+.5)*g.dy-.5)[:,None],(g.ny,g.nx+1)).copy()
    v=np.broadcast_to(omega*((np.arange(g.nx)+.5)*g.dx-.5)[None,:],(g.ny+1,g.nx)).copy()
    fixture=SimpleNamespace(project=p,times=(0.,2.))
    with monkeypatch.context() as m:
        m.setattr(viz,"frame",lambda r,i,key:SimpleNamespace(data=u if key=="u" else v))
        actual=trajectory(fixture,(.65,.5),duration=math.pi/2,dt=.01,pathline=True)
        np.testing.assert_allclose(actual[-1],[.5,.65],atol=.01)
    d=experiment("translation",nx=12,ny=8,duration_s=.02).to_dict()
    d["scalars"][0]["initial"].update(mode_x=1,mode_y=2,phase_rad=.4)
    r=run(Project.from_dict(d),output=tmp_path/"orientation")
    before=r.manifest["frames_sha256"]
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig,ax=scene(r,0,View("dye","viridis",vectors=False))
    fig.set_size_inches(8,6);fig.set_dpi(100);canvas=FigureCanvasAgg(fig);canvas.draw()
    image=np.asarray(canvas.buffer_rgba())
    data=frame(r,0,"dye").data;artist=ax._af_image
    assert artist.origin=="lower" and tuple(artist.get_extent())==(0,1,0,1)
    for j,i in ((0,0),(0,11),(7,0),(7,11)):
        x=(i+.5)/12;y=(j+.5)/8
        xp,yp=ax.transData.transform((x,y))
        pix=image[image.shape[0]-1-int(yp),int(xp),:3].astype(float)
        want=np.array(artist.cmap(artist.norm(data[j,i]))[:3])*255
        assert np.max(abs(pix-want))<6
    assert r.manifest["frames_sha256"]==before

def test_resume_preserves_cumulative_source_budget(tmp_path):
    d=experiment("diffusion",nx=12,duration_s=.06,sample_period_s=.02).to_dict()
    d["scalars"][0]["source"]={"kind":"constant","value":.3}
    p=Project.from_dict(d)
    a=run(p,output=tmp_path/"original")
    cp=a.path/"checkpoints"/"earlier.json"
    write_json(cp,{"frame":1,"run_id":a.manifest["run_id"],"project_sha256":p.sha256})
    b=resume(cp,output=tmp_path/"resumed")
    np.testing.assert_array_equal(frame(a,-1,"dye").data,frame(b,-1,"dye").data)
    assert a.manifest["frames"][-1]["scalar_budget"]==b.manifest["frames"][-1]["scalar_budget"]
