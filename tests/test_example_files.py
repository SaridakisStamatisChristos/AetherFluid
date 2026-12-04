from pathlib import Path
import pytest
from aetherfluid import experiment,load_project
from aetherfluid.experiments import NAMES

@pytest.mark.parametrize("name",NAMES)
def test_editable_reference_matches_catalogue(name):
    p=load_project(Path(__file__).resolve().parents[1]/"examples"/(name+".afluid"))
    assert p.sha256==experiment(name).sha256
