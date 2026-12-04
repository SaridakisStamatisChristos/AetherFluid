"""Measured workload harness using production kernels, no hard-coded performance results."""
import argparse
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
import numpy as np
import scipy
from aetherfluid import experiment
from aetherfluid.model import BoundarySpec
from aetherfluid.numerics.mac import divergence,energy
from aetherfluid.numerics.momentum import init_velocity,momentum_rhs,predictor
from aetherfluid.numerics.projection import project
from aetherfluid.numerics.transport import scalar_step,initial_scalar,outgoing_rate
from aetherfluid.numerics.timestep import choose_dt
from aetherfluid.storage import write_json

def rss():
    try:
        import resource
        x=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(x*(1 if sys.platform=="darwin" else 1024)),"ru_maxrss process peak"
    except ImportError:
        import ctypes
        from ctypes import wintypes
        class Memory(ctypes.Structure):
            _fields_=[("cb",wintypes.DWORD),("PageFaultCount",wintypes.DWORD)]+[(k,ctypes.c_size_t) for k in ("PeakWorkingSetSize","WorkingSetSize","QuotaPeakPagedPoolUsage","QuotaPagedPoolUsage","QuotaPeakNonPagedPoolUsage","QuotaNonPagedPoolUsage","PagefileUsage","PeakPagefileUsage")]
        m=Memory();m.cb=ctypes.sizeof(m)
        process=ctypes.windll.kernel32.GetCurrentProcess()
        if not ctypes.windll.psapi.GetProcessMemoryInfo(process,ctypes.byref(m),m.cb):return None,"unavailable"
        return int(m.PeakWorkingSetSize),"GetProcessMemoryInfo peak working set"

def workload(name,n,steps):
    p=experiment("diffusion" if name=="scalar" else "taylor-green",nx=n);d=p.to_dict();g=p.grid;b=BoundarySpec(True,True)
    u,v=init_velocity(d,g,b)
    dtlog=[];e0=energy(u,v,g,b);maxdiv=0.;masserror=0.
    if name=="scalar":
        s=d["scalars"][0];c=initial_scalar(s["initial"],g,b);src=np.zeros_like(c);m0=float(c.sum())
    start=time.perf_counter()
    for i in range(steps):
        if name=="scalar":
            rate=outgoing_rate(u,v,g,s);dt=.5/rate
            c,stats=scalar_step(c,u,v,g,s,src,dt)
            masserror=max(masserror,abs(float(c.sum())-m0)/max(abs(m0),1.))
        else:
            ru,rv,rate=momentum_rhs(u,v,g,b,d["fluid"]["nu_m2_s"])
            dt=.5/rate;up,vp=predictor(u,v,g,b,(ru,rv),[0.,0.],dt)
            u,v,_,stats=project(up,vp,g,b,1.,dt,d["solver"]["pressure"])
            maxdiv=max(maxdiv,stats["divergence_linf"])
        dtlog.append(dt)
    elapsed=time.perf_counter()-start
    return {"seconds":elapsed,"seconds_per_step":elapsed/steps,"physical_time":sum(dtlog),"max_divergence":maxdiv,"relative_mass_error":masserror,
            "energy_initial":e0,"energy_final":energy(u,v,g,b)}

def main():
    a=argparse.ArgumentParser();a.add_argument("--output",required=True);a.add_argument("--quick",action="store_true")
    args=a.parse_args();out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
    rows=[]
    for kind,n,steps in [("scalar",128,1000),("flow",128,500)]+[(k,n,100) for k in ("scalar","flow") for n in (64,128,256,512)]:
        actual_steps=min(steps,10) if args.quick else steps
        before,method=rss()
        for _ in range(3):workload(kind,n,min(actual_steps,10))
        samples=[workload(kind,n,actual_steps) for _ in range(10)]
        values=np.array([s["seconds_per_step"] for s in samples])
        after,_=rss()
        rows.append({"kind":kind,"n":n,"steps":actual_steps,"warmups":3,"batches":samples,"median_ms":float(np.median(values)*1e3),
            "p95_ms":float(np.quantile(values,.95)*1e3),"min_ms":float(values.min()*1e3),"max_ms":float(values.max()*1e3),
            "process_peak_rss_before":before,"process_peak_rss_after":after,"rss_method":method,
            "passed_invariants":all(s["max_divergence"]<=1e-8 and s["relative_mass_error"]<=1e-11 for s in samples)})
    cpu=platform.processor()
    if sys.platform.startswith("linux") and Path("/proc/cpuinfo").exists():
        cpu=next((x.split(":",1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")),cpu)
    meta={"command":sys.argv,"revision":os.environ.get("AETHERFLUID_GIT_REVISION") or os.environ.get("GITHUB_SHA"),"platform":platform.platform(),"cpu":cpu,"logical_cores":os.cpu_count(),
          "python":sys.version,"numpy":np.__version__,"scipy":scipy.__version__,"threads":{k:os.environ.get(k) for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS")},
          "quick":args.quick,"workloads":rows,"note":"Measured production-kernel batches, excludes frame storage. Peak RSS is cumulative process peak, not isolated incremental memory. No cross-machine speedup claim."}
    write_json(out/"measurements.json",meta)
    if not all(r["passed_invariants"] for r in rows):raise SystemExit(4)
if __name__=="__main__":main()
