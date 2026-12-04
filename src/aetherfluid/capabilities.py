import os
from pathlib import Path
import shutil

def binary(name):
    explicit=os.environ.get("AETHERFLUID_"+name.upper())
    if explicit:
        p=Path(explicit).expanduser()
        if p.is_file():return str(p.resolve())
        return None
    return shutil.which(name)
