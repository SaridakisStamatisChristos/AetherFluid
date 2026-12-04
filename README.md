# AetherFluid

**Local scientific fluid dynamics studio · CPU reference · offline runtime**

AetherFluid solves bounded 2D Cartesian problems with real conservative finite-volume operators, a staggered MAC grid and discrete pressure projection. It is an initial implementation under qualification, not certified industrial CFD.

## Install

Python 3.11 or 3.12, x64. Install system FFmpeg and ffprobe separately for MP4. On Ubuntu install Qt desktop system libraries (libegl1, libgl1, libxkbcommon0, libxcb-cursor0) as needed. No network is used by the numerical runtime.

| Windows PowerShell | Ubuntu |
|---|---|
| `powershell -ExecutionPolicy Bypass -File .\install.ps1` | `bash ./install.sh` |
| `.\aether.ps1 doctor --json` | `./aether.sh doctor --json` |
| `.\aether.ps1 studio` | `./aether.sh studio` |

For offline installation prepare a wheelhouse on a matching connected platform: `python tools/wheelhouse.py wheels`. Transfer the complete folder and its SHA256 inventory, then use `bash ./install.sh --offline-wheelhouse wheels` or `.\install.ps1 -OfflineWheelhouse wheels`. No silent online fallback. `--core-only` / `-CoreOnly` explicitly omits desktop dependencies.

## Workflows

After installing, use the launcher or activate the project virtual environment:

```bash
aetherfluid init --experiment taylor-green --output vortex.afluid
aetherfluid validate vortex.afluid --json
aetherfluid run vortex.afluid --output vortex-run --json
aetherfluid compare vortex-run --reference taylor-green --json
aetherfluid export vortex-run --kind png --field vorticity --output vortex.png
aetherfluid export vortex-run --kind svg --field vorticity --output vortex.svg
aetherfluid export vortex-run --kind mp4 --field vorticity --output vortex.mp4
aetherfluid export vortex-run --kind scientific --output vortex-data
aetherfluid studio
```

All paths can be relative or absolute. Output runs and exports must be new paths.

```python
from aetherfluid import experiment, run, frame, compare
p = experiment("taylor-green", nx=64)
r = run(p, output="vortex-run")
print(compare(r, "taylor-green"))
u = frame(r, -1, "u").data  # read-only native x faces
```

## Scientific scope

| Included baseline | Explicitly deferred |
|---|---|
| Scalar advection/diffusion with typed wall and periodic conditions | Irregular obstacles, unstructured meshes |
| Incompressible constant-density Newtonian flow | Compressibility, heat coupling, multiphase |
| FFT / gauge-reduced sparse pressure solve | Higher-order / spectral advanced solvers |
| Vortices, channels, cavities, passive dye | 3D, turbulence qualification |
| Interactive Qt field and diagnostics viewer | Optional external CFD adapters |

The GUI is a consumer of stored field data; exports never rerun the solver. Array axes are [y,x], physical y increases upward, pressure gauge is zero mean. Native staggered velocities are not cell-centered fields. Upwind advection is first order and may introduce numerical diffusion. Cavity benchmark, release portability and other gates must be evaluated using actual evidence, not this feature list.

## Evidence and roadmap

- [Complete master specification A1–L5](docs/AetherFluid-Master-Implementation-Handoff.md)
- [Requirement ledger](reports/requirements.json)
- [Numerical architecture](docs/adr-001.md)
- [Dependency notices](third_party/NOTICES.md)

No merge or release authorization is implied by this branch.
