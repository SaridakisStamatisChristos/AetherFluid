"""Stored-data PNG/SVG/scientific bundle and verified local FFmpeg encoding."""
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
import json
import math
import os
import shutil
import subprocess
import tempfile
import numpy as np
from .errors import ValidationError,StorageError,CapabilityError,VerificationError,Cancelled
from .runtime import frame,open_run
from .storage import atomic,write_json,sha_file
from .viz import View,scene,range_for

@dataclass(frozen=True)
class Timeline:
    fps:str="30"
    start_s:float|None=None
    end_s:float|None=None
    speed:float=1.
    hold_s:float=0.
    caption:str=""

def timeline_plan(result,timeline):
    fps=Fraction(timeline.fps)
    if fps<=0 or fps>120 or not math.isfinite(timeline.speed) or timeline.speed<=0 or not math.isfinite(timeline.hold_s) or timeline.hold_s<0:
        raise ValidationError("invalid timeline parameters")
    times=np.array(result.times);start=times[0] if timeline.start_s is None else timeline.start_s
    end=times[-1] if timeline.end_s is None else timeline.end_s
    if not np.isfinite([start,end]).all() or not times[0]<=start<=end<=times[-1]: raise ValidationError("invalid timeline bounds")
    count=max(1,int(math.ceil(((end-start)/timeline.speed+timeline.hold_s)*float(fps)-1e-10)))
    if count>18000: raise ValidationError("timeline frame budget exceeded")
    plan=[]
    for i in range(count):
        t=min(end,start+i/float(fps)*timeline.speed)
        j=int(np.argmin(abs(times-t)))
        plan.append({"output_frame":i,"requested_time_s":float(t),"source_index":j,"source_time_s":float(times[j])})
    return fps,plan

def image_export(result,path,view,index=-1,width=2400,height=1600,dpi=150):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    if not 64<=width<=4096 or not 64<=height<=4096 or not 50<=dpi<=600: raise ValidationError("invalid render dimensions")
    path=Path(path);kind=path.suffix.lower()[1:]
    if kind not in ("png","svg"): raise ValidationError("expected PNG or SVG extension")
    if path.exists(): raise StorageError("output exists")
    fig,_=scene(result,index,view)
    fig.set_size_inches(width/dpi,height/dpi);fig.set_dpi(dpi);FigureCanvasAgg(fig)
    if kind=="svg":
        from matplotlib import rc_context
        with rc_context({"svg.fonttype":"none"}):
            atomic(path,lambda f:fig.savefig(f,format=kind,dpi=dpi))
    else: atomic(path,lambda f:fig.savefig(f,format=kind,dpi=dpi))
    write_json(path.with_suffix(path.suffix+".json"),{"kind":kind,"project_sha256":result.project.sha256,
             "source_frame":index%len(result.times),"source_time_s":result.times[index],"field":view.field,
             "width":width,"height":height,"sha256":sha_file(path)})
    return path

def video_export(result,path,view,timeline,width=1920,height=1080,cancel=None,on_progress=None):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from .capabilities import binary
    ffmpeg=binary("ffmpeg");ffprobe=binary("ffprobe")
    if not ffmpeg or not ffprobe: raise CapabilityError("local ffmpeg and ffprobe required")
    if width%2 or height%2 or not 64<=width<=4096 or not 64<=height<=4096:raise ValidationError("even bounded video dimensions required")
    path=Path(path)
    if path.suffix.lower()!=".mp4" or path.exists(): raise StorageError("new .mp4 output required")
    fps,plan=timeline_plan(result,timeline)
    path.parent.mkdir(parents=True,exist_ok=True)
    limits=range_for(result,view) if view.range_mode!="frame" else None
    fd,tmp=tempfile.mkstemp(suffix=".mp4",dir=path.parent);os.close(fd)
    proc=None
    try:
        with tempfile.TemporaryFile() as logs:
            args=[ffmpeg,"-v","error","-nostdin","-y","-f","rawvideo","-pix_fmt","rgba","-s",f"{width}x{height}",
                  "-r",str(fps),"-i","pipe:0","-an","-c:v","libx264","-pix_fmt","yuv420p","-threads","2",tmp]
            proc=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=logs)
            last=None;payload=None
            for p in plan:
                if cancel and cancel(): raise Cancelled("video export cancelled")
                i=p["source_index"]
                if i!=last:
                    from dataclasses import replace
                    fig,_=scene(result,i,replace(view,caption=timeline.caption or view.caption),limits)
                    fig.set_size_inches(width/100,height/100);fig.set_dpi(100)
                    canvas=FigureCanvasAgg(fig);canvas.draw();payload=bytes(canvas.buffer_rgba());last=i
                proc.stdin.write(payload)
                if on_progress:on_progress(p["output_frame"]+1,len(plan))
            proc.stdin.close()
            if proc.wait(timeout=120)!=0:
                logs.seek(0);raise VerificationError("FFmpeg failed: "+logs.read(4096).decode(errors="replace"))
        meta=json.loads(subprocess.check_output([ffprobe,"-v","error","-count_frames","-select_streams","v:0","-show_streams","-of","json",tmp],timeout=120))
        stream=meta["streams"][0]
        duration=float(stream["duration"])
        if (stream["width"],stream["height"])!=(width,height) or Fraction(stream["avg_frame_rate"])!=fps or int(stream["nb_read_frames"])!=len(plan) or abs(duration-len(plan)/float(fps))>1/float(fps)+1e-9:
            raise VerificationError("ffprobe video contract mismatch")
        if cancel and cancel():raise Cancelled("video export cancelled")
        os.replace(tmp,path)
        write_json(path.with_suffix(".mp4.json"),{"kind":"mp4","project_sha256":result.project.sha256,
                   "field":view.field,"fps":str(fps),"width":width,"height":height,"frames":plan,"sha256":sha_file(path),
                   "ffprobe":{k:stream[k] for k in ("width","height","avg_frame_rate","nb_read_frames","duration")}})
        return path
    except BrokenPipeError as e:raise VerificationError("FFmpeg closed input unexpectedly") from e
    finally:
        if proc is not None:
            # Close stdin first: a wrapper and its encoder can exit together on EOF.
            if proc.stdin is not None and not proc.stdin.closed:
                try:proc.stdin.close()
                except OSError:pass
            if proc.poll() is None:
                try:proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    if os.name=="nt":
                        # Only this owned process tree, never other FFmpeg sessions.
                        taskkill=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"taskkill.exe"
                        if taskkill.is_file():
                            subprocess.run([str(taskkill),"/PID",str(proc.pid),"/T","/F"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10,check=False)
                    if proc.poll() is None:proc.kill()
                    proc.wait(timeout=10)
        if os.path.exists(tmp):os.unlink(tmp)

def scientific_export(result,path):
    path=Path(path)
    if path.exists(): raise StorageError("scientific bundle must be new")
    path.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(tempfile.mkdtemp(prefix=".bundle-",dir=path.parent))
    try:
        for i,f in enumerate(result.manifest["frames"]):
            for field,e in f["fields"].items():
                frame(result,i,field) # verifies metadata, payload and hash before copy
                from .storage import confined
                dst=confined(staging,e["path"]);dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(confined(result.path,e["path"]),dst)
                if sha_file(dst)!=e["sha256"]: raise VerificationError("copied field hash mismatch")
        for f in ("project.json","diagnostics.csv","steps.csv","frames/index.json"):
            dst=staging/f;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(result.path/f,dst)
        write_json(staging/"manifest.json",result.manifest)
        from .exchange import write_exchange,open_exchange
        write_exchange(result,staging)
        open_exchange(staging)
        os.rename(staging,path)
        return path
    finally:
        if staging.exists():shutil.rmtree(staging)

def export(result,*,kind,path,view=None,timeline=None,index=-1,width=None,height=None,cancel=None,on_progress=None):
    d=result.project.to_dict()["view"]
    view=view or View(d["field"],d["palette"],d["range_mode"],tuple(d["range"]) if d["range"] else None)
    if kind in ("png","svg"):
        if Path(path).suffix.lower()!="."+kind:raise ValidationError("output suffix does not match kind")
        return image_export(result,path,view,index,width or 2400,height or 1600)
    if kind=="mp4":return video_export(result,path,view,timeline or Timeline(),width or 1920,height or 1080,cancel,on_progress)
    if kind=="scientific":return scientific_export(result,path)
    raise ValidationError("unsupported export kind")

def export_probe(result,path,field,x,y):
    """Export a time series at the declared physical point using the shared probe."""
    from .viz import probe
    from .runtime import write_csv
    path=Path(path)
    if path.suffix.lower()!=".csv" or path.exists():raise StorageError("new .csv output required")
    rows=[]
    for i in range(len(result.times)):
        d=probe(result,i,field,x,y)
        rows.append({"time_s":d["time_s"],"field":field,"unit":d["unit"],"value":d["value"],
                     "requested_x_m":x,"requested_y_m":y,"sample_x_m":d["sample_m"][0],"sample_y_m":d["sample_m"][1],"method":d["method"]})
    write_csv(path,rows);return path
