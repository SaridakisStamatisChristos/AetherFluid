import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import pytest
pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication
from aetherfluid import experiment,load_project,run
from aetherfluid.experiments import NAMES
from aetherfluid.studio import create_window

def test_all_presets_save_reload_and_undo(tmp_path):
    app=QApplication.instance() or QApplication([])
    win=create_window();win.resize(1280,720);win.show();app.processEvents()
    try:
        for name in NAMES:
            p=experiment(name,nx=8,duration_s=.03);path=tmp_path/(name+" δοκιμή.json")
            win.set_project(p,path)
            if p.to_dict()["model"]=="incompressible_2d":
                win.viscosity.setValue(.035);win.apply_nu();h=win.draft().sha256
                win.editor.undo();assert win.draft().sha256==p.sha256
                win.editor.redo();assert win.draft().sha256==h
            win.save_project();assert load_project(path).sha256==win.draft().sha256
        r=run(experiment("translation",nx=8,duration_s=.03,sample_period_s=.015),output=tmp_path/"run")
        win.set_project(r.project);win.attach(r);app.processEvents();win.canvas.draw()
        assert "dye.mass" in win.summary.toPlainText()
        win.seek.setValue(0);app.processEvents()
        assert "t = 0 s" in win.time_label.text()
        assert win.axes._af_image.get_array().shape==(8,8)
        from PySide6.QtGui import QFontMetrics
        assert QFontMetrics(app.font()).inFont("A")
        for width,height in ((1920,1080),(1280,720)):
            win.resize(width,height);app.processEvents();win.canvas.draw()
            shot=win.grab()
            assert (win.width(),win.height())==(width,height),win.minimumSizeHint()
            assert (shot.width(),shot.height())==(width,height),shot.devicePixelRatio()
    finally:
        win.editor.document().setModified(False);win.close();app.processEvents()
