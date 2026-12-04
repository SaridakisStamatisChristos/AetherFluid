"""Native project-owned venv installer; strict offline wheelhouse verification."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import venv

ROOT=Path(__file__).resolve().parents[1]
def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def verify_wheelhouse(root):
    root=root.resolve()
    manifest=json.loads((root/"sha256.json").read_text(encoding="utf-8"))
    actual={p.name for p in root.glob("*.whl")}
    if not actual or actual!=set(manifest):raise SystemExit("wheelhouse inventory mismatch")
    for name,digest in manifest.items():
        p=root/name
        if p.is_symlink() or p.parent!=root or sha(p)!=digest:raise SystemExit("wheelhouse checksum mismatch: "+name)
def main():
    p=argparse.ArgumentParser();p.add_argument("--core-only",action="store_true");p.add_argument("--dev",action="store_true")
    p.add_argument("--offline-wheelhouse",type=Path);p.add_argument("--uninstall",action="store_true")
    a=p.parse_args()
    target=ROOT/".venv";marker=target/".aetherfluid-owned"
    if target.is_symlink():raise SystemExit("refusing symlink environment")
    if a.uninstall:
        if not marker.is_file():raise SystemExit("no project-owned environment")
        shutil.rmtree(target);return
    if sys.version_info[:2] not in ((3,11),(3,12)):raise SystemExit("Python 3.11 or 3.12 required")
    if target.exists() and not marker.exists():raise SystemExit("refusing unowned .venv")
    if a.offline_wheelhouse:verify_wheelhouse(a.offline_wheelhouse)
    if not target.exists():
        venv.EnvBuilder(with_pip=True).create(target)
        marker.write_text("AetherFluid local environment\n",encoding="utf-8")
    py=target/("Scripts/python.exe" if sys.platform=="win32" else "bin/python")
    subprocess.run([str(py),"-c","import sys; assert sys.version_info[:2] in ((3,11),(3,12))"],check=True)
    flags=["--disable-pip-version-check","--only-binary=:all:"]
    if a.offline_wheelhouse:flags+=["--no-index","--find-links",str(a.offline_wheelhouse.resolve())]
    groups=["build","core"]+([] if a.core_only else ["desktop"])+(["dev"] if a.dev else [])
    args=[]
    for group in groups:args+=["-r",str(ROOT/"requirements"/(group+".txt"))]
    subprocess.run([str(py),"-m","pip","install",*flags,*args],check=True)
    buildflags=["--no-index"] if a.offline_wheelhouse else []
    subprocess.run([str(py),"-m","pip","install","--disable-pip-version-check",*buildflags,"--no-build-isolation","--no-deps",str(ROOT)],check=True)
    subprocess.run([str(py),"-m","aetherfluid","doctor","--json"],check=True)
if __name__=="__main__":main()
