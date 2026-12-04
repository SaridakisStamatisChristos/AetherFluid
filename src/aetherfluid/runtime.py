"""One production execution path for CLI, SDK and desktop."""
from dataclasses import dataclass
from pathlib import Path
import csv
import hashlib
import io
import json
import math
import os
import platform
import sys
import uuid
import numpy as np
import scipy
from .model import Project,BoundarySpec,load_project
from .errors import NumericalError,ResourceError,Cancelled,StorageError
from .storage import atomic,write_json,read_json,write_array,read_array,confined
from .numerics.mac import divergence,energy,vorticity,cell_velocity,assert_velocity
from .numerics.transport import initial_scalar,source_array,outgoing_rate,scalar_step
from .numerics.momentum import init_velocity,momentum_rhs,predictor
from .numerics.projection import project as pressure_project
from .numerics.timestep import choose_dt

@dataclass(frozen=True)
class Limits:
    working_bytes:int=1024**3
    output_bytes:int=2*1024**3
    max_steps:int=100000
    max_frames:int=2000

@dataclass(frozen=True)
class ResourceEstimate:
    working_bytes:int
    output_bytes:int
    frames:int
    minimum_steps:int

@dataclass(frozen=True)
class Progress:
    step:int
    time_s:float
    duration_s:float
    frame_count:int
    diagnostics:tuple

@dataclass(frozen=True)
class RunResult:
    path:Path
    manifest_json:str
    @property
    def manifest(self): return json.loads(self.manifest_json)
    @property
    def status(self): return self.manifest["status"]
    @property
    def project(self): return Project.from_dict(self.manifest["project"])
    @property
    def times(self): return tuple(f["time_s"] for f in self.manifest["frames"])

@dataclass(frozen=True)
class FieldFrame:
    field:str
    time_s:float
    location:str
    unit:str
    data:np.ndarray

def estimate(project,limits=None):
    limits=limits or Limits()
    d=project.to_dict();g=project.grid
    n=g.nx*g.ny;s=len(d["scalars"])
    T=d["run"]["duration_s"];period=d["run"]["sample_period_s"]
    ratio=T/period
    step_ratio=T/d["solver"]["timestep"]["max_dt_s"]
    if not math.isfinite(ratio) or not math.isfinite(step_ratio): raise ResourceError("unbounded time schedule")
    frames=math.ceil(ratio-1e-12)+1
    minimum_steps=max(math.ceil(step_ratio),frames-1)
    # Include sparse pressure workspace, temporaries, snapshots and headless rendering buffers.
    working=n*8*(100+8*s)+1920*1080*16
    per_frame=8*((s+7)*n+g.nx+g.ny)+4096
    output=frames*per_frame+limits.max_steps*256+1024*1024
    q=ResourceEstimate(working,output,frames,minimum_steps)
    if working>limits.working_bytes or output>limits.output_bytes or frames>limits.max_frames or minimum_steps>limits.max_steps:
        raise ResourceError(f"resource admission rejected: {q}")
    return q

def schedule(T,period):
    n=math.ceil(T/period-1e-12)
    return [0.]+[i*period for i in range(1,n) if i*period<T]+[T]

def units(d):
    return {"u":("x_face","m/s"),"v":("y_face","m/s"),"pressure":("cell","Pa"),
            "speed":("cell","m/s"),"vorticity":("cell","1/s"),"divergence":("cell","1/s"),
            **{s["id"]:("cell",s["unit"]) for s in d["scalars"]}}

def shapes(g,location):
    return (g.ny,g.nx+1) if location=="x_face" else (g.ny+1,g.nx) if location=="y_face" else (g.ny,g.nx)

def diagnostics(u,v,p,scalars,g,b,rho,pressure_stats=None):
    uc,vc=cell_velocity(u,v);w=vorticity(u,v,g,b);div=divergence(u,v,g)
    ds={"energy":energy(u,v,g,b,rho),"enstrophy":float(.5*np.sum(w*w)*g.dx*g.dy),
        "max_speed":float(np.max(np.hypot(uc,vc))),"divergence_linf":float(np.max(abs(div))),
        "divergence_l2":float(np.sqrt(np.mean(div**2))),
        "wall_flux":float((u[:,-1]-u[:,0]).sum()*g.dy+(v[-1,:]-v[0,:]).sum()*g.dx)}
    ds.update(pressure_stats or {})
    for k,c in scalars.items():
        ds.update({k+".mass":float(c.sum()*g.dx*g.dy),k+".min":float(c.min()),k+".max":float(c.max())})
    if any(not math.isfinite(x) for x in ds.values() if isinstance(x,(int,float))):
        raise NumericalError("nonfinite diagnostics")
    return ds

def open_run(path):
    path=Path(path).resolve()
    try:
        m=read_json(confined(path,"manifest.json"))
        if m["schema_version"]!="1.0.0" or m["status"] not in ("running","completed","cancelled","failed"): raise StorageError("unknown run manifest")
        p=Project.from_dict(m["project"])
        if p.sha256!=m["project_sha256"]: raise StorageError("project checksum mismatch")
        if len(m["frames"])>2000: raise StorageError("frame count exceeds limit")
        if m.get("frames_sha256")!=frame_hash(m["frames"]): raise StorageError("frame index checksum mismatch")
        prev=-1.
        for i,f in enumerate(m["frames"]):
            if f["sequence"]!=i or not math.isfinite(f["time_s"]) or f["time_s"]<=prev:
                raise StorageError("invalid frame timeline")
            prev=f["time_s"]
            expected=units(p.to_dict())
            if f["fields"].keys()!=expected.keys(): raise StorageError("invalid field inventory")
            for key,entry in f["fields"].items():
                loc,unit=expected[key]
                if (entry["location"],entry["unit"])!=(loc,unit) or tuple(entry["shape"])!=shapes(p.grid,loc):
                    raise StorageError("field location, units or shape mismatch")
                confined(path,entry["path"])
        return RunResult(path,json.dumps(m,allow_nan=False))
    except (OSError,KeyError,TypeError,ValueError) as e: raise StorageError(str(e)) from e

def frame(result,index,field):
    m=result.manifest;g=result.project.grid
    try: f=m["frames"][index];e=f["fields"][field]
    except (IndexError,KeyError) as ex: raise StorageError("unknown field or frame") from ex
    try: a=read_array(result.path,e,shapes(g,e["location"]))
    except (OSError,ValueError,KeyError,TypeError) as ex: raise StorageError(str(ex)) from ex
    return FieldFrame(field,f["time_s"],e["location"],e["unit"],a)

def frame_hash(frames):
    return hashlib.sha256(json.dumps(frames,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def write_csv(path,rows):
    keys=list(dict.fromkeys(k for row in rows for k in row))
    stream=io.StringIO(newline="")
    writer=csv.DictWriter(stream,fieldnames=keys);writer.writeheader();writer.writerows(rows)
    atomic(path,lambda f:f.write(stream.getvalue().encode("utf-8")))

def run(project,*,output,on_progress=None,cancel=None,limits=None,pause=None,_resume=None):
    if not isinstance(project,Project): project=Project.from_dict(project)
    limits=limits or Limits()
    estimate(project,limits)
    d=project.to_dict();g=project.grid;b=BoundarySpec.from_dict(d["boundary"])
    fluid=d.get("fluid",{"density_kg_m3":1.,"nu_m2_s":0.})
    rho=fluid["density_kg_m3"];nu=fluid["nu_m2_s"]
    if _resume:
        prior,index=_resume;f=prior.manifest["frames"][index]
        u=frame(prior,index,"u").data.copy();v=frame(prior,index,"v").data.copy()
        p=frame(prior,index,"pressure").data.copy()
        scalars={s["id"]:frame(prior,index,s["id"]).data.copy() for s in d["scalars"]}
        t=f["time_s"];step=f["step"];previous=f["previous_dt"]
    else:
        u,v=init_velocity(d,g,b);p=np.zeros((g.ny,g.nx))
        scalars={s["id"]:initial_scalar(s["initial"],g,b) for s in d["scalars"]}
        t=0.;step=0;previous=None
    assert_velocity(u,v,g,b)
    if np.max(abs(divergence(u,v,g)))>1e-8*max(1.,np.max(abs(u))/g.lx_m,np.max(abs(v))/g.ly_m):
        raise NumericalError("initial velocity is not solenoidal")
    if not all(np.isfinite(a).all() for a in scalars.values()): raise NumericalError("nonfinite initial scalar")
    sources={s["id"]:source_array(s["source"],g,b) for s in d["scalars"]}
    T=d["run"]["duration_s"];events=schedule(T,d["run"]["sample_period_s"])
    path=Path(output).absolute()
    try: path.mkdir(parents=True,exist_ok=False)
    except OSError as e: raise StorageError(f"output must be a new directory: {e}") from e
    m={"schema_version":"1.0.0","run_id":uuid.uuid4().hex,"status":"running","project":d,
       "project_sha256":project.sha256,"backend":"cpu","precision":"float64",
       "versions":{"python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__},
       "environment":{"os":platform.platform(),"machine":platform.machine(),
          "threads":{k:os.environ.get(k) for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS")}},
       "seed":d["run"]["seed"],"rng":"PCG64","frames":[],"accepted_dt_s":[],
       "scope":"2D constant-density Cartesian donor-cell reference; not industrially certified",
       "parent_checkpoint":None if not _resume else {"run_id":prior.manifest["run_id"],"frame":index}}
    rows=[];step_rows=[]
    def persist():
        m["frames_sha256"]=frame_hash(m["frames"])
        write_csv(path/"diagnostics.csv",rows)
        write_csv(path/"steps.csv",step_rows)
        write_json(path/"frames"/"index.json",m["frames"])
        write_json(path/"manifest.json",m)
    def save_frame(stats):
        i=len(m["frames"]);uc,vc=cell_velocity(u,v)
        arrays={"u":u,"v":v,"pressure":p,"speed":np.hypot(uc,vc),"vorticity":vorticity(u,v,g,b),
                "divergence":divergence(u,v,g),**scalars}
        fields={k:write_array(path,f"frames/{i:06d}/{k}.npy",a,*units(d)[k]) for k,a in arrays.items()}
        f={"sequence":i,"time_s":t,"step":step,"previous_dt":previous,"fields":fields}
        m["frames"].append(f);rows.append({"time_s":t,"step":step,**stats})
        persist()
        write_json(path/"checkpoints"/"latest.json",{"schema_version":"1.0.0","frame":i,"run_id":m["run_id"],"project_sha256":project.sha256})
    def is_cancelled(): return bool(cancel and cancel())
    def check_cancel():
        if is_cancelled(): raise Cancelled("run cancelled")
    try:
        write_json(path/"project.json",d)
        stats=diagnostics(u,v,p,scalars,g,b,rho);save_frame(stats)
        for event in events:
            if event<=t: continue
            while t<event:
                check_cancel()
                if pause: pause()
                check_cancel()
                if step>=limits.max_steps: raise ResourceError("step budget exhausted")
                rate=max((outgoing_rate(u,v,g,s) for s in d["scalars"]),default=0.)
                if d["model"]=="incompressible_2d":
                    ru,rv,mrate=momentum_rhs(u,v,g,b,nu);rate=max(rate,mrate)
                remaining=event-t
                dt=choose_dt(d["solver"]["timestep"],rate,remaining,previous)
                next_t=event if dt==remaining else t+dt
                if next_t<=t: raise NumericalError("timestep makes no progress")
                candidate={};sd={}
                for s in d["scalars"]:
                    k=s["id"];candidate[k],budget=scalar_step(scalars[k],u,v,g,s,sources[k],dt,d["solver"]["timestep"]["safety"])
                    sd.update({k+"."+key:val for key,val in budget.items()})
                if d["model"]=="incompressible_2d":
                    up,vp=predictor(u,v,g,b,(ru,rv),d["body_force"]["value_m_s2"],dt)
                    un,vn,pn,ps=pressure_project(up,vp,g,b,rho,dt,d["solver"]["pressure"],is_cancelled)
                else: un,vn,pn,ps=u,v,p,{}
                stats=diagnostics(un,vn,pn,candidate,g,b,rho,ps)
                stats.update(sd);stats.update({"dt":dt,"stability_budget":dt*rate,"local_rate":rate,
                    "advective_cfl":dt*(float(np.max(abs(u)))/g.dx+float(np.max(abs(v)))/g.dy)})
                check_cancel()
                u,v,p,scalars=un,vn,pn,candidate
                t=next_t;step+=1;previous=dt
                m["accepted_dt_s"].append(dt)
                step_rows.append({"step":step,"time_s":t,**stats})
                if on_progress: on_progress(Progress(step,t,T,len(m["frames"]),tuple(stats.items())))
            save_frame(stats)
        m["status"]="completed";persist()
        return open_run(path)
    except BaseException as e:
        m["status"]="cancelled" if isinstance(e,(Cancelled,KeyboardInterrupt)) else "failed"
        m["error"]={"code":getattr(e,"code","runtime_error"),"reason":str(e)}
        try: persist()
        except OSError: pass
        raise

def resume(checkpoint,*,output,cancel=None,limits=None,on_progress=None):
    path=Path(checkpoint)
    c=read_json(path);prior=open_run(path.parent.parent)
    m=prior.manifest
    if c["run_id"]!=m["run_id"] or c["project_sha256"]!=m["project_sha256"]:
        raise StorageError("checkpoint identity mismatch")
    return run(prior.project,output=output,cancel=cancel,limits=limits,on_progress=on_progress,_resume=(prior,c["frame"]))
