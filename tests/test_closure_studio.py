"""Real Qt worker pause, committed frame delivery, cancellation and comparison."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import time
import pytest
pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication
from aetherfluid import Project,experiment,open_run
from aetherfluid.studio import create_window

def spin(app,predicate,timeout=15):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        app.processEvents()
        if predicate():return True
        time.sleep(.01)
    return False

def test_worker_pause_resume_cancel(app_unused=None):
    app=QApplication.instance() or QApplication([])
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as tmp:
        window=create_window();window.run_dir=Path(tmp);window.resize(1280,720);window.show()
        d=experiment("vortex-dye",nx=32,duration_s=1.,sample_period_s=.05).to_dict()
        d["solver"]["timestep"]["max_dt_s"]=.0001
        window.set_project(Project.from_dict(d));window.start_run()
        worker=window.worker
        try:
            assert spin(app,lambda:worker.read_progress() is not None)
            window.pause_run()
            # Allow the one admitted in-flight step to settle.
            spin(app,lambda:False,.12);step=worker.read_progress().step
            spin(app,lambda:False,.55)
            assert worker.read_progress().step==step
            assert window.result is not None and window.result.times[0]==0.
            window.pause_run()
            assert spin(app,lambda:worker.read_progress().step>step)
            window.cancel_run()
            assert spin(app,lambda:not worker.isRunning() and window.run_action.isEnabled())
            assert open_run(worker.output).status=="cancelled"
            assert window.result.status=="cancelled"
        finally:
            window.cancel_run();worker.wait(5000);window.editor.document().setModified(False);window.close();app.processEvents()
