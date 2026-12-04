"""Prepare a per-platform wheelhouse and record real SHA256 for offline installation."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

def main():
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];a.output.mkdir(parents=True,exist_ok=False)
    args=[]
    for name in ("build","core","desktop","dev"):args+=["-r",str(root/"requirements"/(name+".txt"))]
    subprocess.run([sys.executable,"-m","pip","download","--only-binary=:all:","--dest",str(a.output),*args],check=True)
    records={p.name:hashlib.file_digest(p.open("rb"),"sha256").hexdigest() for p in sorted(a.output.glob("*.whl"))}
    (a.output/"sha256.json").write_text(json.dumps(records,indent=2,sort_keys=True)+"\n",encoding="utf-8")
if __name__=="__main__":main()
