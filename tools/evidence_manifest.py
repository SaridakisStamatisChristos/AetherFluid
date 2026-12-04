"""Content-addressed evidence inventory, never promotes an unexecuted requirement."""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import xml.etree.ElementTree as ET

def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def main():
    root=Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=True)
    revision=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    if revision!=os.environ["AETHERFLUID_GIT_REVISION"]:raise RuntimeError("evidence checkout mismatch")
    tracked=subprocess.check_output(["git","ls-files","-z"]).decode().split("\0")
    files={p:sha(Path(p)) for p in tracked if p and Path(p).is_file()}
    artifacts={str(p.relative_to(root)).replace(os.sep,"/"):{"bytes":p.stat().st_size,"sha256":sha(p)} for p in sorted(root.rglob("*")) if p.is_file() and p.name!="evidence.json"}
    tests=None
    if (root/"tests.xml").is_file():
        suites=ET.parse(root/"tests.xml").getroot()
        cases=list(suites.iter("testcase"))
        tests={"tests":len(cases),"failures":sum(c.find("failure") is not None for c in cases),"errors":sum(c.find("error") is not None for c in cases),"skipped":sum(c.find("skipped") is not None for c in cases)}
    result={"revision":revision,"run_id":os.environ.get("GITHUB_RUN_ID"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"job":os.environ.get("GITHUB_JOB"),
            "platform":platform.platform(),"python":sys.version,"tests":tests,"tracked_sha256":files,"artifact_sha256":artifacts,
            "note":"Inventory only. Consult workflow job outcomes and individual acceptance gates; artifact existence is not approval."}
    (root/"evidence.json").write_text(json.dumps(result,indent=2,sort_keys=True),encoding="utf-8")
if __name__=="__main__":main()
