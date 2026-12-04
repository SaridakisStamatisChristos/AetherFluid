"""Strict materialized SI configuration; immutable canonical project snapshots."""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
from .errors import ValidationError, StorageError, ResourceError

SIDES = ("left", "right", "bottom", "top")

def fail(path, reason):
    raise ValidationError(f"{path}: {reason}")

def obj(value, path, required=(), defaults=None):
    if not isinstance(value, dict):
        fail(path, "expected object")
    defaults = defaults or {}
    unknown = value.keys() - set(required) - defaults.keys()
    missing = set(required) - value.keys()
    if unknown or missing:
        fail(path, f"unknown={sorted(unknown)} missing={sorted(missing)}")
    return {**defaults, **value}

def number(v, path, minimum=None, strict=False):
    if type(v) not in (int,float):
        fail(path,"expected finite number")
    try:v=float(v)
    except OverflowError:fail(path,"number outside float64 range")
    if not math.isfinite(v):fail(path,"expected finite number")
    if minimum is not None and (v < minimum or strict and v == minimum):
        fail(path, f"outside lower bound {minimum}")
    return v

def integer(v, path, low, high):
    if type(v) is not int or not low <= v <= high:
        fail(path, f"expected integer in [{low}, {high}]")
    return v

def choice(v, path, options):
    if v not in options:
        fail(path, f"expected one of {options}")
    return v

def pair(v, path):
    if not isinstance(v, list) or len(v) != 2:
        fail(path, "expected two numbers")
    return [number(x, f"{path}[{i}]") for i,x in enumerate(v)]

def slug(v, path):
    if not isinstance(v, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", v):
        fail(path, "invalid identifier")
    return v

def string(v, path):
    if not isinstance(v, str) or not v or len(v)>256:
        fail(path,"expected nonempty text (max 256)")
    return v

def finite_tree(x, depth=0):
    if depth>32:
        fail("$","too deeply nested")
    if isinstance(x,dict):
        for k,v in x.items():
            if not isinstance(k,str):
                fail("$","nonstring key")
            finite_tree(v,depth+1)
    elif isinstance(x,list):
        for v in x: finite_tree(v,depth+1)
    elif isinstance(x,float) and not math.isfinite(x):
        fail("$","nonfinite number")
    elif type(x) not in (str,int,float,bool,type(None)):
        fail("$","not JSON data")

def strict_json(text):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d: fail(k,"duplicate key")
            d[k]=v
        return d
    try:
        if len(text)>2_000_000: raise ResourceError("JSON too large")
        data=json.loads(text,object_pairs_hook=pairs,parse_constant=lambda k: fail("$",k))
        finite_tree(data)
        return data
    except (ValueError,RecursionError) as e:
        raise ValidationError(str(e)) from e

@dataclass(frozen=True)
class GridSpec:
    nx: int
    ny: int
    lx_m: float
    ly_m: float
    def __post_init__(self):
        integer(self.nx,"grid.nx",4,8192)
        integer(self.ny,"grid.ny",4,8192)
        number(self.lx_m,"grid.lx_m",0,True)
        number(self.ly_m,"grid.ly_m",0,True)
        if min(self.dx,self.dy)<1e-12 or max(self.dx,self.dy)>1e12:
            fail("grid","spacing outside supported numerical range")
    @property
    def dx(self): return self.lx_m/self.nx
    @property
    def dy(self): return self.ly_m/self.ny

@dataclass(frozen=True)
class BoundarySpec:
    px: bool
    py: bool
    tangential: tuple = (0.,0.,0.,0.)
    @classmethod
    def from_dict(cls,d):
        return cls(d["left"]["kind"]=="periodic",d["bottom"]["kind"]=="periodic",
                   tuple(d[s].get("tangential_speed_m_s",0.) for s in SIDES))

def boundaries(d,path,scalar=False,flow=None):
    d=obj(d,path,SIDES)
    out={}
    for s,b in d.items():
        p=f"{path}.{s}"
        if not isinstance(b,dict): fail(p,"expected object")
        k=choice(b.get("kind"),p+".kind",("periodic","dirichlet","neumann") if scalar else ("periodic","wall"))
        if k=="wall":
            b=obj(b,p,("kind",),{"tangential_speed_m_s":0.})
            b["tangential_speed_m_s"]=number(b["tangential_speed_m_s"],p+".tangential_speed_m_s")
        elif k=="dirichlet":
            b=obj(b,p,("kind","value"))
            b["value"]=number(b["value"],p+".value")
        elif k=="neumann":
            b=obj(b,p,("kind",),{"outward_gradient_per_m":0.})
            b["outward_gradient_per_m"]=number(b["outward_gradient_per_m"],p+".outward_gradient_per_m")
        else: b=obj(b,p,("kind",))
        if scalar and (k=="periodic") != (flow[s]["kind"]=="periodic"):
            fail(p,"scalar periodicity must match flow")
        out[s]=b
    for a,b in (("left","right"),("bottom","top")):
        if (out[a]["kind"]=="periodic")!=(out[b]["kind"]=="periodic"):
            fail(path,"periodic faces must be paired")
    return out

def primitive(d,p,scalar=False):
    if not isinstance(d,dict): fail(p,"expected object")
    k=d.get("kind")
    options={
        "uniform":{"value":0.},
        "gaussian":{"center_m":[.5,.5],"sigma_m":.1,"amplitude":1.,"periodic":False},
        "rectangle":{"center_m":[.5,.5],"size_m":[.2,.2],"amplitude":1.},
        "disk":{"center_m":[.5,.5],"radius_m":.1,"amplitude":1.},
        "fourier_mode":{"mean":1.,"amplitude":.5,"mode_x":1,"mode_y":0,"phase_rad":0.}
    } if scalar else {
        "rest":{}, "zero":{}, "constant":{"value_m_s":[0.,0.]},
        "taylor_green":{"amplitude_m_s":1.,"mode_x":1,"mode_y":1},
        "projection_fixture":{"amplitude_m_s":1.,"mode_x":1,"mode_y":1,"potential_amplitude_m2_s":.2,"mean_m_s":[.2,-.1]},
        "couette":{}, "poiseuille":{},
        "shear_layer":{"amplitude_m_s":1.,"perturbation":.01}
    }
    choice(k,p+".kind",tuple(options))
    d=obj(d,p,("kind",),options[k])
    for key,v in list(d.items()):
        q=p+"."+key
        if key=="kind": continue
        if key in ("center_m","size_m","value_m_s","mean_m_s"):
            d[key]=pair(v,q)
            if key=="size_m" and min(d[key])<=0: fail(q,"positive sizes required")
        elif key.startswith("mode_"):
            d[key]=integer(v,q,0,128)
        elif key=="periodic":
            if type(v) is not bool: fail(q,"expected boolean")
        else: d[key]=number(v,q,0,True) if key in ("sigma_m","radius_m") else number(v,q)
    if k in ("taylor_green","projection_fixture") and min(d["mode_x"],d["mode_y"])==0:
        fail(p,"both Taylor–Green modes must be positive")
    return d

@dataclass(frozen=True)
class Project:
    canonical: str
    def __post_init__(self):
        # Even direct construction goes through the same admission contract.
        d=materialize(strict_json(self.canonical))
        object.__setattr__(self,"canonical",json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False,ensure_ascii=False))
    @classmethod
    def from_dict(cls,d):
        finite_tree(d)
        return cls(json.dumps(d,ensure_ascii=False,allow_nan=False))
    def to_dict(self): return json.loads(self.canonical)
    @property
    def sha256(self): return hashlib.sha256(self.canonical.encode()).hexdigest()
    @property
    def grid(self): return GridSpec(**self.to_dict()["grid"])

def materialize(d):
    d=obj(d,"$",("schema_version","id","title","model","grid","boundary","scalars","solver","run"),
          {"fluid":None,"initial":None,"velocity":None,"body_force":{"kind":"constant","value_m_s2":[0.,0.]},
           "view":{},"extensions":{}})
    if d["schema_version"]!="1.0.0": fail("schema_version","unsupported schema")
    slug(d["id"],"id");string(d["title"],"title")
    choice(d["model"],"model",("scalar_2d","incompressible_2d"))
    g=obj(d["grid"],"grid",("nx","ny","lx_m","ly_m"))
    grid=GridSpec(**g)
    d["grid"]={"nx":grid.nx,"ny":grid.ny,"lx_m":float(grid.lx_m),"ly_m":float(grid.ly_m)}
    b=d["boundary"]=boundaries(d["boundary"],"boundary")
    bc=BoundarySpec.from_dict(b)
    if d["model"]=="incompressible_2d":
        f=obj(d["fluid"],"fluid",("density_kg_m3","nu_m2_s"))
        d["fluid"]={k:number(v,"fluid."+k,0,k=="density_kg_m3") for k,v in f.items()}
        if d["velocity"] is not None: fail("velocity","mutually exclusive with momentum")
        d["initial"]=primitive(d["initial"],"initial")
        if d["initial"]["kind"]=="poiseuille" and d["fluid"]["nu_m2_s"]==0: fail("fluid.nu_m2_s","positive viscosity required")
        if not (bc.px and bc.py) and d["fluid"]["nu_m2_s"]==0: fail("fluid.nu_m2_s","inviscid wall flow unsupported")
        initial=d["initial"]
    else:
        if d["fluid"] is not None or d["initial"] is not None: fail("model","scalar-only cannot include momentum data")
        d["velocity"]=primitive(d["velocity"] or {"kind":"zero"},"velocity")
        choice(d["velocity"]["kind"],"velocity.kind",("zero","constant","taylor_green"))
        initial=d["velocity"]
    k=initial["kind"]
    if k in ("taylor_green","shear_layer","projection_fixture") and not (bc.px and bc.py): fail("boundary","periodic vortex/shear required")
    if k in ("taylor_green","projection_fixture") and (initial["mode_x"]>(grid.nx-1)//2 or initial["mode_y"]>(grid.ny-1)//2):
        fail("initial","Taylor–Green mode exceeds resolved grid range")
    if k in ("couette","poiseuille") and not (bc.px and not bc.py): fail("boundary","x-periodic channel required")
    if k=="poiseuille" and any(b[s].get("tangential_speed_m_s",0.)!=0 for s in ("top","bottom")):
        fail("initial","Poiseuille reference requires stationary walls")
    if k=="constant":
        u,v=initial["value_m_s"]
        if (not bc.px and u!=0) or (not bc.py and v!=0): fail("velocity","nonzero wall-normal flow")
    force=obj(d["body_force"],"body_force",("kind","value_m_s2"))
    choice(force["kind"],"body_force.kind",("constant",))
    force["value_m_s2"]=pair(force["value_m_s2"],"body_force.value_m_s2")
    d["body_force"]=force
    if d["model"]=="scalar_2d" and force["value_m_s2"]!=[0.,0.]: fail("body_force","not used for prescribed velocity")
    if not isinstance(d["scalars"],list) or len(d["scalars"])>8: fail("scalars","expected at most eight fields")
    if d["model"]=="scalar_2d" and not d["scalars"]: fail("scalars","at least one field required")
    ids=set();scalars=[]
    for i,s in enumerate(d["scalars"]):
        p=f"scalars[{i}]"
        s=obj(s,p,("id","unit","diffusivity_m2_s","initial","boundary"),{"source":{"kind":"none"}})
        slug(s["id"],p+".id");string(s["unit"],p+".unit")
        if s["id"] in ids or s["id"] in ("u","v","pressure","speed","vorticity","divergence"): fail(p+".id","duplicate or reserved")
        ids.add(s["id"])
        s["diffusivity_m2_s"]=number(s["diffusivity_m2_s"],p+".diffusivity_m2_s",0)
        s["initial"]=primitive(s["initial"],p+".initial",True)
        s["boundary"]=boundaries(s["boundary"],p+".boundary",True,b)
        src=s["source"]
        if not isinstance(src,dict): fail(p+".source","expected object")
        k=choice(src.get("kind"),p+".source.kind",("none","constant","localized"))
        src=obj(src,p+".source",("kind",) if k=="none" else ("kind","value") if k=="constant" else ("kind","shape"))
        if k=="constant": src["value"]=number(src["value"],p+".source.value")
        if k=="localized": src["shape"]=primitive(src["shape"],p+".source.shape",True)
        s["source"]=src;scalars.append(s)
    d["scalars"]=scalars
    s=obj(d["solver"],"solver",("method","timestep"),{"precision":"float64","backend":"cpu","pressure":{}})
    choice(s["method"],"solver.method",("scalar_fv",) if d["model"]=="scalar_2d" else ("mac_donor_projection",))
    choice(s["precision"],"solver.precision",("float64",));choice(s["backend"],"solver.backend",("cpu",))
    t=obj(s["timestep"],"solver.timestep",("mode","max_dt_s"),{"safety":.5})
    choice(t["mode"],"solver.timestep.mode",("fixed","adaptive"))
    t["max_dt_s"]=number(t["max_dt_s"],"solver.timestep.max_dt_s",0,True)
    t["safety"]=number(t["safety"],"solver.timestep.safety",0,True)
    if t["safety"]>.8: fail("solver.timestep.safety","maximum 0.8")
    s["timestep"]=t
    p=obj(s["pressure"],"solver.pressure",(),{"method":"auto","rtol":1e-10,"atol":1e-12,"max_iterations":10000})
    choice(p["method"],"solver.pressure.method",("auto","fft","cg","direct"))
    if p["method"]=="fft" and not (bc.px and bc.py): fail("solver.pressure.method","FFT requires periodic axes")
    if p["method"]=="direct" and grid.nx*grid.ny>128*128: fail("solver.pressure.method","sparse direct baseline limited to 16384 cells")
    for key in ("rtol","atol"): p[key]=number(p[key],"solver.pressure."+key,0,True)
    integer(p["max_iterations"],"solver.pressure.max_iterations",1,100000)
    s["pressure"]=p;d["solver"]=s
    run=obj(d["run"],"run",("duration_s","sample_period_s"),{"seed":42})
    for key in ("duration_s","sample_period_s"): run[key]=number(run[key],"run."+key,0,True)
    integer(run["seed"],"run.seed",0,2**64-1);d["run"]=run
    view=obj(d["view"],"view",(),{"field":"speed","palette":"viridis","range_mode":"global","range":None})
    choice(view["field"],"view.field",tuple(ids|{"u","v","pressure","speed","vorticity","divergence"}))
    choice(view["palette"],"view.palette",("viridis","cividis","diverging"))
    choice(view["range_mode"],"view.range_mode",("fixed","global","frame"))
    if view["range"] is not None:
        view["range"]=pair(view["range"],"view.range")
        if view["range"][0]>=view["range"][1]: fail("view.range","increasing range required")
    elif view["range_mode"]=="fixed": fail("view.range","fixed range required")
    d["view"]=view
    if not isinstance(d["extensions"],dict) or any("." not in k for k in d["extensions"]): fail("extensions","namespaced keys required")
    # Omit inactive nullable fields so saved projects are portable and unambiguous.
    return {k:v for k,v in d.items() if v is not None}

def load_project(path):
    p=Path(path)
    if p.is_dir(): p=p/"project.json"
    try:
        if p.stat().st_size>2_000_000: raise ResourceError("project too large")
        return Project.from_dict(strict_json(p.read_text(encoding="utf-8")))
    except OSError as e: raise StorageError(str(e)) from e

@dataclass(frozen=True)
class ValidationIssue:
    path: str
    reason: str

def validate(project):
    try:
        if not isinstance(project,Project): Project.from_dict(project)
        return []
    except ValidationError as e:
        p,_,reason=str(e).partition(":")
        return [ValidationIssue(p,reason.strip())]

@dataclass(frozen=True)
class SolverSpec:
    method:str
    precision:str
    backend:str
    timestep_mode:str
    max_dt_s:float
    safety:float
    pressure_method:str
    pressure_rtol:float
    pressure_atol:float
    pressure_max_iterations:int
    @classmethod
    def from_project(cls,p):
        s=p.to_dict()["solver"];t=s["timestep"];q=s["pressure"]
        return cls(s["method"],s["precision"],s["backend"],t["mode"],t["max_dt_s"],t["safety"],q["method"],q["rtol"],q["atol"],q["max_iterations"])

@dataclass(frozen=True)
class RunOptions:
    duration_s:float
    sample_period_s:float
    seed:int=42
    @classmethod
    def from_project(cls,p):return cls(**p.to_dict()["run"])
