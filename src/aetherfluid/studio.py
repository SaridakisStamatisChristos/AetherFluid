"""Native Qt raster workspace. Numerical work stays in the shared runtime."""
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import uuid
import csv
import numpy as np
from . import Project,experiment,load_project,run,open_run,estimate,compare
from .experiments import NAMES
from .comparison import aligned_diagnostics
from .errors import FluidError,CapabilityError,Cancelled,ValidationError
from .storage import strict_json,write_json
from .viz import View,scene,probe,range_for,refresh_scene
from .exports import export,Timeline

def configure_offscreen_fonts():
    """Use installed Matplotlib fonts for Qt's headless raster platform."""
    if os.environ.get("QT_QPA_PLATFORM","").split(":")[0]=="offscreen":
        from matplotlib import get_data_path
        os.environ.setdefault("QT_QPA_FONTDIR",str(Path(get_data_path())/"fonts"/"ttf"))

# Qt reads its font directory at QApplication construction, not window creation.
configure_offscreen_fonts()

def launch(path=None):
    try:
        from PySide6.QtWidgets import QApplication
    except ImportError as e:raise CapabilityError("install the desktop extra") from e
    app=QApplication.instance() or QApplication([])
    win=create_window(path)
    win.show()
    return app.exec()

def create_window(path=None):
    from PySide6.QtCore import QThread,Signal,QTimer,Qt
    from PySide6.QtGui import QAction,QKeySequence,QCloseEvent,QFont,QFontDatabase,QFontMetrics
    from PySide6.QtWidgets import (QMainWindow,QWidget,QDockWidget,QVBoxLayout,QHBoxLayout,QFormLayout,
        QComboBox,QLabel,QPushButton,QPlainTextEdit,QFileDialog,QMessageBox,QSlider,QProgressBar,
        QToolBar,QListWidget,QCheckBox,QDoubleSpinBox,QTabWidget,QDialog,QDialogButtonBox,QLineEdit,QApplication,QSizePolicy)
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg,NavigationToolbar2QT

    app=QApplication.instance()
    if app is not None and app.platformName()=="offscreen":
        # Windows offscreen may have no usable system font. Register the
        # dependency's existing font, not a separately downloaded asset.
        from matplotlib import get_data_path
        font_path=Path(get_data_path())/"fonts"/"ttf"/"DejaVuSans.ttf"
        if not QFontMetrics(app.font()).inFont("A") or app.font().family()!="DejaVu Sans":
            font_id=QFontDatabase.addApplicationFont(str(font_path))
            families=QFontDatabase.applicationFontFamilies(font_id) if font_id>=0 else []
            if families:app.setFont(QFont(families[0],10))
            elif "DejaVu Sans" in QFontDatabase.families():app.setFont(QFont("DejaVu Sans",10))

    class RunWorker(QThread):
        settled=Signal(object,object)
        def __init__(self,project,output):
            super().__init__();self.project=project;self.output=output
            self.cancel_event=threading.Event();self.paused=threading.Event()
            self.guard=threading.Lock();self.latest=None;self.latest_frame=None
        def progress(self,event):
            with self.guard:self.latest=event
        def publish_frame(self,result):
            with self.guard:self.latest_frame=result
        def take_frame(self):
            with self.guard:
                value=self.latest_frame;self.latest_frame=None;return value
        def wait_pause(self):
            while self.paused.is_set() and not self.cancel_event.wait(.04): pass
        def read_progress(self):
            with self.guard:return self.latest
        def run(self):
            try:
                result=run(self.project,output=self.output,on_progress=self.progress,
                           cancel=self.cancel_event.is_set,pause=self.wait_pause,on_frame=self.publish_frame)
                self.settled.emit(result,None)
            except Exception as e:
                partial=None
                try:partial=open_run(self.output)
                except (OSError,FluidError,ValueError):pass
                self.settled.emit(partial,e)

    class ExportWorker(QThread):
        settled=Signal(object,object)
        def __init__(self,result,kind,path,view,timeline,index):
            super().__init__();self.args=(result,kind,path,view,timeline,index);self.cancel_event=threading.Event()
        progress=Signal(int,int)
        def run(self):
            r,k,p,v,t,i=self.args
            try:self.settled.emit(export(r,kind=k,path=p,view=v,timeline=t,index=i,cancel=self.cancel_event.is_set,on_progress=self.progress.emit),None)
            except Exception as e:self.settled.emit(None,e)

    class Window(QMainWindow):
        def __init__(self):
            super().__init__();self.resize(1440,900);self.setWindowTitle("AetherFluid | Scientific laboratory")
            self.project_path=None;self.result=None;self.worker=None;self.export_worker=None
            self.run_dir=Path.home()/".aetherfluid"/"runs";self.run_dir.mkdir(parents=True,exist_ok=True)
            self.range_cache={};self.play_started=None;self.play_origin=0.;self.histories=[];self.live=False;self.follow_live=True;self._render_key=None;self._artists=[];self._background=None;self._diag_rows=[]
            self.setDockOptions(QMainWindow.DockOption.AllowTabbedDocks|QMainWindow.DockOption.AllowNestedDocks)
            self.build()
            self.set_project(load_project(path) if path else experiment("vortex-dye"),Path(path) if path else None)
            self.poll=QTimer(self);self.poll.setInterval(100);self.poll.timeout.connect(self.poll_worker);self.poll.start()
            self.player=QTimer(self);self.player.setInterval(33);self.player.timeout.connect(self.play_tick)

        def dock(self,name,widget,side):
            d=QDockWidget(name,self);d.setObjectName(name);d.setWidget(widget);self.addDockWidget(side,d);return d

        def build(self):
            self.commands=QToolBar("Experiment commands");self.addToolBar(self.commands)
            def action(label,fn,shortcut=None):
                a=QAction(label,self);a.triggered.connect(fn)
                if shortcut:a.setShortcut(QKeySequence(shortcut))
                self.commands.addAction(a);return a
            action("New",self.new_project,"Ctrl+N");action("Open",self.open_project,"Ctrl+O")
            action("Save",self.save_project,"Ctrl+S");action("Validate",self.validate_draft)
            self.run_action=action("Run",self.start_run,"Ctrl+Return")
            self.pause_action=action("Pause solver",self.pause_run);self.pause_action.setEnabled(False)
            self.cancel_action=action("Cancel solver",self.cancel_run);self.cancel_action.setEnabled(False)
            self.export_action=action("Export",self.export_dialog);self.export_action.setEnabled(False)
            self.cancel_export_action=action("Cancel export",self.cancel_export);self.cancel_export_action.setEnabled(False)
            action("Open result",self.open_result)
            action("Theme",self.toggle_theme)
            left=QWidget();l=QVBoxLayout(left)
            l.addWidget(QLabel("REFERENCE EXPERIMENTS"))
            self.catalog=QListWidget();self.catalog.addItems(NAMES);self.catalog.itemDoubleClicked.connect(lambda item:self.choose_case(item.text()));l.addWidget(self.catalog)
            l.addWidget(QLabel("RUN HISTORY"));self.history=QListWidget();self.history.itemDoubleClicked.connect(self.select_history);l.addWidget(self.history)
            self.catalog.setAccessibleName("Reference experiment catalogue");self.history.setAccessibleName("Stored run history")
            left_dock=self.dock("Experiments",left,Qt.DockWidgetArea.LeftDockWidgetArea)
            right=QWidget();rr=QVBoxLayout(right);rr.addWidget(QLabel("PROJECT DRAFT · SI units"))
            self.editor=QPlainTextEdit();self.editor.setMinimumWidth(220);self.editor.textChanged.connect(self.draft_changed);rr.addWidget(self.editor)
            row=QHBoxLayout();undo=QPushButton("Undo");redo=QPushButton("Redo");undo.clicked.connect(self.editor.undo);redo.clicked.connect(self.editor.redo);row.addWidget(undo);row.addWidget(redo);rr.addLayout(row)
            form=QFormLayout();self.viscosity=QDoubleSpinBox();self.viscosity.setDecimals(8);self.viscosity.setRange(0,100);self.viscosity.setSingleStep(.001)
            apply=QPushButton("Set ν");apply.clicked.connect(self.apply_nu);form.addRow("ν [m²/s]",self.viscosity);form.addRow(apply);rr.addLayout(form)
            self.validation=QLabel();self.validation.setWordWrap(True);rr.addWidget(self.validation)
            self.editor.setAccessibleName("Editable project JSON in SI units")
            right_dock=self.dock("Project inspector",right,Qt.DockWidgetArea.RightDockWidgetArea)
            central=QWidget();cv=QVBoxLayout(central)
            control=QHBoxLayout();self.field=QComboBox();self.palette=QComboBox();self.palette.addItems(["viridis","cividis","diverging"])
            self.range_mode=QComboBox();self.range_mode.addItems(["global","frame","fixed"])
            self.lo=QDoubleSpinBox();self.hi=QDoubleSpinBox()
            for s in (self.lo,self.hi):
                s.setRange(-1e9,1e9);s.setDecimals(6);s.setMaximumWidth(110)
                s.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
                s.setMinimumWidth(85)
            self.lo.setAccessibleName("Fixed color minimum");self.hi.setAccessibleName("Fixed color maximum")
            for combo in (self.field,self.palette,self.range_mode):
                combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
                combo.setMinimumContentsLength(8)
            self.lo.setValue(-1.);self.hi.setValue(1.)
            self.vector=QCheckBox("Vectors");self.contour=QCheckBox("Contours");self.stream=QCheckBox("Streamlines");self.pathlines=QCheckBox("Pathlines");self.particles=QCheckBox("Particles")
            for name,w in (("Field",self.field),("Palette",self.palette),("Range",self.range_mode),("",self.lo),("",self.hi)):
                if name:control.addWidget(QLabel(name))
                control.addWidget(w)
            cv.addLayout(control)
            overlays=QHBoxLayout()
            for w in (self.vector,self.contour,self.stream,self.pathlines,self.particles):overlays.addWidget(w)
            overlays.addStretch();cv.addLayout(overlays)
            self.figure=Figure(layout="constrained");self.canvas=FigureCanvasQTAgg(self.figure);self.nav=NavigationToolbar2QT(self.canvas,self)
            cv.addWidget(self.nav);cv.addWidget(self.canvas,1)
            self.canvas.mpl_connect("button_press_event",self.on_probe)
            self.canvas.mpl_connect("draw_event",self.capture_background)
            self.canvas.mpl_connect("resize_event",lambda _:setattr(self,"_background",None))
            self.probe_label=QLabel("Click field to inspect a cell.");self.probe_label.setWordWrap(True)
            self.probe_label.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);cv.addWidget(self.probe_label)
            self.setCentralWidget(central)
            for w in (self.field,self.palette,self.range_mode):w.currentIndexChanged.connect(self.render)
            for w in (self.vector,self.contour,self.stream,self.pathlines,self.particles):w.toggled.connect(self.render)
            for w in (self.lo,self.hi):w.valueChanged.connect(self.render)
            bottom=QWidget();bv=QVBoxLayout(bottom)
            line=QHBoxLayout();self.play=QPushButton("Play");self.play.clicked.connect(self.toggle_play);line.addWidget(self.play)
            self.seek=QSlider(Qt.Orientation.Horizontal);self.seek.setAccessibleName("Physical time frame");self.seek.setRange(0,0);self.seek.valueChanged.connect(self.render);line.addWidget(self.seek,1)
            self.time_label=QLabel("t = —");line.addWidget(self.time_label);bv.addLayout(line)
            self.progress=QProgressBar();self.progress.setRange(0,1000);self.progress.setFormat("Solver %p%");bv.addWidget(self.progress)
            self.tabs=QTabWidget();self.summary=QPlainTextEdit();self.summary.setReadOnly(True);self.tabs.addTab(self.summary,"Diagnostics")
            self.diag_figure=Figure(figsize=(8,2),layout="constrained");self.diag_canvas=FigureCanvasQTAgg(self.diag_figure);self.tabs.addTab(self.diag_canvas,"Energy / mass")
            self.reference=QPlainTextEdit();self.reference.setReadOnly(True);self.tabs.addTab(self.reference,"Reference")
            comparison=QWidget();cl=QVBoxLayout(comparison);buttons=QHBoxLayout()
            self.baseline=QComboBox();self.baseline.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon);self.baseline.setMinimumContentsLength(18);self.baseline.addItem("Select baseline run",None)
            self.compare_metric=QComboBox();self.compare_metric.addItems(["energy","enstrophy","max_speed","divergence_linf","dye.mass"])
            buttons.addWidget(self.baseline,1);buttons.addWidget(self.compare_metric);cl.addLayout(buttons)
            self.compare_figure=Figure(figsize=(8,2),layout="constrained");self.compare_canvas=FigureCanvasQTAgg(self.compare_figure);cl.addWidget(self.compare_canvas)
            self.probe_figure=Figure(figsize=(8,2),layout="constrained");self.probe_canvas=FigureCanvasQTAgg(self.probe_figure);self.tabs.addTab(self.probe_canvas,"Probe history")
            self.tabs.addTab(comparison,"Compare runs");self.baseline.currentIndexChanged.connect(self.plot_comparison);self.compare_metric.currentIndexChanged.connect(self.plot_comparison)
            bv.addWidget(self.tabs)
            db=self.dock("Timeline and diagnostics",bottom,Qt.DockWidgetArea.BottomDockWidgetArea);self.resizeDocks([db],[170],Qt.Orientation.Vertical)
            self.resizeDocks([left_dock,right_dock],[182,300],Qt.Orientation.Horizontal)
            self.range_mode.currentTextChanged.connect(lambda mode:(self.lo.setEnabled(mode=="fixed"),self.hi.setEnabled(mode=="fixed")))
            self.lo.setEnabled(False);self.hi.setEnabled(False)
            self.statusBar().showMessage("Local CPU · no network")

        def draft(self):return Project.from_dict(strict_json(self.editor.toPlainText()))
        def draft_changed(self):
            try:
                p=self.draft();self.validation.setText("Valid · "+p.sha256[:12])
            except (FluidError,ValueError,TypeError) as e:self.validation.setText(str(e))
            self.setWindowModified(self.editor.document().isModified())
        def set_project(self,p,path=None):
            self.project_path=path
            self.editor.setPlainText(json.dumps(p.to_dict(),ensure_ascii=False,indent=2))
            self.editor.document().setModified(False);self.setWindowModified(False)
            fluid=p.to_dict().get("fluid");self.viscosity.setEnabled(fluid is not None)
            if fluid:self.viscosity.setValue(fluid["nu_m2_s"])
            self.setWindowTitle("AetherFluid | "+p.to_dict()["title"]+"[*]")
            self.draft_changed()
        def discard(self):
            if not self.editor.document().isModified():return True
            response=QMessageBox.question(self,"Unsaved project","Discard unsaved draft changes?",
                QMessageBox.StandardButton.Discard|QMessageBox.StandardButton.Cancel)
            return response==QMessageBox.StandardButton.Discard
        def choose_case(self,name):
            if self.discard():self.set_project(experiment(name))
        def new_project(self):self.choose_case("diffusion")
        def open_project(self):
            if not self.discard():return
            path,_=QFileDialog.getOpenFileName(self,"Open project","","JSON (*.json)")
            if path:
                try:self.set_project(load_project(path),Path(path))
                except (OSError,FluidError,ValueError) as e:self.error(e)
        def save_project(self):
            try:
                p=self.draft();path=self.project_path
                if path is None:
                    chosen,_=QFileDialog.getSaveFileName(self,"Save project","project.json","JSON (*.json)")
                    if not chosen:return
                    path=Path(chosen)
                if path.is_dir():path=path/"project.json"
                write_json(path,p.to_dict());self.project_path=path;self.editor.document().setModified(False);self.draft_changed()
            except (OSError,FluidError,ValueError) as e:self.error(e)
        def apply_nu(self):
            try:
                d=self.draft().to_dict()
                if "fluid" not in d:return
                d["fluid"]["nu_m2_s"]=self.viscosity.value();p=Project.from_dict(d)
                cursor=self.editor.textCursor();cursor.select(cursor.SelectionType.Document);cursor.insertText(json.dumps(p.to_dict(),ensure_ascii=False,indent=2))
            except (FluidError,ValueError) as e:self.error(e)
        def validate_draft(self):
            try:
                p=self.draft();q=estimate(p);self.validation.setText(f"Valid · {q.frames} frames · {q.working_bytes/2**20:.1f} MiB estimated")
            except (FluidError,ValueError) as e:self.error(e)
        def start_run(self):
            if self.worker and self.worker.isRunning():return
            try:p=self.draft();estimate(p)
            except (FluidError,ValueError) as e:self.error(e);return
            self.player.stop();self.play.setText("Play")
            self.live=True;self.follow_live=True
            self.worker=RunWorker(p,self.run_dir/uuid.uuid4().hex)
            self.worker.settled.connect(self.finished_run)
            self.run_action.setEnabled(False);self.pause_action.setEnabled(True);self.cancel_action.setEnabled(True)
            self.progress.setValue(0);self.statusBar().showMessage("Running immutable snapshot "+p.sha256[:12])
            self.worker.start()
        def pause_run(self):
            if self.worker and self.worker.isRunning():
                if self.worker.paused.is_set():self.worker.paused.clear();self.pause_action.setText("Pause solver")
                else:self.worker.paused.set();self.pause_action.setText("Resume solver")
        def cancel_run(self):
            if self.worker:self.worker.cancel_event.set();self.worker.paused.clear()
        def poll_worker(self):
            if not self.worker or not self.worker.isRunning():return
            preview=self.worker.take_frame()
            if preview is not None and self.follow_live:
                self.show_live_frame(preview)
            p=self.worker.read_progress()
            if p is None:return
            self.progress.setValue(int(1000*p.time_s/p.duration_s))
            self.statusBar().showMessage(f"Step {p.step} | physical t={p.time_s:.6g}/{p.duration_s:.6g} s | CPU float64")
            self.summary.setPlainText(json.dumps(dict(p.diagnostics),indent=2))
        def show_live_frame(self,result):
            first=self.result is None or self.result.manifest['run_id']!=result.manifest['run_id']
            self.result=result;self.range_cache.clear();self._diag_rows=[]
            if first:
                self.field.blockSignals(True);self.field.clear();self.field.addItems(list(result.manifest['frames'][0]['fields']))
                self.field.setCurrentText(result.project.to_dict()['view']['field']);self.field.blockSignals(False)
            self.seek.blockSignals(True);self.seek.setRange(0,len(result.times)-1);self.seek.setValue(len(result.times)-1);self.seek.blockSignals(False)
            self.export_action.setEnabled(False);self.render()
        def finished_run(self,result,error):
            self.live=False
            self.run_action.setEnabled(True);self.pause_action.setEnabled(False);self.cancel_action.setEnabled(False);self.pause_action.setText("Pause solver")
            if result:self.attach(result)
            if error:self.statusBar().showMessage(f"{type(error).__name__}: {error}");self.summary.appendPlainText(str(error))
            else:self.progress.setValue(1000);self.statusBar().showMessage("Completed")
        def attach(self,result):
            self.result=result;self.range_cache.clear();self._diag_rows=[]
            with (result.path/"diagnostics.csv").open(newline="",encoding="utf-8") as f:self._diag_rows=list(csv.DictReader(f))[:len(result.times)]
            if not self.live:self.progress.setValue(1000 if result.status=="completed" else int(1000*result.times[-1]/result.project.to_dict()["run"]["duration_s"]))
            if result.path not in self.histories:
                self.histories.append(result.path);label=f"{result.project.to_dict()['title']} · {result.status} · {result.manifest['run_id'][:8]}";self.history.addItem(label);self.baseline.addItem(label,str(result.path))
            self.field.blockSignals(True);self.field.clear();self.field.addItems(list(result.manifest["frames"][0]["fields"]))
            v=result.project.to_dict()["view"];self.field.setCurrentText(v["field"]);self.field.blockSignals(False)
            self.palette.setCurrentText(v["palette"]);self.range_mode.setCurrentText(v["range_mode"])
            if v["range"]:self.lo.setValue(v["range"][0]);self.hi.setValue(v["range"][1])
            self.seek.setRange(0,len(result.times)-1);self.seek.setValue(len(result.times)-1);self.export_action.setEnabled(True)
            self.render()
            try:
                self.reference.setPlainText(json.dumps(compare(result,result.project.to_dict()["id"]),indent=2))
            except (FluidError,KeyError,ValueError) as e:self.reference.setPlainText(str(e))
            self.plot_diagnostics();self.plot_comparison()
            self.statusBar().showMessage(f"Viewing {result.status} run {result.manifest['run_id'][:8]} · immutable snapshot")
        def select_history(self,item):
            try:
                self.follow_live=False;self.attach(open_run(self.histories[self.history.row(item)]))
            except (OSError,FluidError,ValueError) as e:self.error(e)
        def open_result(self):
            path=QFileDialog.getExistingDirectory(self,"Open run")
            if path:
                try:
                    self.follow_live=False;self.attach(open_run(path))
                except (OSError,FluidError,ValueError) as e:self.error(e)
        def view(self):
            return View(self.field.currentText(),self.palette.currentText(),self.range_mode.currentText(),
                        (self.lo.value(),self.hi.value()),self.vector.isChecked(),self.contour.isChecked(),self.stream.isChecked(),pathlines=self.pathlines.isChecked(),particles=self.particles.isChecked())
        def capture_background(self,event):
            if not self._artists:return
            self._background=self.canvas.copy_from_bbox(self.figure.bbox)
            for artist in self._artists:artist.axes.draw_artist(artist)
        def render(self,*_):
            if not self.result or not self.field.currentText():return
            try:
                i=self.seek.value();v=self.view();key=(v.field,v.palette,v.range_mode,v.limits)
                limits=None
                if v.range_mode=="global" and self.live and self.follow_live:
                    # Committed range is bounded metadata; never scan all live frames on GUI thread.
                    from dataclasses import replace
                    v=replace(v,range_mode="fixed",limits=tuple(self.result.manifest["field_ranges"][v.field])) if self.result.manifest["field_ranges"][v.field][0]!=self.result.manifest["field_ranges"][v.field][1] else replace(v,range_mode="frame")
                if v.range_mode=="global":
                    if key not in self.range_cache:self.range_cache[key]=range_for(self.result,v)
                    limits=self.range_cache[key]
                identity=(self.result.manifest["run_id"],self.result.manifest["frames_sha256"],v,limits)
                fast=not(v.contours or v.streamlines or v.pathlines or v.particles or v.range_mode=="frame")
                if fast and self._render_key==identity and self._artists:
                    refresh_scene(self.result,i,v,self.axes)
                    if self._background is not None:
                        self.canvas.restore_region(self._background)
                        for artist in self._artists:artist.axes.draw_artist(artist)
                        self.canvas.blit(self.figure.bbox)
                    else:self.canvas.draw_idle()
                else:
                    self._artists=[];self._background=None;self._render_key=identity
                    _,self.axes=scene(self.result,i,v,limits,self.figure)
                    if fast:
                        self._artists=refresh_scene(self.result,i,v,self.axes)
                        for artist in self._artists:artist.set_animated(True)
                    self.canvas.draw_idle()
                self.time_label.setText(f"t = {self.result.times[i]:.6g} s")
                if self._diag_rows and i<len(self._diag_rows):
                    row=self._diag_rows[i];keys=("time_s","step","energy","enstrophy","max_speed","divergence_linf","wall_flux")
                    self.summary.setPlainText("\n".join(f"{key}: {row[key]}" for key in (*keys,*[k for k in row if k.endswith(('.mass','.cumulative_balance_error'))]) if key in row))
            except (FluidError,ValueError,KeyError) as e:self.statusBar().showMessage(str(e))
        def on_probe(self,event):
            if not self.result or event.inaxes is not getattr(self,"axes",None) or event.xdata is None:return
            try:
                d=probe(self.result,self.seek.value(),self.field.currentText(),event.xdata,event.ydata)
                self.probe_label.setText(f"{d['field']} = {d['value']:.6g} {d['unit']} | cell {d['sample_m']} | {d['method']}")
                self.probe_figure.clear();ax=self.probe_figure.add_subplot(111)
                vals=[probe(self.result,i,d["field"],event.xdata,event.ydata)["value"] for i in range(len(self.result.times))]
                ax.plot(self.result.times,vals);ax.set(xlabel="Physical time [s]",ylabel=f"{d['field']} [{d['unit']}]");self.probe_canvas.draw_idle()
            except FluidError as e:self.statusBar().showMessage(str(e))
        def plot_diagnostics(self):
            self.diag_figure.clear();ax=self.diag_figure.add_subplot(111)
            with (self.result.path/"diagnostics.csv").open(newline="",encoding="utf-8") as f:rows=list(csv.DictReader(f))
            t=[float(r["time_s"]) for r in rows]
            if rows:
                ax.plot(t,[float(r["energy"]) for r in rows],label="Energy [J/m]")
                masses=[k for k in rows[0] if k.endswith(".mass")]
                if masses:
                    twin=ax.twinx()
                    for k in masses:twin.plot(t,[float(r[k]) for r in rows],linestyle="--",label=k)
                    twin.legend(loc="upper right");twin.set_ylabel("Scalar integral")
            ax.set_xlabel("Physical time [s]");ax.legend(loc="upper left");self.diag_canvas.draw_idle()
        def plot_comparison(self,*_):
            self.compare_figure.clear();ax=self.compare_figure.add_subplot(111)
            try:
                baseline=self.baseline.currentData()
                if self.result and baseline:
                    data=aligned_diagnostics(self.result,open_run(baseline),self.compare_metric.currentText())
                    for label,values in zip(data['labels'],data['values']):ax.plot(data['time_s'],values,label=label)
                    ax.set(xlabel='Common physical time [s]',ylabel=data['metric']);ax.legend(fontsize=8)
                else:ax.text(.5,.5,'Select a stored baseline run',ha='center',va='center',transform=ax.transAxes)
            except (FluidError,OSError,ValueError) as e:ax.text(.5,.5,str(e),ha='center',va='center',wrap=True,transform=ax.transAxes)
            self.compare_canvas.draw_idle()
        def toggle_play(self):
            if not self.result:return
            self.follow_live=False
            if self.player.isActive():self.player.stop();self.play.setText("Play");return
            if self.seek.value()==len(self.result.times)-1:self.seek.setValue(0)
            self.play_origin=self.result.times[self.seek.value()];self.play_started=time.monotonic();self.player.start();self.play.setText("Pause playback")
        def play_tick(self):
            t=self.play_origin+time.monotonic()-self.play_started
            times=np.asarray(self.result.times);self.seek.setValue(int(np.argmin(abs(times-t))))
            if t>=times[-1]:self.player.stop();self.play.setText("Play")
        def export_dialog(self):
            if not self.result or (self.export_worker and self.export_worker.isRunning()):return
            dlg=QDialog(self);dlg.setWindowTitle("Export stored scientific result");form=QFormLayout(dlg)
            kind=QComboBox();kind.addItems(["png","svg","mp4","scientific"]);form.addRow("Format",kind)
            fps=QLineEdit("30");form.addRow("FPS (rational)",fps)
            def spin(lo,hi,val):
                w=QDoubleSpinBox();w.setDecimals(6);w.setRange(lo,hi);w.setValue(val);return w
            times=self.result.times;start=spin(times[0],times[-1],times[0]);end=spin(times[0],times[-1],times[-1])
            speed=spin(.001,1000,1);hold=spin(0,300,0);caption=QLineEdit()
            for label,w in (("Trim start [s]",start),("Trim end [s]",end),("Speed",speed),("Hold [s]",hold),("Caption",caption)):form.addRow(label,w)
            buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);form.addRow(buttons)
            if dlg.exec()!=QDialog.DialogCode.Accepted:return
            k=kind.currentText();path,_=QFileDialog.getSaveFileName(self,"Export","result."+k if k!="scientific" else "scientific","All files (*)")
            if not path:return
            self.export_worker=ExportWorker(self.result,k,path,self.view(),Timeline(fps.text(),start.value(),end.value(),speed.value(),hold.value(),caption.text()),self.seek.value())
            self.export_action.setEnabled(False);self.statusBar().showMessage("Exporting stored fields")
            self.cancel_export_action.setEnabled(k=="mp4")
            self.export_worker.progress.connect(lambda n,total:self.statusBar().showMessage(f"Encoding frame {n}/{total}"))
            self.export_worker.settled.connect(self.export_finished);self.export_worker.start()
        def cancel_export(self):
            if self.export_worker and self.export_worker.isRunning():self.export_worker.cancel_event.set()
        def export_finished(self,path,error):
            self.export_action.setEnabled(True);self.cancel_export_action.setEnabled(False)
            if isinstance(error,Cancelled):self.statusBar().showMessage("Export cancelled")
            elif error:self.error(error)
            else:self.statusBar().showMessage("Exported "+str(path))
        def toggle_theme(self):
            if self.styleSheet():self.setStyleSheet("")
            else:self.setStyleSheet("QWidget{background:#171f2b;color:#e8eef5;} QPlainTextEdit,QListWidget,QComboBox,QDoubleSpinBox{background:#253142;color:#fff;} QPushButton,QToolButton{padding:5px;} QDockWidget::title{background:#34445a;padding:5px;}")
        def error(self,e):QMessageBox.warning(self,"AetherFluid",str(e))
        def closeEvent(self,event):
            if not self.discard():event.ignore();return
            for worker in (self.worker,self.export_worker):
                if worker and worker.isRunning():
                    worker.cancel_event.set()
                    if hasattr(worker,"paused"):worker.paused.clear()
                    if not worker.wait(3000):self.statusBar().showMessage("Waiting for worker cancellation");event.ignore();return
            self.player.stop();self.poll.stop();event.accept()
    return Window()
