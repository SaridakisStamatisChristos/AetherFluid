import json
from pathlib import Path
import numpy as np
import pytest
import jsonschema
from aetherfluid import Project,experiment
from aetherfluid.experiments import NAMES
from aetherfluid.errors import ValidationError

def test_schema_catalogue():
    schema=json.loads((Path(__file__).parents[1]/"schemas/project.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    validator=jsonschema.Draft202012Validator(schema)
    for name in NAMES:
        p=experiment(name)
        validator.validate(p.to_dict())
        assert Project.from_dict(p.to_dict()).sha256==p.sha256

def test_seeded_invalid_mutations():
    rng=np.random.default_rng(42)
    for i in range(120):
        d=experiment("vortex-dye").to_dict()
        choice=i%6
        if choice==0:d["grid"]["nx"]=bool(i%2)
        elif choice==1:d["grid"]["lx_m"]=-float(rng.uniform(.001,100))
        elif choice==2:d["solver"]["timestep"]["safety"]=float(rng.uniform(.81,100))
        elif choice==3:d["fluid"]["density_kg_m3"]=0.
        elif choice==4:d["boundary"]["right"]={"kind":"wall"}
        else:d["scalars"][0]["diffusivity_m2_s"]=-float(rng.uniform(.001,1))
        with pytest.raises(ValidationError,match=r".+:"):Project.from_dict(d)
