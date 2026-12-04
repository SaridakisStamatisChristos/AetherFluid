"""Acquire exact pinned platform wheels, independently confirm published SHA256."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.request
from pip._vendor.packaging.utils import parse_wheel_filename,canonicalize_name

ROOT=Path(__file__).resolve().parents[1]
GROUPS=("build","core","desktop","dev")

def prepare(output,groups=GROUPS):
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    from install import platform_catalog,requirements_for
    catalog=platform_catalog()
    with tempfile.TemporaryDirectory(prefix="aetherfluid-acquire-lock-") as tmp:
        lock=Path(tmp)/"requirements.txt";lock.write_text(requirements_for(groups,catalog),encoding="utf-8")
        subprocess.run([sys.executable,"-m","pip","download","--disable-pip-version-check","--only-binary=:all:","--require-hashes","--dest",str(output),"-r",str(lock)],check=True)
    records={};locked=[];metadata={}
    for path in sorted(output.glob("*.whl")):
        name,version,_,_=parse_wheel_filename(path.name);name=canonicalize_name(name);version=str(version)
        key=(name,version)
        if key not in metadata:
            url=f"https://pypi.org/pypi/{name}/{version}/json"
            with urllib.request.urlopen(url,timeout=40) as response:
                release=json.load(response)
            metadata[key]={x["filename"]:x["digests"]["sha256"] for x in release["urls"] if not x.get("yanked")}
        with path.open("rb") as f:digest=hashlib.file_digest(f,"sha256").hexdigest()
        if catalog.get(name,{}).get('wheel')!=path.name or catalog[name]['sha256']!=digest:raise SystemExit('wheel differs from committed platform lock')
        if metadata[key].get(path.name)!=digest:raise SystemExit("wheel not confirmed by non-yanked PyPI release metadata: "+path.name)
        records[path.name]=digest;locked.append({"name":name,"version":version,"wheel":path.name,"sha256":digest,"source":f"https://pypi.org/pypi/{name}/{version}/json"})
    if not records:raise SystemExit("no wheels acquired")
    (output/"sha256.json").write_text(json.dumps(records,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    (output/"lock.json").write_text(json.dumps({"format":1,"python":sys.version,"wheels":locked},indent=2)+"\n",encoding="utf-8")
    (output/"requirements-lock.txt").write_text("".join(f"{e['name']}=={e['version']} --hash=sha256:{e['sha256']}\n" for e in locked),encoding="utf-8")

def main():
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);a=p.parse_args()
    prepare(a.output)
if __name__=="__main__":main()
