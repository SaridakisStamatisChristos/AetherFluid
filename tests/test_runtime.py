import numpy as np
import pytest
from aetherfluid import *
from aetherfluid.errors import ResourceError,ValidationError,StorageError,Cancelled

def test_roundtrip_resume(tmp_path):
    p=experiment("diffusion",nx=12,duration_s=.035,sample_period_s=.013)
    assert Project.from_dict(p.to_dict()).sha256==p.sha256
    result=run(p,output=tmp_path/"δοκιμή space")
    assert result.times==pytest.approx([0,.013,.026,.035])
    assert result.status=="completed"
    m=result.manifest
    from aetherfluid.storage import write_json
    checkpoint=result.path/"checkpoints"/"earlier.json"
    write_json(checkpoint,{"frame":1,"run_id":m["run_id"],"project_sha256":p.sha256})
    other=resume(checkpoint,output=tmp_path/"resumed")
    np.testing.assert_array_equal(frame(result,-1,"dye").data,frame(other,-1,"dye").data)
    assert m["accepted_dt_s"][m["frames"][1]["step"]:]==other.manifest["accepted_dt_s"]
    with pytest.raises(StorageError): run(p,output=result.path)
    f=result.path/m["frames"][-1]["fields"]["dye"]["path"]
    f.write_bytes(f.read_bytes()[:-1])
    with pytest.raises(StorageError): frame(result,-1,"dye")

def test_cancel(tmp_path):
    p=experiment("translation",nx=8)
    with pytest.raises(Cancelled): run(p,output=tmp_path/"cancel",cancel=lambda:True)
    result=open_run(tmp_path/"cancel")
    assert result.status=="cancelled" and result.times==(0.,)

def test_invalid_and_budget():
    p=experiment("diffusion");d=p.to_dict();d["grid"]["nx"]=True
    with pytest.raises(ValidationError): Project.from_dict(d)
    d=p.to_dict();d["grid"]["nx"]=8192;d["grid"]["ny"]=8192
    with pytest.raises(ResourceError): estimate(Project.from_dict(d))

@pytest.mark.parametrize("name",["diffusion","closed-dye","translation","advection-diffusion","cellular","projection","taylor-green","couette","poiseuille","cavity","shear-layer","vortex-dye"])
def test_fast_cases(tmp_path,name):
    p=experiment(name,nx=12,duration_s=.025,sample_period_s=.02)
    a=run(p,output=tmp_path/name)
    assert a.status=="completed"
    assert np.max(abs(frame(a,-1,"divergence").data))<=1e-8
    for s in p.to_dict()["scalars"]:
        c0=frame(a,0,s["id"]).data;c1=frame(a,-1,s["id"]).data
        assert abs(c1.sum()-c0.sum())<=1e-11*max(abs(c0.sum()),1)
        assert c1.min()>=-1e-12
