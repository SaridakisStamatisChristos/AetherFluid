"""Assert real Linux network isolation and unprivileged workspace before full smoke."""
import json
import os
from pathlib import Path
import runpy
import sys

def main():
    out=Path(sys.argv[1]).resolve()
    outer_net=sys.argv[2]
    uid,gid=map(int,sys.argv[3:5])
    inner_net=os.readlink("/proc/self/ns/net")
    home=Path.home()
    assert uid != 0 and os.geteuid()==uid and os.getegid()==gid, "wrong privilege boundary"
    assert inner_net!=outer_net, "network namespace was not isolated"
    interfaces=sorted(p.name for p in Path("/sys/class/net").iterdir())
    # sysfs may reflect the mount's namespace rather than the process's.
    # /proc/net/dev is explicitly resolved in this process's network namespace.
    network_devices=[line.split(":",1)[0].strip() for line in Path("/proc/net/dev").read_text().splitlines()[2:]]
    assert network_devices==["lo"], f"unexpected network devices: {network_devices}"
    assert home.is_dir() and home.stat().st_uid==uid and os.access(home,os.W_OK), "offline home must be runner-owned and writable"
    assert Path(os.environ["MPLCONFIGDIR"]).is_relative_to(home)
    out.mkdir(parents=True,exist_ok=True)
    evidence={"uid":uid,"gid":gid,"home":str(home),"outer_network_namespace":outer_net,
              "inner_network_namespace":inner_net,"network_devices":network_devices,
              "sysfs_interfaces_observed":interfaces,"revision":os.environ.get("AETHERFLUID_GIT_REVISION") or os.environ.get("GITHUB_SHA"),
              "full_smoke_completed":False}
    proof=out/"isolation.json"
    proof.write_text(json.dumps(evidence,indent=2),encoding="utf-8")
    print("Verified unprivileged isolated network namespace and writable home",flush=True)
    script=Path(__file__).with_name("qualification_smoke.py")
    sys.argv=[str(script),str(out)]
    runpy.run_path(str(script),run_name="__main__")
    evidence["full_smoke_completed"]=True
    proof.write_text(json.dumps(evidence,indent=2),encoding="utf-8")

if __name__=="__main__":main()
