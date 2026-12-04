"""Offline lock integrity and project-owned uninstall boundary."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import pytest
ROOT=Path(__file__).resolve().parents[1]
def module():
    spec=importlib.util.spec_from_file_location("installer",ROOT/"tools/install.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def test_offline_lock_rejects_tamper(tmp_path):
    m=module();w=tmp_path/"numpy-2.2.6-py3-none-any.whl";w.write_bytes(b"fixture")
    h=hashlib.sha256(w.read_bytes()).hexdigest()
    (tmp_path/"sha256.json").write_text(json.dumps({w.name:h}))
    (tmp_path/"lock.json").write_text(json.dumps({"format":1,"wheels":[{"name":"numpy","version":"2.2.6","wheel":w.name,"sha256":h,"source":"https://pypi.org/pypi/numpy/2.2.6/json"}]}))
    assert m.verify_wheelhouse(tmp_path)["numpy"]["sha256"]==h
    w.write_bytes(b"tamper!")
    with pytest.raises(SystemExit,match="checksum"):m.verify_wheelhouse(tmp_path)
def test_uninstall_refuses_unowned_and_preserves_sibling(tmp_path):
    tools=tmp_path/"tools";tools.mkdir();script=tools/"install.py";script.write_bytes((ROOT/"tools/install.py").read_bytes())
    env=tmp_path/".venv";env.mkdir();sentinel=tmp_path/"project.json";sentinel.write_text("preserve")
    cmd=[sys.executable,str(script),"--uninstall"]
    assert subprocess.run(cmd,capture_output=True).returncode!=0 and env.is_dir()
    (env/".aetherfluid-owned").write_text("wrong")
    assert subprocess.run(cmd,capture_output=True).returncode!=0 and env.is_dir()
    (env/".aetherfluid-owned").write_text(module().MARKER)
    assert subprocess.run(cmd,capture_output=True).returncode==0
    assert not env.exists() and sentinel.read_text()=="preserve"
