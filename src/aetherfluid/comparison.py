"""Compare committed diagnostics at common physical times without extrapolation."""
import csv
import numpy as np
from .errors import ValidationError

def aligned_diagnostics(first,second,metric):
    def read(result):
        with (result.path/"diagnostics.csv").open(newline="",encoding="utf-8") as f:
            rows=list(csv.DictReader(f))
        # Ignore a concurrently written future row not in the captured manifest.
        rows=rows[:len(result.times)]
        try:
            t=np.array([float(x["time_s"]) for x in rows]);v=np.array([float(x[metric]) for x in rows])
        except (KeyError,ValueError) as e:raise ValidationError("metric not available in both runs") from e
        if not len(t) or not np.isfinite(t).all() or not np.isfinite(v).all() or np.any(np.diff(t)<=0) or tuple(t)!=result.times:
            raise ValidationError("diagnostic timeline does not match stored frames")
        return t,v
    if metric.endswith(".mass"):
        key=metric[:-5]
        units=[{s["id"]:s["unit"] for s in r.project.to_dict()["scalars"]}.get(key) for r in (first,second)]
        if units[0] is None or units[0]!=units[1]:raise ValidationError("incompatible scalar units")
    a,b=read(first);c,d=read(second);lo=max(a[0],c[0]);hi=min(a[-1],c[-1])
    if hi<lo:raise ValidationError("no overlapping physical time")
    times=np.unique(np.r_[a[(a>=lo)&(a<=hi)],c[(c>=lo)&(c<=hi)]])
    return {"metric":metric,"time_s":times.tolist(),"values":[np.interp(times,a,b).tolist(),np.interp(times,c,d).tolist()],
            "labels":[r.project.to_dict()["title"]+" · "+r.manifest["run_id"][:8] for r in (first,second)],
            "interpolation":"piecewise linear diagnostics; no extrapolation"}
