"""R7 acceptance gaps: independent time study, flux falsifier and replay."""
import csv
import math
import numpy as np
import pytest
from aetherfluid import Project,experiment,run,frame,compare,sweep,open_run,Limits
from aetherfluid.errors import ResourceError,ValidationError,NumericalError
from aetherfluid.experiments import NAMES
from aetherfluid.model import GridSpec,BoundarySpec
from aetherfluid.numerics import transport
from aetherfluid.numerics.mac import zeros
from aetherfluid.comparison import aligned_diagnostics

def rows(result,name="diagnostics"):
    with (result.path/(name+".csv")).open(newline="",encoding="utf-8") as f:return list(csv.DictReader(f))

def test_coupled_amplitude_phase(tmp_path):
    errors=[];amps=[];phases=[]
    for n in (32,64,128):
        r=run(experiment("advection-diffusion",nx=n,ny=4,duration_s=.2,sample_period_s=.2),output=tmp_path/str(n))
        d=compare(r,"advection-diffusion");errors.append(d["relative_l2_perturbation"])
        amps.append(abs(d["amplitude"]-d["reference_amplitude"]));phases.append(d["phase_error_rad"])
        assert max(abs(float(x["dye.cumulative_balance_error"])) for x in rows(r,"steps"))<=1e-10
    assert errors[2]<errors[1]<errors[0] and amps[2]<amps[1]<amps[0]
    assert phases[2]<phases[0]

def test_temporal_refinement_independent_semidiscrete_oracle(tmp_path):
    errors=[];n=32;T=.1
    x=(np.arange(n)+.5)/n
    # Fixed spatial mesh: exact solution of the centered semi-discrete operator.
    exact=.5*np.cos(2*np.pi*x)*np.exp(-.02*4*n*n*np.sin(np.pi/n)**2*T)
    for i,dt in enumerate((.005,.0025,.00125)):
        d=experiment("diffusion",nx=n,ny=4,duration_s=T,sample_period_s=T).to_dict()
        d["solver"]["timestep"].update(mode="fixed",max_dt_s=dt)
        r=run(Project.from_dict(d),output=tmp_path/str(i))
        errors.append(np.linalg.norm(frame(r,-1,"dye").data[0]-1-exact)/np.linalg.norm(exact))
    assert min(np.log2(np.array(errors[:-1])/errors[1:]))>=.9

@pytest.mark.parametrize("name",["vortex-dye","cavity"])
def test_hundred_accepted_flow_steps(tmp_path,name):
    d=experiment(name,nx=16,duration_s=.101,sample_period_s=.101).to_dict()
    d["solver"]["timestep"]["max_dt_s"]=.001
    r=run(Project.from_dict(d),output=tmp_path/name)
    steps=rows(r,"steps");assert len(steps)>=100
    assert max(abs(float(s["divergence_linf"])) for s in steps)<=1e-8
    assert max(abs(float(s["wall_flux"])) for s in steps)<=1e-12
    if name=="vortex-dye":assert min(float(s["dye.min"]) for s in steps)>=-1e-12
    if name=="cavity":
        u=frame(r,-1,"u").data;v=frame(r,-1,"v").data
        np.testing.assert_array_equal(u[:,[0,-1]],0)
        np.testing.assert_array_equal(v[[0,-1],:],0)

def test_uniform_flow_hundred_steps(tmp_path):
    d=experiment("taylor-green",nx=8,duration_s=.1,sample_period_s=.1).to_dict()
    d["initial"]={"kind":"constant","value_m_s":[.25,-.1]}
    d["solver"]["timestep"]["max_dt_s"]=.001
    r=run(Project.from_dict(d),output=tmp_path/"uniform")
    for field in ("u","v"):
        np.testing.assert_allclose(frame(r,-1,field).data,frame(r,0,field).data,atol=1e-12,rtol=0)

def test_scalar_flux_sign_mutant_is_detected(monkeypatch):
    g=GridSpec(32,4,1.,1.);u,v=zeros(g);u.fill(.5)
    x=(np.arange(g.nx)+.5)*g.dx
    c=np.broadcast_to(1+.5*np.cos(2*np.pi*x),(g.ny,g.nx)).copy()
    spec={"diffusivity_m2_s":0.,"boundary":{k:{"kind":"periodic"} for k in ("left","right","bottom","top")}}
    dt=.01;T=.2;original=transport.fluxes
    def advance():
        z=c.copy()
        for _ in range(round(T/dt)):z,_=transport.scalar_step(z,u,v,g,spec,np.zeros_like(z),dt)
        return z
    ref=np.broadcast_to(1+.5*np.cos(2*np.pi*(x-.5*T)),c.shape)
    error=lambda z:np.linalg.norm(z-ref)/np.linalg.norm(ref-1)
    assert error(advance())<.12
    monkeypatch.setattr(transport,"fluxes",lambda *a,**k:tuple(-f for f in original(*a,**k)))
    # An intentional mutant is expected to violate the independent phase oracle,
    # even though its telescoping mass balance may still pass.
    assert error(advance())>.5

def test_combined_stability_and_signed_source():
    g=GridSpec(8,4,1.,1.);u,v=zeros(g);u.fill(1.)
    c=np.ones((g.ny,g.nx));s={"diffusivity_m2_s":.05,"boundary":{k:{"kind":"periodic"} for k in ("left","right","bottom","top")}}
    with pytest.raises(NumericalError,match="stability"):transport.scalar_step(c,u,v,g,s,np.zeros_like(c),.08)
    z,_=transport.scalar_step(c,u,v,g,s,np.full_like(c,-100.),.02)
    assert np.all(z<0)

@pytest.mark.parametrize("name",NAMES)
def test_full_catalogue_replay_and_independent_diagnostics(tmp_path,name):
    p=experiment(name,nx=12,duration_s=.04,sample_period_s=.02)
    a=run(p,output=tmp_path/"a");b=run(p,output=tmp_path/"b")
    assert a.manifest["run_id"]!=b.manifest["run_id"] and a.times==b.times
    assert a.manifest["accepted_dt_s"]==b.manifest["accepted_dt_s"]
    g=p.grid
    for i,row in enumerate(rows(a)):
        for field in a.manifest["frames"][i]["fields"]:
            np.testing.assert_array_equal(frame(a,i,field).data,frame(b,i,field).data)
        u=frame(a,i,"u").data;v=frame(a,i,"v").data
        div=(u[:,1:]-u[:,:-1])/g.dx+(v[1:,:]-v[:-1,:])/g.dy
        np.testing.assert_allclose(div,frame(a,i,"divergence").data,atol=1e-10,rtol=0)
        assert abs(float(row["divergence_linf"])-abs(div).max())<=1e-10
        for scalar in p.to_dict()["scalars"]:
            k=scalar["id"];mass=frame(a,i,k).data.sum()*g.dx*g.dy
            assert abs(float(row[k+".mass"])-mass)<=1e-10*max(1,abs(mass))
    if name=="closed-dye":
        assert frame(a,-1,"dye").data.var()<=frame(a,0,"dye").data.var()
    if name in ("diffusion","translation","advection-diffusion"):assert compare(a,name)["relative_l2_perturbation"]<.2

def test_three_viscosities_and_time_alignment(tmp_path):
    p=experiment("taylor-green",nx=24,duration_s=.2,sample_period_s=.1)
    h=p.sha256;rs=sweep(p,"fluid.nu_m2_s",[.01,.04,.12],output=tmp_path/"sweep")
    assert p.sha256==h and len({r.project.sha256 for r in rs})==3 and len({r.manifest["run_id"] for r in rs})==3
    e=[float(rows(r)[-1]["energy"]) for r in rs];assert e[0]>e[1]>e[2]
    with pytest.raises(ValidationError):sweep(p,"fluid.nu_m2_s",[.01,-1],output=tmp_path/"invalid")
    assert not (tmp_path/"invalid").exists()
    second=run(experiment("taylor-green",nx=24,duration_s=.15,sample_period_s=.05),output=tmp_path/"other")
    d=aligned_diagnostics(rs[0],second,"energy")
    assert d["time_s"]==pytest.approx([0,.05,.1,.15])
    assert len(d["values"])==2 and all(len(a)==4 for a in d["values"])

def test_runtime_committed_frame_callback_and_budget(tmp_path):
    p=experiment("diffusion",nx=8,duration_s=.04,sample_period_s=.015)
    seen=[]
    def on_frame(r):
        assert open_run(r.path).times==r.times
        seen.append(r)
    r=run(p,output=tmp_path/"run",on_frame=on_frame)
    assert [a.times[-1] for a in seen]==list(r.times)
    assert seen[0].times==(0.,) and seen[0].status=="running"
    with pytest.raises(ResourceError):run(p,output=tmp_path/"too-small",limits=Limits(max_steps=1))
    assert not (tmp_path/"too-small").exists()

def test_step_constraint_and_sweep_ledger(tmp_path):
    import json
    p=experiment("diffusion",nx=12,duration_s=.035,sample_period_s=.013)
    r=run(p,output=tmp_path/"run")
    for row in rows(r,"steps"):
        assert float(row["effective_dt_s"])==float(row["dt"])
        assert float(row["dt"])<=float(row["requested_dt_s"])
        assert row["governing_constraint"] in ("requested","event","stability","growth")
    root=tmp_path/"sweep"
    rs=sweep(p,"solver.timestep.max_dt_s",[.001,.002],output=root)
    ledger=json.loads((root/"sweep.json").read_text())
    assert ledger["status"]=="completed" and [m["run_id"] for m in ledger["members"]]==[r.manifest["run_id"] for r in rs]
    root=tmp_path/"cancelled"
    assert sweep(p,"solver.timestep.max_dt_s",[.001,.002],output=root,cancel=lambda:True)==[]
    assert json.loads((root/"sweep.json").read_text())["status"]=="cancelled"
