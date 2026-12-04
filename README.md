<p align="center"><img src="docs/assets/hero.svg" alt="AetherFluid scientific CFD studio" width="100%"></p>

<p align="center">
  <img alt="Release candidate" src="https://img.shields.io/badge/version-1.0.0rc1-2563eb">
  <img alt="License MIT" src="https://img.shields.io/badge/license-MIT-16a34a">
  <img alt="Python 3.11–3.12" src="https://img.shields.io/badge/Python-3.11%20%7C%203.12-blue">
  <img alt="Release qualification" src="https://github.com/SaridakisStamatisChristos/AetherFluid/actions/workflows/qualification.yml/badge.svg?branch=main">
</p>

# AetherFluid

**A local-first scientific laboratory for two-dimensional computational fluid dynamics.** Explore scalar diffusion and transport, incompressible Newtonian flows, vortices, channels and cavities using a real finite-volume numerical engine, native Qt workspace and reproducible headless workflows. No GPU or cloud service required.

> **v1.0.0rc1** is an engineering release candidate, not certified industrial CFD. The qualified code revision passed the complete native/science CI matrix. Remaining performance, hardware and distribution limitations are explicit below.

![Implemented capability map](docs/assets/capabilities.svg)

## See it in action

Real native desktop captures, 720p and 1080p, and 90-frame 1080p H.264 demonstrations are available in the [Windows qualification artifact](https://github.com/SaridakisStamatisChristos/AetherFluid/actions/runs/47430775211/artifacts/15891233632) and [Ubuntu qualification artifact](https://github.com/SaridakisStamatisChristos/AetherFluid/actions/runs/47430775211/artifacts/15891708035). These contain actual vortex-dye, cavity and closed-dye runs, not mockups. Download and open the `reports-out/desktop` directory.

| Workspace | Scientific workflow |
|---|---|
| Editable SI-unit project and validation | Deterministic reference experiments |
| Run / pause / cancel and live snapshots | Adaptive time step and conservation budgets |
| Physical-time playback, field overlays, probe history | Convergence, sweeps and aligned run comparison |
| Color ranges, vectors, contours and trajectories | Native staggered field arrays and provenance |
| PNG, SVG, MP4 and scientific bundles | CLI and importable Python SDK |

## Architecture

![Data flow and numerical architecture](docs/assets/architecture.svg)

The pressure and velocity discretizations share a staggered MAC grid with compatible divergence and gradient operators. Pressure correction uses periodic FFT or gauge-reduced sparse methods; scalar advection is conservative donor-cell with centered diffusion. Pressure has a zero-mean gauge. Array axes are [y,x], physical y increases upward, and native face velocities are distinct from cell-centered visualizations. Stored frames are immutable and verified before export.

## Install on Windows or Ubuntu

Python 3.11 or 3.12 (x64). Install system FFmpeg and ffprobe separately for MP4. Ubuntu Qt may require libegl1, libgl1, libxkbcommon0 and libxcb-cursor0. CPU-only reference path; no GPU needed.

| Windows PowerShell | Ubuntu terminal |
|---|---|
| `powershell -ExecutionPolicy Bypass -File .\install.ps1` | `bash ./install.sh` |
| `.\aether.ps1 doctor --json` | `./aether.sh doctor --json` |
| `.\aether.ps1 studio` | `./aether.sh studio` |

For offline installation, on a connected matching platform run `python tools/wheelhouse.py wheels`; transfer the complete source and wheelhouse via a trusted channel. Run `bash ./install.sh --offline-wheelhouse wheels` or `.\install.ps1 -OfflineWheelhouse wheels`. Exact platform hash locks and pip hash checks prevent silent online fallback. `--core-only` / `-CoreOnly` omits desktop dependencies.

## Your first experiment

Activate the project virtual environment or use the provided launcher.

```bash
aetherfluid list-experiments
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

All output directories and files must be new paths.

```python
from aetherfluid import experiment, run, frame, compare

project = experiment("taylor-green", nx=64)
result = run(project, output="vortex-sdk-run")
print(compare(result, "taylor-green"))
u = frame(result, -1, "u").data  # read-only native x faces
```

See [example projects](examples/README.md) and `aetherfluid --help` for the complete CLI.

## Scientific qualification

![Measured cavity errors against acceptance thresholds](docs/assets/cavity-errors.svg)

Actual published numerical benchmark: Ghia, Ghia & Shin (1982), Re=100, 128×128 cells, t=30 s.

| Metric | Observed | Required |
|---|---:|---:|
| u centerline RMS | 0.002310 | ≤0.035 |
| v centerline RMS | 0.003560 | ≤0.035 |
| u maximum error | 0.005281 | ≤0.080 |
| v maximum error | 0.007072 | ≤0.080 |
| Consecutive steady steps | 29,812 | ≥100 |

The numerical target passed. This is comparison with a prior numerical solution, not experimental validation. [Reference provenance](docs/reference-data.md) · [Raw scientific artifact](https://github.com/SaridakisStamatisChristos/AetherFluid/actions/runs/47430775211/artifacts/15893098851).

| Qualification at d2f6640 | Result |
|---|---|
| Ubuntu 24.04 / Python 3.11 and 3.12 | Passed |
| Windows Server 2025 / Python 3.11 and 3.12 | Passed |
| Native test suite | 110 tests per lane; no skips |
| Scientific benchmark | Passed |
| Native desktop captures | 12 reviewed, correct 720p / 1080p geometry |
| Offline Ubuntu runtime | Separate network namespace verified |

[Exact-head qualification](https://github.com/SaridakisStamatisChristos/AetherFluid/actions/runs/47430775211) · [Consolidated evidence](reports/rc1-evidence.json) · [Requirement ledger](reports/requirements.json).

### Known limits

- Windows offscreen concurrent playback measured 18.94 FPS against a 20 FPS target; Ubuntu 28.72 FPS. Both event-loop p95 delays met the 100 ms target. These are hosted-runner observations, not physical monitor FPS.
- 1080p demo encoded and decoded 90 frames on both systems; Windows process peak RSS was unavailable and encoder child RSS is excluded.
- Windows OS-level network isolation and reference physical hardware qualification remain open.
- First-order upwind can introduce numerical diffusion; only bounded 2D Cartesian, constant-density incompressible flow is covered. No 3D, compressible, multiphase or industrial turbulence qualification.
- Remaining detailed acceptance and external redistribution review are recorded, not silently waived.

## Roadmap and preservation

The complete [master implementation handoff](docs/AetherFluid-Master-Implementation-Handoff.md) preserves A–L, including all future G–L expansion work. A–F baseline functionality is implemented and CI-qualified at the cited revision; the detailed requirement ledger is not a declaration that all acceptance requirements are verified. No future G–L implementation is implied.

## Licensing

Original source: [MIT](LICENSE). Dependencies and external reference material retain their own terms. Read [third-party notices](third_party/NOTICES.md) and [dependency qualification](docs/dependency-qualification.md) before distributing binary bundles. The project's own wheel does not bundle Qt or FFmpeg. No certified industrial or safety-critical suitability is claimed.

---

Part of the Aether scientific software ecosystem. Local computation, explicit evidence, reproducible science.
