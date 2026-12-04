"""Editable scientific cases and independent continuum references."""
import copy
import math
from pathlib import Path
import numpy as np
from .model import Project
from .errors import ValidationError
from .runtime import frame,run

NAMES=("diffusion","closed-dye","translation","advection-diffusion","cellular",
       "projection","taylor-green","couette","poiseuille","cavity","shear-layer","vortex-dye")
TITLES=("Periodic Fourier diffusion","Closed dye diffusion","Periodic translation","Advection–diffusion",
        "Periodic cellular flow","Periodic projection fixture","Taylor–Green vortex","Plane Couette",
        "Plane Poiseuille","Lid-driven cavity","Periodic shear layer","Vortex dye transport")
def experiment(name,**parameters):
    if name not in NAMES: raise ValidationError("unknown experiment "+name)
    n=parameters.pop("nx",64);ny=parameters.pop("ny",n)
    duration=parameters.pop("duration_s",.5);sample=parameters.pop("sample_period_s",.05)
    if parameters: raise ValidationError("unknown experiment parameters")
    is_flow=name in NAMES[5:]; vortex=name in ("cellular","projection","taylor-green","shear-layer","vortex-dye")
    L=2*math.pi if vortex else 1.
    periodic={"kind":"periodic"};wall={"kind":"wall","tangential_speed_m_s":0.}
    boundary={s:dict(periodic) for s in ("left","right","bottom","top")}
    if name in ("closed-dye","cavity"): boundary={s:dict(wall) for s in boundary}
    if name in ("couette","poiseuille"): boundary.update(bottom=dict(wall),top=dict(wall))
    if name in ("couette","cavity"): boundary["top"]["tangential_speed_m_s"]=1.
    sb={s:dict(periodic) if b["kind"]=="periodic" else {"kind":"neumann","outward_gradient_per_m":0.} for s,b in boundary.items()}
    scalar={"id":"dye","unit":"1","diffusivity_m2_s":.02,
            "initial":{"kind":"fourier_mode","mean":1.,"amplitude":.5,"mode_x":1,"mode_y":0},
            "boundary":sb,"source":{"kind":"none"}}
    if name in ("closed-dye","cellular","vortex-dye"):
        scalar["initial"]={"kind":"gaussian","center_m":[.35*L,.6*L],"sigma_m":.08*L,"periodic":vortex}
    if name in ("translation","cellular"): scalar["diffusivity_m2_s"]=0.
    if name=="vortex-dye": scalar["diffusivity_m2_s"]=.005
    d={"schema_version":"1.0.0","id":name,"title":TITLES[NAMES.index(name)],
       "model":"incompressible_2d" if is_flow else "scalar_2d",
       "grid":{"nx":n,"ny":ny,"lx_m":L,"ly_m":L},"boundary":boundary,
       "scalars":[scalar] if not is_flow or name=="vortex-dye" else [],
       "solver":{"method":"mac_donor_projection" if is_flow else "scalar_fv",
                 "timestep":{"mode":"adaptive","max_dt_s":.01,"safety":.5}},
       "run":{"duration_s":duration,"sample_period_s":sample,"seed":42},
       "view":{"field":"vorticity" if is_flow else "dye","palette":"diverging" if is_flow else "viridis"}}
    if is_flow:
        d["fluid"]={"density_kg_m3":1.,"nu_m2_s":.01 if name=="cavity" else .02}
        k={"couette":"couette","poiseuille":"poiseuille","cavity":"rest","shear-layer":"shear_layer","projection":"projection_fixture"}.get(name,"taylor_green")
        d["initial"]={"kind":k}
        if name=="poiseuille": d["body_force"]={"kind":"constant","value_m_s2":[.16,0.]}
    else:
        d["velocity"]={"kind":"constant","value_m_s":[.5,0.]} if name in ("translation","advection-diffusion") else {"kind":"taylor_green"} if name=="cellular" else {"kind":"zero"}
    return Project.from_dict(d)

def relative_error(actual,ref,floor=1e-14):
    return float(np.linalg.norm(actual-ref)/max(np.linalg.norm(ref),floor))

def compare(result,reference):
    d=result.project.to_dict();g=result.project.grid
    f=result.manifest["frames"][-1];t=f["time_s"]
    if reference in ("diffusion","translation","advection-diffusion"):
        if d["model"]!="scalar_2d" or not d["scalars"]:
            raise ValidationError("Fourier reference requires scalar-only model")
        s=d["scalars"][0];ini=s["initial"];k=s["diffusivity_m2_s"]
        if ini["kind"]!="fourier_mode" or s["source"]["kind"]!="none" or any(b["kind"]!="periodic" for b in s["boundary"].values()) or d["velocity"]["kind"] not in ("zero","constant"):
            raise ValidationError("reference requires periodic Fourier mode, constant/zero velocity and no source")
        vx,vy=d["velocity"].get("value_m_s",[0.,0.])
        x,y=np.meshgrid((np.arange(g.nx)+.5)*g.lx_m/g.nx,(np.arange(g.ny)+.5)*g.ly_m/g.ny)
        kx=2*np.pi*ini["mode_x"]/g.lx_m;ky=2*np.pi*ini["mode_y"]/g.ly_m
        exact=ini["mean"]+ini["amplitude"]*np.exp(-k*(kx*kx+ky*ky)*t)*np.cos(kx*(x-vx*t)+ky*(y-vy*t)+ini["phase_rad"])
        actual=frame(result,-1,s["id"]).data
        err=relative_error(actual-ini["mean"],exact-ini["mean"])
        phase=kx*x+ky*y+ini["phase_rad"];q=actual-ini["mean"]
        # Orthogonal mode projection, independently resolving signed phase and amplitude.
        z=complex(2*np.mean(q*np.cos(phase)),2*np.mean(q*np.sin(phase)))
        expected_phase=(kx*vx+ky*vy)*t+(np.pi if ini["amplitude"]<0 else 0.)
        phase_error=float(abs(np.angle(z*np.exp(-1j*expected_phase)))) if (kx or ky) and ini["amplitude"] else None
        amp_ref=abs(ini["amplitude"])*np.exp(-k*(kx*kx+ky*ky)*t)
        return {"reference":reference,"time_s":t,"relative_l2_perturbation":err,"amplitude":abs(z),"reference_amplitude":amp_ref,"phase_error_rad":phase_error}
    if reference in ("taylor-green","vortex-dye","couette","poiseuille"):
        x,y=np.meshgrid(np.arange(g.nx+1)*g.lx_m/g.nx,(np.arange(g.ny)+.5)*g.ly_m/g.ny)
        u=frame(result,-1,"u").data;v=frame(result,-1,"v").data
        if reference in ("taylor-green","vortex-dye"):
            s=d["initial"];kx=2*np.pi*s["mode_x"]/g.lx_m;ky=2*np.pi*s["mode_y"]/g.ly_m
            if not np.isclose(kx,ky): raise ValidationError("continuum Taylor–Green reference requires equal wavenumbers")
            amp=s["amplitude_m_s"]*np.exp(-d["fluid"]["nu_m2_s"]*(kx*kx+ky*ky)*t)
            xv,yv=np.meshgrid((np.arange(g.nx)+.5)*g.lx_m/g.nx,np.arange(g.ny+1)*g.ly_m/g.ny)
            ue=amp*np.sin(kx*x)*np.cos(ky*y);ve=-amp*np.cos(kx*xv)*np.sin(ky*yv)
            return {"reference":reference,"time_s":t,"relative_l2":relative_error(np.r_[u[:,:-1].ravel(),v[:-1,:].ravel()],np.r_[ue[:,:-1].ravel(),ve[:-1,:].ravel()])}
        if reference=="couette":
            lo=d["boundary"]["bottom"]["tangential_speed_m_s"];hi=d["boundary"]["top"]["tangential_speed_m_s"]
            ue=lo+(hi-lo)*y/g.ly_m
        else: ue=d["body_force"]["value_m_s2"][0]*y*(g.ly_m-y)/(2*d["fluid"]["nu_m2_s"])
        out={"reference":reference,"time_s":t,"relative_l2":relative_error(u,ue),"vertical_max":float(abs(v).max())}
        if reference=="poiseuille":
            exact=d["body_force"]["value_m_s2"][0]*g.ly_m**3/(12*d["fluid"]["nu_m2_s"])
            q=float(u[:,0].sum()*g.dy);out.update(flow_rate=q,reference_flow_rate=exact,relative_flow_error=abs(q-exact)/max(abs(exact),1e-14))
        return out
    if reference=="projection":
        report=result.manifest.get("initial_projection")
        if not report:raise ValidationError("run lacks a typed initial projection fixture")
        return {"reference":reference,**report}
    if reference=="cavity":
        from .reference import cavity_report
        return cavity_report(result)
    # Invariant report only; not an analytic or published benchmark claim.
    a=frame(result,0,"divergence").data;z=frame(result,-1,"divergence").data
    out={"reference":reference,"kind":"invariants_only","time_s":t,"initial_divergence":float(abs(a).max()),"final_divergence":float(abs(z).max())}
    for spec in d["scalars"]:
        key=spec["id"];c0=frame(result,0,key).data;c1=frame(result,-1,key).data
        out[key]={"mass_initial":float(c0.sum()*g.dx*g.dy),"mass_final":float(c1.sum()*g.dx*g.dy),"variance_initial":float(c0.var()),"variance_final":float(c1.var()),"min":float(c1.min()),"max":float(c1.max())}
    return out

def sweep(project,parameter,values,*,output,cancel=None):
    values=list(values)
    if not values or len(values)>64 or len(set(values))!=len(values): raise ValidationError("1–64 unique sweep values required")
    projects=[]
    for val in values:
        d=project.to_dict();node=d;keys=parameter.split(".")
        try:
            for k in keys[:-1]: node=node[k]
            if type(node[keys[-1]]) not in (int,float): raise KeyError(parameter)
            node[keys[-1]]=val
        except (KeyError,TypeError) as e: raise ValidationError("invalid sweep parameter") from e
        projects.append(Project.from_dict(d))
    root=Path(output);root.mkdir(parents=True,exist_ok=False)
    from .storage import write_json
    from .errors import Cancelled
    ledger={"parent_sha256":project.sha256,"parameter":parameter,"status":"running",
            "members":[{"value":v,"sha256":p.sha256,"path":f"{i:03d}","status":"pending"} for i,(v,p) in enumerate(zip(values,projects))]}
    def save():write_json(root/"sweep.json",ledger)
    results=[];save()
    for i,p in enumerate(projects):
        if cancel and cancel():
            ledger["status"]="cancelled";save();return results
        member=ledger["members"][i];member["status"]="running";save()
        try:
            result=run(p,output=root/member["path"],cancel=cancel)
            results.append(result);member.update(status=result.status,run_id=result.manifest["run_id"]);save()
        except BaseException as e:
            member["status"]="cancelled" if isinstance(e,(Cancelled,KeyboardInterrupt)) else "failed"
            member["error"]=str(e);ledger["status"]=member["status"];save();raise
    ledger["status"]="completed";save();return results

def convergence(name,resolutions=(32,64,128),duration=.2,output="convergence"):
    from .storage import write_json
    root=Path(output);root.mkdir(parents=True,exist_ok=False)
    rows=[]
    for n in resolutions:
        p=experiment(name,nx=n,duration_s=duration,sample_period_s=duration)
        d=p.to_dict()
        if name=="diffusion": d["solver"]["timestep"]["max_dt_s"]=.15*(1/n)**2/.02
        result=run(Project.from_dict(d),output=root/str(n))
        report=compare(result,name);err=report.get("relative_l2",report.get("relative_l2_perturbation"))
        if err is None: raise ValidationError("no analytic error for this experiment")
        rows.append({"n":n,"error":err,"time_s":duration})
    for a,b in zip(rows,rows[1:]):
        b["order"]=math.log(a["error"]/b["error"])/math.log(b["n"]/a["n"]) if min(a["error"],b["error"])>1e-13 else None
    from .runtime import write_csv
    write_json(root/"convergence.json",rows);write_csv(root/"convergence.csv",rows)
    return rows
