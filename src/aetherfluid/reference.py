"""Independent published numerical comparison. Not an experimental validation."""
import math
from pathlib import Path
import numpy as np
from .errors import ValidationError
from .runtime import frame,run
from .model import Project
from .storage import write_json
from .runtime import write_csv

# Factual Re=100 values independently checked against Ghia et al. (1982),
# Table I and Table II, and the two transcriptions listed in docs/reference-data.md.
# No source code or original table formatting is copied.
# Include all 15 interior samples per profile; wall endpoints are excluded
# because boundary conditions determine them and would dilute the error.
U_Y=np.array([.0547,.0625,.0703,.1016,.1719,.2813,.4531,.5,.6172,.7344,.8516,.9531,.9609,.9688,.9766])
U_REF=np.array([-.03717,-.04192,-.04775,-.06434,-.10150,-.15662,-.21090,-.20581,-.13641,.00332,.23151,.68717,.73722,.78871,.84123])
V_X=np.array([.0625,.0703,.0781,.0938,.1563,.2266,.2344,.5,.8047,.8594,.9063,.9453,.9531,.9609,.9688])
V_REF=np.array([.09233,.10091,.10890,.12317,.16077,.17507,.17527,.05454,-.24533,-.22445,-.16914,-.10313,-.08864,-.07391,-.05906])
for _ in (U_Y,U_REF,V_X,V_REF):_.setflags(write=False)

def cavity_report(result):
    d=result.project.to_dict();g=result.project.grid;b=d["boundary"]
    U=b["top"].get("tangential_speed_m_s",0.)
    if d["model"]!="incompressible_2d" or not math.isclose(g.lx_m,g.ly_m) or U<=0 or any(b[s]["kind"]!="wall" for s in b) or any(b[s].get("tangential_speed_m_s",0.)!=0 for s in ("left","right","bottom")):
        raise ValidationError("Ghia fixture requires square cavity with positive moving lid only")
    Re=U*g.lx_m/d["fluid"]["nu_m2_s"]
    if not math.isclose(Re,100,rel_tol=1e-12) or d["body_force"]["value_m_s2"]!=[0.,0.]:
        raise ValidationError("Ghia fixture requires Re=100 and zero body acceleration")
    u=frame(result,-1,"u").data/U;v=frame(result,-1,"v").data/U
    # Native faces: interpolate on x for u and on y for v, then along
    # the centerline; physical wall traces are appended explicitly.
    ux=np.linspace(0,1,g.nx+1);vy=np.linspace(0,1,g.ny+1)
    up=np.array([np.interp(.5,ux,row) for row in u])
    vp=np.array([np.interp(.5,vy,col) for col in v.T])
    uc=np.interp(U_Y,np.r_[0,(np.arange(g.ny)+.5)/g.ny,1],np.r_[0,up,1])
    vc=np.interp(V_X,np.r_[0,(np.arange(g.nx)+.5)/g.nx,1],np.r_[0,vp,0])
    def metrics(values,reference):
        err=values-reference
        return {"rms":float(np.sqrt(np.mean(err**2))),"maximum":float(abs(err).max())}
    um,vm=metrics(uc,U_REF),metrics(vc,V_REF)
    steady=result.manifest.get("steady",{})
    passed=bool(g.nx>=128 and g.ny>=128 and steady.get("qualified") and
        max(um["rms"],vm["rms"])<=.035 and max(um["maximum"],vm["maximum"])<=.08)
    return {"reference":"Ghia, Ghia & Shin (1982), DOI 10.1016/0021-9991(82)90058-4",
        "kind":"published numerical benchmark","Re":Re,"time_s":result.times[-1],"resolution":[g.nx,g.ny],
        "steady":steady,"u":um,"v":vm,"thresholds":{"rms":.035,"maximum":.08,"steady_consecutive":100},
        "u_samples":[{"coord":float(x),"reference":float(z),"actual":float(a)} for x,z,a in zip(U_Y,U_REF,uc)],
        "v_samples":[{"coord":float(x),"reference":float(z),"actual":float(a)} for x,z,a in zip(V_X,V_REF,vc)],
        "passed":passed,"status":"VERIFIED_NUMERICAL_TARGET" if passed else "UNVERIFIED_OR_FAILED"}

def qualify_cavity(output,n=128,duration=30.):
    from .experiments import experiment
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    root=Path(output);root.mkdir(parents=True,exist_ok=False)
    d=experiment("cavity",nx=n,duration_s=duration,sample_period_s=1.).to_dict()
    d["solver"]["pressure"]["method"]="direct" if n*n<=128*128 else "cg"
    result=run(Project.from_dict(d),output=root/"run")
    report=cavity_report(result);write_json(root/"comparison.json",report)
    for k in ("u","v"):write_csv(root/(k+"-centerline.csv"),report[k+"_samples"])
    f=Figure(figsize=(10,4),layout="constrained");FigureCanvasAgg(f)
    for k,ax in zip(("u","v"),f.subplots(1,2)):
        rows=report[k+"_samples"]
        ax.plot([x["coord"] for x in rows],[x["actual"] for x in rows],label="AetherFluid")
        ax.scatter([x["coord"] for x in rows],[x["reference"] for x in rows],label="Ghia numerical",s=18)
        ax.set(xlabel="Normalized centerline coordinate",ylabel=k+"/U",title=f"{k} | Re=100")
        ax.legend()
    f.savefig(root/"centerlines.png",dpi=150)
    return report
