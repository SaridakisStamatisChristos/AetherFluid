"""Project-owned venv installer; verified locked wheel acquisition and offline install."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import venv
from pip._vendor.packaging.utils import canonicalize_name,parse_wheel_filename

ROOT=Path(__file__).resolve().parents[1]
MARKER="AetherFluid local environment\n"
def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def verify_wheelhouse(root):
    root=root.resolve()
    manifest=json.loads((root/"sha256.json").read_text(encoding="utf-8"))
    lock=json.loads((root/"lock.json").read_text(encoding="utf-8"))
    actual={p.name for p in root.glob("*.whl")}
    if not actual or actual!=set(manifest) or lock.get("format")!=1:raise SystemExit("wheelhouse inventory mismatch")
    entries={}
    for e in lock["wheels"]:
        name,version,_,_=parse_wheel_filename(e["wheel"]);name=canonicalize_name(name)
        if e["name"]!=name or e["version"]!=str(version) or name in entries or manifest.get(e["wheel"])!=e["sha256"]:
            raise SystemExit("wheel lock identity mismatch")
        if e["source"]!=f"https://pypi.org/pypi/{name}/{version}/json":raise SystemExit("wheel lock source mismatch")
        entries[name]=e
    if {e["wheel"] for e in entries.values()}!=actual:raise SystemExit("wheel lock coverage mismatch")
    for name,digest in manifest.items():
        p=root/name
        if p.is_symlink() or p.parent!=root or sha(p)!=digest:raise SystemExit("wheelhouse checksum mismatch: "+name)
    return entries

def platform_catalog():
    if platform.machine().lower() not in ("x86_64","amd64") or sys.platform not in ("linux","win32"):
        raise SystemExit("no qualified wheel lock for this platform")
    key=f"{sys.platform}-{sys.version_info.major}{sys.version_info.minor}"
    path=ROOT/"requirements"/"locks"/(key+".json")
    if not path.is_file():raise SystemExit("no qualified wheel lock for this Python version")
    raw=json.loads(path.read_text(encoding="utf-8"));entries={}
    for wheel,digest in raw["wheels"].items():
        name,version,_,_=parse_wheel_filename(wheel);name=canonicalize_name(name)
        entries[name]={"name":name,"version":str(version),"wheel":wheel,"sha256":digest,"source":f"https://pypi.org/pypi/{name}/{version}/json"}
    return entries

def requirements_for(groups,entries):
    rows=[]
    for group in groups:
        for line in (ROOT/"requirements"/(group+".txt")).read_text(encoding="utf-8").splitlines():
            line=line.strip()
            if not line or line.startswith("#"):continue
            name,version=line.split("==",1);name=canonicalize_name(name)
            e=entries.get(name)
            if not e or e["version"]!=version:raise SystemExit("missing required locked wheel: "+line)
            rows.append(f"{name}=={version} --hash=sha256:{e['sha256']}\n")
    return "".join(dict.fromkeys(rows))

def owned(target):
    marker=target/".aetherfluid-owned"
    return not marker.is_symlink() and marker.is_file() and marker.read_text(encoding="utf-8")==MARKER

def install(target,wheelhouse,groups):
    entries=verify_wheelhouse(wheelhouse);catalog=platform_catalog()
    if any(catalog.get(name)!=e for name,e in entries.items()):raise SystemExit('wheelhouse does not match repository platform lock')
    requirements=requirements_for(groups,entries)
    if not target.exists():
        target.mkdir(exist_ok=False)
        (target/".aetherfluid-owned").write_text(MARKER,encoding="utf-8")
    if not owned(target):raise SystemExit("refusing unowned .venv")
    py=target/("Scripts/python.exe" if sys.platform=="win32" else "bin/python")
    if not py.is_file():venv.EnvBuilder(with_pip=True).create(target)
    subprocess.run([str(py),"-c",f"import sys; assert sys.version_info[:2]=={sys.version_info[:2]!r}, 'venv Python mismatch'"],check=True)
    flags=["--disable-pip-version-check","--only-binary=:all:","--no-index","--find-links",str(wheelhouse.resolve()),"--require-hashes"]
    with tempfile.TemporaryDirectory(prefix="aetherfluid-lock-") as tmp:
        lock=Path(tmp)/"requirements.txt";lock.write_text(requirements,encoding="utf-8")
        subprocess.run([str(py),"-m","pip","install",*flags,"-r",str(lock)],check=True)
    subprocess.run([str(py),"-m","pip","install","--disable-pip-version-check","--no-index","--no-build-isolation","--no-deps",str(ROOT)],check=True)
    subprocess.run([str(py),"-m","pip","check"],check=True)
    subprocess.run([str(py),"-m","aetherfluid","doctor","--json"],check=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--core-only",action="store_true");p.add_argument("--dev",action="store_true")
    p.add_argument("--offline-wheelhouse",type=Path);p.add_argument("--uninstall",action="store_true")
    a=p.parse_args()
    target=ROOT/".venv"
    if target.is_symlink() or target.resolve().parent!=ROOT:raise SystemExit("refusing redirected environment")
    if a.uninstall:
        if not owned(target):raise SystemExit("no project-owned environment")
        shutil.rmtree(target);return
    if sys.version_info[:2] not in ((3,11),(3,12)):raise SystemExit("Python 3.11 or 3.12 required")
    if target.exists() and not owned(target):raise SystemExit("refusing unowned .venv")
    groups=["build","core"]+([] if a.core_only else ["desktop"])+(["dev"] if a.dev else [])
    if a.offline_wheelhouse:
        install(target,a.offline_wheelhouse,groups)
    else:
        from wheelhouse import prepare
        with tempfile.TemporaryDirectory(prefix="aetherfluid-acquisition-") as tmp:
            wheelhouse=Path(tmp)/"wheels";prepare(wheelhouse,groups);install(target,wheelhouse,groups)
if __name__=="__main__":main()
