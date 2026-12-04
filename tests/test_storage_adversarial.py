import json
import numpy as np
import pytest
from aetherfluid import Project,experiment,run,open_run,frame
from aetherfluid.errors import ValidationError,StorageError
from aetherfluid.model import strict_json
from aetherfluid.storage import write_json,confined,atomic,read_array
from aetherfluid.runtime import frame_hash

@pytest.mark.parametrize("text",['{"x":1,"x":2}','{"x":NaN}','{"x":Infinity}',"["*40+"0"+"]"*40])
def test_strict_json(text):
    with pytest.raises(ValidationError):strict_json(text)

def test_atomic_write_failure(tmp_path):
    path=tmp_path/"project.json";write_json(path,{"previous":True})
    def fail(f):
        f.write(b"broken");raise OSError("injected disk failure")
    with pytest.raises(OSError):atomic(path,fail)
    assert json.loads(path.read_text())=={"previous":True}
    assert sorted(p.name for p in tmp_path.iterdir())==["project.json"]

def test_traversal_and_dtype(tmp_path):
    r=run(experiment("diffusion",nx=8,duration_s=.01),output=tmp_path/"run")
    m=r.manifest;e=m["frames"][0]["fields"]["dye"];e["path"]="../outside.npy"
    m["frames_sha256"]=frame_hash(m["frames"]);write_json(r.path/"manifest.json",m)
    with pytest.raises(StorageError):open_run(r.path)
    with pytest.raises(StorageError):confined(tmp_path,"../outside")
    p=tmp_path/"object.npy";np.save(p,np.array([["object"]],dtype=object))
    from aetherfluid.storage import sha_file
    e={"path":p.name,"shape":[1,1],"dtype":"float64","sha256":sha_file(p),"bytes":p.stat().st_size}
    with pytest.raises(StorageError):read_array(tmp_path,e)

def test_zero_physics_event_schedule(tmp_path):
    p=experiment("diffusion",nx=8,duration_s=1e-8,sample_period_s=100.)
    d=p.to_dict();d["scalars"][0]["diffusivity_m2_s"]=0.
    r=run(Project.from_dict(d),output=tmp_path/"zero")
    assert r.times==(0.,1e-8)
    np.testing.assert_array_equal(frame(r,0,"dye").data,frame(r,-1,"dye").data)
