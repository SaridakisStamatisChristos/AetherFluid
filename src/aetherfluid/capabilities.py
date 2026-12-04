import os
from pathlib import Path
import shutil

def direct_chocolatey_binary(path,name):
    """Bypass Chocolatey launch shims so Popen owns the actual codec process."""
    p=Path(path)
    root=p.parent.parent
    if p.parent.name.lower()!="bin" or root.name.lower()!="chocolatey" or name not in ("ffmpeg","ffprobe"):
        return str(p)
    tools=root/"lib"/"ffmpeg"/"tools"
    if not tools.is_dir():return str(p)
    candidates=sorted({x.resolve() for x in tools.rglob(name+".exe") if x.is_file() and (x.parent.name.lower()=="bin" or x.parent==tools)})
    if len(candidates)==1:return str(candidates[0])
    # Don't guess between multiple installations. Explicit path remains available.
    return str(p)

def binary(name):
    explicit=os.environ.get("AETHERFLUID_"+name.upper())
    if explicit:
        p=Path(explicit).expanduser()
        if p.is_file():return direct_chocolatey_binary(p.resolve(),name) if os.name=="nt" else str(p.resolve())
        return None
    path=shutil.which(name)
    return direct_chocolatey_binary(path,name) if path and os.name=="nt" else path
