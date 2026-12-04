"""Versioned offline field-series interchange; no sibling compatibility claims."""
from pathlib import Path
from .runtime import open_run,frame
from .model import BoundarySpec
from .storage import read_json,write_json,confined
from .errors import StorageError
from . import __version__

def envelope(result):
    p=result.project;g=p.grid;b=BoundarySpec.from_dict(p.to_dict()["boundary"])
    fields=[]
    for k,e in result.manifest["frames"][0]["fields"].items():
        fields.append({"id":k,"unit":e["unit"],"location":e["location"],"shape":e["shape"],"dtype":"<f8",
                      "periodic_endpoint_duplicate":(e["location"]=="x_face" and b.px) or (e["location"]=="y_face" and b.py)})
    return {"schema_version":"1.0.0","kind":"aether.scientific.field_series","producer":{"name":"AetherFluid","version":__version__},
            "run_id":result.manifest["run_id"],"project_sha256":p.sha256,
            "coordinate_system":{"axes":["x","y"],"handedness":"right-handed xy, +z out of plane","length_unit":"m","time_unit":"s"},
            "grid":{"shape_cells":[g.ny,g.nx],"array_axes":["y","x"],"origin_m":[0.,0.],"spacing_m":[g.dx,g.dy],
                    "periodic_axes":[a for a,on in (("x",b.px),("y",b.py)) if on]},
            "fields":fields,"frames_index":"frames/index.json","diagnostics":"diagnostics.csv","provenance":"provenance.json",
            "pressure_gauge":"zero_mean","per_unit_depth":True}

def write_exchange(result,root):
    write_json(Path(root)/"exchange.json",envelope(result))
    m=result.manifest
    write_json(Path(root)/"provenance.json",{k:m[k] for k in ("run_id","project_sha256","versions","environment","seed","backend","precision","frames_sha256","scope")})

def open_exchange(path):
    root=Path(path);r=open_run(root)
    e=read_json(confined(root,"exchange.json"))
    expected=envelope(r)
    # Producer version may differ across compatible patches. Everything scientific must match.
    if e.get("producer",{}).get("name")!="AetherFluid" or not isinstance(e.get("producer",{}).get("version"),str):
        raise StorageError("invalid exchange producer")
    expected["producer"]=e["producer"]
    if e!=expected:raise StorageError("exchange grid/field/metadata contract mismatch")
    provenance=read_json(confined(root,e["provenance"]))
    if provenance.get("project_sha256")!=r.project.sha256 or provenance.get("frames_sha256")!=r.manifest["frames_sha256"]:
        raise StorageError("exchange provenance mismatch")
    if read_json(confined(root,e["frames_index"]))!=r.manifest["frames"]:raise StorageError("exchange frame index mismatch")
    for i,rec in enumerate(r.manifest["frames"]):
        for name in rec["fields"]:frame(r,i,name)
    return r
