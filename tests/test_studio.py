import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import pytest
pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication
from aetherfluid.studio import create_window
from aetherfluid import experiment,run

def test_edit_render_seek(tmp_path):
    app=QApplication.instance() or QApplication([])
    window=create_window();window.resize(1280,720);window.show();app.processEvents()
    project=experiment("couette",nx=8,duration_s=.03,sample_period_s=.015)
    window.set_project(project);window.viscosity.setValue(.035);window.apply_nu()
    assert window.draft().to_dict()["fluid"]["nu_m2_s"]==pytest.approx(.035)
    window.editor.undo();assert window.draft().sha256==project.sha256
    result=run(project,output=tmp_path/"run");window.attach(result);window.seek.setValue(0)
    app.processEvents();assert "t = 0 s" in window.time_label.text()
    window.editor.document().setModified(False)
    window.grab().save(str(tmp_path/"studio.png"))
    assert (tmp_path/"studio.png").stat().st_size>1000
    window.close();app.processEvents()
