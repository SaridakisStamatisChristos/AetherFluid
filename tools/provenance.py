"""Inventory actual installed distributions and license files; no guessed license approval."""
import hashlib
import importlib.metadata as md
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys

def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    components=[]
    for d in sorted(md.distributions(),key=lambda d:d.metadata["Name"].lower()):
        name=d.metadata["Name"];version=d.version
        licenses=[]
        for f in d.files or []:
            if "license" in str(f).lower() or "copying" in str(f).lower() or "notice" in str(f).lower():
                p=Path(d.locate_file(f))
                if p.is_file() and p.stat().st_size<=2**20:
                    digest=hashlib.sha256(p.read_bytes()).hexdigest()
                    target=out/"licenses"/name/(digest[:12]+"-"+p.name)
                    target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
                    licenses.append({"source":str(f),"sha256":digest,"copied":str(target.relative_to(out))})
        components.append({"name":name,"version":version,"type":"library","purl":f"pkg:pypi/{name.lower() }@{version}",
             "declared_license_expression":d.metadata.get("License-Expression"),"declared_license":d.metadata.get("License"),
             "license_classifiers":[x for x in d.metadata.get_all("Classifier",[]) if x.startswith("License ::")],
             "license_files":licenses,"review":"UNVERIFIED","source":f"https://pypi.org/project/{name}/{version}/"})
    binaries={}
    for name in ("ffmpeg","ffprobe"):
        path=shutil.which(name)
        if path:
            binaries[name]={"path":path,"version_and_configuration":subprocess.check_output([path,"-version"],text=True,errors="replace"),
                            "sha256":hashlib.file_digest(open(path,"rb"),"sha256").hexdigest()}
    manifest={"platform":platform.platform(),"python":sys.version,"components":components,"external_binaries":binaries,
              "notice":"Actual distribution metadata, not a legal compatibility decision."}
    (out/"installed-dependencies.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding="utf-8")
    sbom={"bomFormat":"CycloneDX","specVersion":"1.5","version":1,"components":[{k:c[k] for k in ("name","version","type","purl")} for c in components]}
    (out/"sbom.cdx.json").write_text(json.dumps(sbom,indent=2),encoding="utf-8")
if __name__=="__main__":main()
