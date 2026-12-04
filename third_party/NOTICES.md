# Third-party notices and distribution boundaries

AetherFluid original code and documentation are MIT-licensed. Third-party components, their bundled libraries, fonts, and external reference material remain under their respective terms. No project license supersedes upstream rights.

## Principal dependencies

| Distribution | Version | Upstream license / notice | Source |
|---|---:|---|---|
| NumPy | 2.2.6 | BSD-3-Clause and bundled component notices | https://github.com/numpy/numpy |
| SciPy | 1.15.3 | BSD-3-Clause and bundled component notices | https://github.com/scipy/scipy |
| Matplotlib | 3.10.3 | Matplotlib license (PSF-derived); bundled font and library notices | https://matplotlib.org/stable/project/license.html |
| PySide6 / Essentials / Addons / shiboken6 | 6.9.1 | Declared LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only; individual Qt modules and third-party libraries have their own terms | https://doc.qt.io/qtforpython-6/licenses.html |
| pyqtgraph (desktop extra) | 0.13.7 | MIT | https://github.com/pyqtgraph/pyqtgraph |
| FFmpeg / ffprobe (separately installed) | qualification: Ubuntu 6.1.1; Windows 9.1 | actual build-dependent LGPL/GPL terms; Windows qualification build enables GPL and version 3 | https://ffmpeg.org/legal.html |
| DejaVu Sans (through Matplotlib) | upstream bundled asset | font-specific notices; not relicensed | https://dejavu-fonts.github.io/ |

Other installed dependencies and development tools: attrs, build, colorama, contourpy, cycler, fonttools, iniconfig, jsonschema, jsonschema-specifications, kiwisolver, packaging, Pillow, pip, pluggy, pyparsing, pyproject-hooks, pytest, python-dateutil, referencing, rpds-py, setuptools, six, typing-extensions and wheel. The exact platform-resolved versions, upstream declared terms, original license files and hashes are retained in native qualification artifacts; see [evidence ledger](../reports/rc1-evidence.json), [platform locks](../requirements/locks) and [dependency qualification](../docs/dependency-qualification.md). Generate locally with `python tools/provenance.py reports-out/provenance` in the installed environment.

AetherFluid's wheel does not contain upstream dependency wheels, Qt binaries or FFmpeg. Optional Qt is dynamically loaded; FFmpeg is invoked as a separate executable. Keep upstream notices intact, and satisfy the actual applicable LGPL/GPL and other obligations before redistributing any collected binary wheelhouse or codec distribution. Linux qualification found no separately enumerated license files in four Qt-related wheels; consult upstream Qt notices and module terms rather than interpreting this as permission to omit them. No binary redistribution clearance or patent license is asserted.

## Scientific reference

Ghia, Ghia & Shin, J. Comput. Phys. 48 (1982), 387–411, https://doi.org/10.1016/0021-9991(82)90058-4. Only factual reference values are independently transcribed; no article prose, figures or original table layout is included. See [reference provenance](../docs/reference-data.md). MIT does not grant rights to the underlying article or any third-party database rights. Formal redistribution review remains outstanding.
