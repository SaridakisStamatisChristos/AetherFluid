"""Headless command surface. Qt is imported only for studio."""
import argparse
from dataclasses import asdict
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import platform
from . import __version__,Project,load_project,estimate,run,open_run,resume,experiment,compare,sweep
from .experiments import NAMES,convergence
from .errors import FluidError,StorageError,ValidationError
from .storage import write_json

def doctor():
    import numpy,scipy
    from .capabilities import binary
    return {"version":__version__,"python":platform.python_version(),"numpy":numpy.__version__,
            "scipy":scipy.__version__,"backend":"cpu","precision":"float64",
            "desktop":importlib.util.find_spec("PySide6") is not None,
            "ffmpeg":binary("ffmpeg"),"ffprobe":binary("ffprobe"),"offline_runtime":True}

def parser():
    p=argparse.ArgumentParser(prog="aetherfluid");p.add_argument("--version",action="version",version=__version__)
    sub=p.add_subparsers(dest="cmd",required=True)
    for name in ("doctor","list-experiments","init","validate","run","inspect","compare","sweep","export","resume","studio","convergence","projection-preview","qualify-cavity","probe"):
        q=sub.add_parser(name);q.add_argument("--json",action="store_true")
        if name in ("validate","run","sweep","projection-preview"):q.add_argument("project")
        if name in ("inspect","compare","export","probe"):q.add_argument("run")
        if name in ("init","run","sweep","export","resume","convergence","qualify-cavity","probe"):q.add_argument("--output",required=True)
        if name=="init":
            q.add_argument("--experiment",choices=NAMES,required=True);q.add_argument("--nx",type=int,default=64)
            q.add_argument("--duration",type=float,default=.5);q.add_argument("--sample-period",type=float,default=.05)
        if name=="qualify-cavity":
            q.add_argument("--nx",type=int,default=128);q.add_argument("--duration",type=float,default=30.)
        if name=="compare":q.add_argument("--reference",required=True,choices=NAMES)
        if name=="sweep":q.add_argument("--param",required=True);q.add_argument("--values",required=True)
        if name=="export":
            q.add_argument("--kind",choices=("png","svg","mp4","scientific"),required=True)
            q.add_argument("--field");q.add_argument("--frame",type=int,default=-1);q.add_argument("--fps",default="30")
            q.add_argument("--width",type=int);q.add_argument("--height",type=int);q.add_argument("--speed",type=float,default=1.)
            q.add_argument("--hold",type=float,default=0.);q.add_argument("--caption",default="")
            q.add_argument("--start",type=float);q.add_argument("--end",type=float)
        if name=="probe":
            q.add_argument("--field",required=True);q.add_argument("--x",type=float,required=True);q.add_argument("--y",type=float,required=True)
        if name=="resume":q.add_argument("checkpoint")
        if name=="studio":q.add_argument("project",nargs="?")
        if name=="convergence":q.add_argument("--experiment",choices=("diffusion","translation","advection-diffusion","taylor-green"),required=True)
    return p

def main(argv=None):
    a=parser().parse_args(argv)
    try:
        if a.cmd=="doctor":out=doctor()
        elif a.cmd=="list-experiments":out=list(NAMES)
        elif a.cmd=="init":
            path=Path(a.output);path.mkdir(parents=True,exist_ok=False)
            p=experiment(a.experiment,nx=a.nx,duration_s=a.duration,sample_period_s=a.sample_period);write_json(path/"project.json",p.to_dict());out={"path":str(path),"sha256":p.sha256}
        elif a.cmd=="validate":
            p=load_project(a.project);out={"valid":True,"sha256":p.sha256,"estimate":asdict(estimate(p))}
        elif a.cmd=="run":
            p=load_project(a.project);result=run(p,output=a.output);out={"path":str(result.path),"status":result.status,"sha256":p.sha256,"frames":len(result.times)}
        elif a.cmd=="inspect":out=open_run(a.run).manifest
        elif a.cmd=="compare":out=compare(open_run(a.run),a.reference)
        elif a.cmd=="sweep":
            try:values=[float(v) for v in a.values.split(",")]
            except ValueError as e:raise ValidationError("invalid sweep values") from e
            results=sweep(load_project(a.project),a.param,values,output=a.output);out=[{"path":str(r.path),"sha256":r.project.sha256} for r in results]
        elif a.cmd=="resume":
            r=resume(a.checkpoint,output=a.output);out={"path":str(r.path),"status":r.status,"frames":len(r.times)}
        elif a.cmd=="convergence":out=convergence(a.experiment,output=a.output)
        elif a.cmd=="projection-preview":
            from .runtime import projection_preview
            _,_,out=projection_preview(load_project(a.project))
        elif a.cmd=="qualify-cavity":
            from .reference import qualify_cavity
            out=qualify_cavity(a.output,a.nx,a.duration)
            if not out["passed"]:
                from .errors import VerificationError
                raise VerificationError("cavity qualification failed; raw results retained")
        elif a.cmd=="probe":
            from .exports import export_probe
            path=export_probe(open_run(a.run),a.output,a.field,a.x,a.y);out={"path":str(path),"kind":"probe"}
        elif a.cmd=="export":
            from .exports import export,Timeline
            from .viz import View
            r=open_run(a.run);v=r.project.to_dict()["view"]
            view=View(a.field or v["field"],v["palette"],v["range_mode"],tuple(v["range"]) if v["range"] else None)
            timeline=Timeline(a.fps,a.start,a.end,a.speed,a.hold,a.caption)
            path=export(r,kind=a.kind,path=a.output,view=view,timeline=timeline,index=a.frame,width=a.width,height=a.height)
            out={"path":str(path),"kind":a.kind}
        else:
            from .studio import launch
            return launch(a.project)
        print(json.dumps(out,ensure_ascii=True,allow_nan=False,indent=None if a.json else 2));return 0
    except FluidError as e:
        print(json.dumps({"error":e.code,"reason":str(e)},ensure_ascii=True),file=sys.stdout if a.json else sys.stderr)
        return e.exit_code
    except (OSError,ValueError,TypeError) as e:
        print(json.dumps({"error":"storage_or_argument_error","reason":str(e)},ensure_ascii=True),file=sys.stdout if a.json else sys.stderr);return 6
    except KeyboardInterrupt:return 130
