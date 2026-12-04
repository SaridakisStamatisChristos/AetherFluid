"""Confined, bounded, checksummed array and atomic JSON persistence."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import numpy as np
from .errors import StorageError, ResourceError
from .model import strict_json

MAX_FILE=512*1024*1024

def confined(root,relative):
    root=Path(root).resolve()
    p=Path(relative)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise StorageError("unconfined relative path")
    target=root/p
    if not target.resolve().is_relative_to(root):
        raise StorageError("path escapes bundle")
    for item in (target,*target.parents):
        if item==root: break
        if item.is_symlink(): raise StorageError("symlinks unsupported in bundles")
    return target

def sha_file(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def atomic(path,writer):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix="."+path.name+".",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as stream:
            writer(stream);stream.flush();os.fsync(stream.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def write_json(path,d):
    atomic(path,lambda f:f.write((json.dumps(d,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+"\n").encode()))

def read_json(path,max_bytes=16*1024*1024):
    path=Path(path)
    if path.stat().st_size>max_bytes: raise ResourceError("metadata file too large")
    # run manifests may exceed the smaller project JSON limit
    def pairs(items):
        d={}
        for k,v in items:
            if k in d: raise StorageError("duplicate metadata key")
            d[k]=v
        return d
    try:
        return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=pairs,
                          parse_constant=lambda x: (_ for _ in ()).throw(StorageError("nonfinite metadata")))
    except (ValueError,RecursionError) as e: raise StorageError(str(e)) from e

def write_array(root,relative,a,location,unit):
    if a.dtype!=np.dtype("float64") or a.ndim!=2 or not np.isfinite(a).all():
        raise StorageError("invalid scientific array")
    path=confined(root,relative)
    atomic(path,lambda f:np.save(f,np.asarray(a,dtype="<f8"),allow_pickle=False))
    return {"path":relative,"shape":list(a.shape),"dtype":"float64","location":location,"unit":unit,
            "bytes":path.stat().st_size,"sha256":sha_file(path)}

def read_array(root,entry,shape=None):
    p=confined(root,entry["path"])
    size=p.stat().st_size
    if size!=entry["bytes"] or size>MAX_FILE or size<16:
        raise StorageError("array size mismatch or exceeds limit")
    if sha_file(p)!=entry["sha256"]: raise StorageError("array checksum mismatch")
    with p.open("rb") as f:
        ver=np.lib.format.read_magic(f)
        if ver==(1,0): dims,order,dtype=np.lib.format.read_array_header_1_0(f,max_header_size=10000)
        elif ver==(2,0): dims,order,dtype=np.lib.format.read_array_header_2_0(f,max_header_size=10000)
        else: raise StorageError("unsupported NPY header version")
        if dtype!=np.dtype("<f8") or len(dims)!=2 or list(dims)!=entry["shape"] or entry["dtype"]!="float64":
            raise StorageError("array header/type mismatch")
        if shape is not None and tuple(dims)!=tuple(shape): raise StorageError("array grid mismatch")
        if any(n<1 or n>8193 for n in dims) or dims[0]*dims[1]*8!=size-f.tell():
            raise StorageError("array payload length mismatch")
        f.seek(0);a=np.load(f,allow_pickle=False,max_header_size=10000)
    if not np.isfinite(a).all(): raise StorageError("nonfinite scientific field")
    a.setflags(write=False)
    return a
