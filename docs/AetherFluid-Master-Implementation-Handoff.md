# AetherFluid — Master Implementation Handoff

**Version:** 1.0 | **Date:** 2026-12-03 | **Program:** Aether Ecosystem, Wave II, project 7 of 7  
**Target:** https://github.com/SaridakisStamatisChristos/AetherFluid  
**Authority:** specification and planning only in this session; no repository creation, code push, merge, or release performed.  
**Release split:** A1–F5 = functional v1.0; G1–L5 = separately gated advanced releases.  
**Evidence status:** requirements specified, not implemented. Numeric thresholds are prospective unless explicitly identified as observed reference calculations.

## 1. Product charter

AetherFluid is a local scientific laboratory for computational fluid dynamics (CFD), transport phenomena and fluid visualization. It should let a student build an experiment in seconds, a teacher explain vorticity with an accurate animation, and a researcher inspect and reproduce a bounded numerical experiment without navigating an opaque commercial solver. The distinguishing product is an integrated workflow: define domain and physics, run a transparent numerical method, inspect conservation and convergence, compare with a reference, publish the results, and reopen the same experiment offline. It is not a claim to replace validated industrial CFD, and it must not present an aesthetically convincing picture as evidence of physical accuracy.

The initial version focuses on two-dimensional, constant-density, Newtonian incompressible flow in rectangular Cartesian domains, scalar diffusion and advection, passive dye, vortices, periodic boxes, closed cavities and fully developed periodic channels. It includes a real pressure projection, explicitly conservative scalar transport, boundary-condition validation, physical-time playback and an interactive editor. Scientific visualization must be exceptional but must operate on actual calculated fields. A deliberately smaller, inspectable physics kernel is preferable to a general-purpose solver with undocumented numerical behavior. Advanced irregular boundaries, compressibility, turbulence models, multiphase flow, thermal coupling, three-dimensional meshes and external industrial solvers are separate commitments in G–L. Users may not enable these by changing a JSON flag in v1.0.

### 1.1 Product experiences

- **Learn:** open a Taylor–Green vortex; change viscosity; see vorticity decay and kinetic energy on synchronized panels; compare with the exact decay curve.
- **Experiment:** configure a rectangular cavity, vary Reynolds number through viscosity, run a sweep, compare centerline profiles against the published numerical benchmark and record convergence.
- **Design:** create a passive scalar initial condition with editable shapes, specify advection and diffusion, track the integrated mass and inspect numerical diffusion.
- **Explain:** add a streamline overlay, physical-time labels, vector legend and annotated probes; export a poster and a 1080p animation from the stored result rather than rerunning the solver with different settings.
- **Automate:** use a Python script or CLI to reproduce a case and save field arrays, diagnostic tables, exact configuration and hashes. The UI is not required for headless operation.

### 1.2 Hard requirements and non-goals

| ID | Contract | Evidence owner / initial closure |
|---|---|---|
| R01 | Offline CPU operation on Windows 11 x64 and Ubuntu 24.04 x64 after installation; no mandatory OpenGL acceleration, Blender, paid API, account or cloud | A1, E5, F4/F5 clean host smoke, network-denied run |
| R02 | Versioned validated SI project specification, immutable run snapshot and safe persistence | A2, A4, E1, F3 roundtrip and corruption tests |
| R03 | Consistent Cartesian finite-volume operators, timestep admission and diffusion/transport contracts | A3, B1–B5 analytic and conservation tests |
| R04 | Incompressible pressure projection, periodic and closed-wall/channel regimes, declared BCs and no hidden mass sources | C1–C5 projection residuals, analytical flow fixtures |
| R05 | Real scientific experiments and error/convergence diagnostics | D1–D5 independent oracles, reproducible report |
| R06 | Responsive desktop editor, physical-time animation, accessible field and plot visualization | E1–E5 interaction and rendering tests |
| R07 | CLI and Python SDK share exactly the production solver path | A5, F3 parity tests |
| R08 | PNG, SVG, MP4, CSV and binary array exports with provenance | F1–F3 file decode, dimension, time and field checks |
| R09 | Aether ecosystem interchange, no mandatory sibling installation | F3, K1–K5 conformance fixtures |
| R10 | Honest resource limits, cancellation, transactional output, benchmark and reproducibility discipline | A4, D5, F4–F5, L1–L5 |
| R11 | All 30 advanced requirements individually specified; initial release does not pretend they exist | G1–L5 evidence ledger per expansion |
| R12 | Upstream reuse with verified license/provenance, version pinning, reproducible installs | A1, F4, L5 license and dependency manifest |

Not initial scope: arbitrary CAD, moving rigid bodies, compressible shocks, RANS/LES/DNS claims, combustion, chemical reactions, free-surface ocean modeling, certified engineering, real-time guarantees, distributed compute or cloud orchestration. There is no need for database infrastructure, authentication or an HTTP server. The first implementation sprint is an ambitious planning target, not a promise of elapsed time or a waiver of gates. Scope changes require an explicit contract decision, not a renamed feature.

### 1.3 Assumption ledger

A-01: x86-64, Python 3.11/3.12 with wheels for the core dependencies; verify supported combinations before pinning. A-02: SI internal coordinates, depth 1 m for 2D integral quantities (or explicitly per unit depth); reference cases may be dimensionless only with declared scales. A-03: float64 core and single-process deterministic reference; cross-platform agreement is tolerance-based, not byte-identical floating-point output. A-04: a software-renderable Qt desktop, not a browser service. A-05: walls aligned with grid axes in initial release, no arbitrary obstacles; periodic opposing faces are paired. A-06: proposed integration contracts are new local exchange contracts; sibling repositories' actual schema and compatibility are unverified and must be inspected before any live adapter claim. A-07: target repository state is unknown in this planning session; execution session must inspect actual branch/CI before edits. Invalidation of any assumption reopens its dependent requirements, including documentation and benchmarks.

## 2. Existing software, reuse and source policy

Use existing numerical libraries for linear algebra and transforms. The domain-specific operators, state model, scheduler, diagnostic conventions and UI orchestration are the value of AetherFluid. Do not copy entire projects or introduce five interchangeable CFD engines in the initial sprint. Each candidate is assessed against ease of installation, transparent equations, supported boundaries, data ownership, licensing, repeatability and its ability to operate without remote services.

| Candidate | Relevant capability | Decision |
|---|---|---|
| NumPy | Typed dense arrays, vector operations and deterministic reference operations | Mandatory, no per-cell Python loops in hot production path |
| SciPy | Sparse linear algebra, FFT, interpolation, integration | Mandatory; reuse CG, FFT, sparse factorization and numerical utilities instead of custom Krylov methods |
| NIST FiPy | Finite-volume scalar and coupled PDE framework | Optional independent comparison for scalar diffusion/advection; possible advanced adapter, not an initial runtime requirement |
| PhiFlow | Grid fluid simulation with multiple computational backends and differentiable workflows | Evaluate for K/L experimental inverse design and independent test comparisons, not mandatory |
| OpenFOAM Foundation | Mature finite-volume CFD suite and case formats | H5/J5 optional external adapter; Windows WSL only for this optional component, no WSL for core |
| SU2 | Mesh-based compressible/incompressible engineering solvers | Evaluate in J5; optional process boundary, no initial implementation dependency |
| PyVista / VTK | Scientific mesh and volume visualization | G5 optional 3D rendering; software-capable fallback required; VTK not needed for v1.0 |
| meshio | Mesh-format interchange | Evaluate for G2/K2, no general mesh parsing reimplementation |
| PyAMG | Algebraic multigrid preconditioning | Evaluate H1 for nonseparable pressure systems after correct baseline |
| PySide6 / PyQtGraph / Matplotlib | Native desktop, interactive graphs, reproducible publication rendering | Mandatory desktop stack; Matplotlib Agg/SVG headless export; Qt raster path |
| FFmpeg / ffprobe | Local video encoding and verification | Required for MP4 capability; discover system binary or separately installed verified offline binary, no silent network fallback |
| Numba / CuPy | Optional CPU compilation/GPU arrays | L1/L2 only if evidence shows meaningful speedup with identical semantics |

Source notes checked for this handoff: SciPy CG requires symmetric positive-definite input, and returns a convergence code; see https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.cg.html and https://docs.scipy.org/doc/scipy/reference/sparse.linalg.html. NIST FiPy is a Python finite-volume PDE framework: https://www.nist.gov/programs-projects/fipy and https://pages.nist.gov/fipy/en/stable/. PhiFlow's backend installation options are documented at https://tum-pbs.github.io/PhiFlow/Installation_Instructions.html and https://pypi.org/project/phiflow/. OpenFOAM Foundation distributes GPL software and documents Windows use through WSL: https://openfoam.org/licence/ and https://openfoam.org/download/windows/. PyVista is a VTK interface, documented at https://pyvista.org/. These sources establish suitability candidates, not a verified lockfile or an executed integration. Upstream versions, API behavior and exact license texts must be verified for the pinned artifacts by A1/F4; do not infer license compatibility from a package name alone. Especially check Qt LGPL/GPL/commercial choices, FFmpeg build flags and encoder redistribution, and GPL obligations for distributed external executables. Do not imply process separation automatically resolves all licensing questions. Do not change the repository's license without authorization. Include SPDX identifiers, source URLs, version/commit, notices and modification status in `third_party/manifest.json` and a generated SBOM; use a documented manual review for unknown licenses. External datasets require their own provenance and redistribution review.

Rejected default alternatives: a full OpenFOAM-based UI because native Windows setup is not trivial; generic game-fluid solvers because stability alone does not establish conservation/accuracy; a browser-first compute service because offline installation complexity outweighs benefit; mandatory JAX/CUDA because CPU machines are a primary target. A small NumPy/SciPy staggered-grid kernel with explicit numerical contracts is the reference path; external adapters never silently change discretization or precision. A simpler implementation is acceptable only if it preserves the requirements and passes the same tests.

## 3. Architecture and topology lock

Python package `aetherfluid`, CLI `aetherfluid`, `pyproject.toml` build using setuptools or hatchling. Core has no Qt imports, and imports neither optional backend nor sibling package at module load. Core owns domain, units, validation and numerical state. A simulation service owns step scheduling, diagnostic emission, checkpointing and result serialization. UI, CLI, export, SDK call the same service; none may duplicate physics. Rendering is a consumer, never the canonical state. Worker-to-GUI traffic uses immutable, bounded snapshots; no mutating shared live arrays. Use a worker thread for NumPy-heavy computation and a process option only if profiling shows the need. Qt objects remain on the main thread. Avoid excessive worker pools and oversubscription. CPU reference default uses deterministic operation order and recorded thread counts. Maintain cancellation checks between steps/linear-solver iterations where possible, and report a bounded cancellation latency rather than claiming instantaneous interruption of native calls.

```text
AetherFluid/
  AGENTS.md                     # authoritative execution and verification protocol
  CLAUDE.md                     # model-specific continuation instructions
  README.md LICENSE             # real commands, screenshots from running app, license
  pyproject.toml
  requirements/                 # pinned core, desktop, dev, optional backend constraints
  install.ps1 install.sh        # native setup; offline wheelhouse option
  aether.ps1 aether.sh          # launch using project venv, argument forwarding
  schemas/                      # project, run, field, exchange, timeline JSON Schema
  src/aetherfluid/
    __init__.py __main__.py cli.py api.py errors.py capabilities.py
    model/                      # immutable specs, units, enums, validation, migration
      project.py grid.py boundary.py initial.py settings.py
    numerics/                   # array layout, discrete operators and common solvers
      mac.py scalar.py bc.py operators.py poisson.py timestep.py
      transport.py diffusion.py projection.py momentum.py
    solvers/                    # scalar, incompressible, optional backend registry
      base.py scalar_solver.py incompressible.py registry.py
    experiments/                # versioned case builders and analytic references
      catalogue.py analytical.py metrics.py sweep.py convergence.py
    runtime/                    # run lifecycle, cancellation, checkpoint, resource limits
      runner.py state.py storage.py admission.py provenance.py
    io/                         # strict JSON, NPY/NPZ, CSV, exchange
      project_io.py field_io.py exchange.py atomic.py
    viz/                        # field transforms, plots, render scene and timeline
      fields.py particles.py streamlines.py styles.py scene.py timeline.py
    exports/                    # raster/vector/video and manifest verification
      image.py video.py scientific.py bundle.py
    studio/                     # Qt application, editor, worker bridge and widgets
      app.py main_window.py controller.py worker.py
      views/ panels/ widgets/ resources/
    backends/                   # optional registered plugins, no default dependency
  examples/                     # 12 complete projects, expected reference metrics
  tests/                        # unit, property, analytical, regression, UI, e2e
    unit/ scientific/ adversarial/ integration/ ui/ fixtures/
  benchmarks/                   # workload definitions, runner, baseline and raw data
  docs/                         # architecture ADRs, theory, schema, user guide, limits
  third_party/                  # notices, source provenance and SBOM
  reports/                      # campaign ledger, evidence, benchmark results
  .github/workflows/            # scoped and complete CI, Windows/Ubuntu
```

Names may adapt to an existing repository but boundaries and import directions must not drift. Deliver complete file batches: model/validation/IO (A); scalar transport (B); flow/projection (C); diagnostics/catalogue (D); desktop and scene (E); package/interchange/export (F). Advanced modules are separate packages or extensions of existing ownership; do not scaffold empty advanced modules and advertise them. A release must have a real working vertical slice. The SDK's public API is versioned independently of private numerical implementation details. Use typed exceptions and machine-readable error codes; avoid catching `Exception` to convert every failure to success.

## 4. Mathematical and scientific foundations

### 4.1 Governing equations and units

For incompressible, Newtonian, constant-density flow with velocity **u** = (u,v), pressure p, density ρ > 0, kinematic viscosity ν ≥ 0 (m²/s), dynamic viscosity μ = ρν, acceleration f (m/s²):

$$\nabla\cdot\mathbf u=0,\qquad \partial_t\mathbf u+\nabla\cdot(\mathbf u\otimes\mathbf u)=-\rho^{-1}\nabla p+\nu\nabla^2\mathbf u+\mathbf f.$$

A passive scalar c with diffusivity κ ≥ 0 and source s satisfies

$$\partial_t c+\nabla\cdot(c\mathbf u)=\nabla\cdot(\kappa\nabla c)+s.$$

For v1.0 κ is uniform per field and time-independent; scalar may be concentration (kg/m³), temperature-like passive tracer (K, not coupled to density), or dimensionless dye. Do not call passive temperature buoyant thermal CFD. A user can select analytical velocity without solving momentum, or a coupled velocity from the flow solver. Diffusion-only is the same scalar equation with u = 0. For homogeneous periodic/closed domains source-free scalar mass is conserved in the discrete finite-volume scheme. With a Dirichlet boundary account for diffusive flux; with a prescribed source account for its integrated contribution. No universal conservation claim for arbitrary boundary conditions.

Dimensionless groups: Re = UL/ν for positive ν; Pe = UL/κ for positive κ; CFL uses local face velocities and actual dt, not merely a nominal Reynolds number. ν=0 or κ=0 is allowed in supported periodic cases; report infinite Re/Pe as a tagged value, not JSON Infinity. Characteristic scales must be positive and tied to a case (cavity lid speed and side, channel half-height or specified full height, not silently switched). 2D kinetic energy per unit depth is ρ/2 integral |u|² dA; enstrophy is 1/2 integral ω² dA with ω = ∂x v − ∂y u. Positive ω means counterclockwise in physical coordinates. Pressure in a closed domain is determined up to a constant; store a zero-mean gauge. A pressure difference is physical; absolute values from a gauge change are not.

### 4.2 Grid, staggering and differential operators

Domain `[0,Lx] × [0,Ly]` with Nx,Ny ≥ 4, dx=Lx/Nx, dy=Ly/Ny. Arrays indexed `[j,i]`, y first in ascending physical coordinates. p,c at centers ((i+1/2)dx,(j+1/2)dy), shape (Ny,Nx). u at vertical faces (i dx,(j+1/2)dy), shape (Ny,Nx+1); v at horizontal faces ((i+1/2)dx,j dy), shape (Ny+1,Nx). At periodic boundaries duplicated endpoint faces are synchronized; independent arrays/operators must not count duplicate faces in integrals. Cell divergence:

$$D\mathbf u_{j,i}=(u_{j,i+1}-u_{j,i})/dx+(v_{j+1,i}-v_{j,i})/dy.$$

Interior face pressure gradient Gp = (p_right−p_left)/dx or (p_top−p_bottom)/dy. For projection with closed walls, correction gradient on prescribed normal wall faces is zero; periodic faces wrap. Discrete Laplacian L=DG. Use consistent discrete operators, not a continuous spectral Laplacian substituted into a finite-difference projection. On the independent periodic or free interior faces, D and −G are adjoints with appropriate volume weights; this produces negative semidefinite L and allows SPD solves after gauge fixing. Test summation by parts and symmetry, with boundary work included where applicable. Scalar diffusion uses the same conservative face flux structure, but boundary fluxes depend on scalar BC rather than pressure BC. Momentum viscous stencil acts on staggered locations; tangential ghost values enforce wall velocity at the midpoint. For a stationary wall, ghost = −adjacent; for moving wall ghost = 2U_wall−adjacent. Normal wall faces are assigned exact wall-normal velocity. Corners are handled with deterministic face-based rules; lid-driven cavity discontinuity is not smoothed silently. At the two top corners use stationary side-wall normal constraints and moving top tangential ghost for interior adjacent locations. Publish corner convention; do not claim second order at singular corners.

### 4.3 Conservative scalar update and diffusion

Use first-order upwind flux F_x = u_face c_upwind and F_y analog, with centered diffusion flux −κ(c_R−c_L)/dx. Update cell averages using the net face flux divided by dx or dy. Dirichlet ghost = 2c_wall−c_adj; Neumann use specified outward normal gradient or flux with explicit sign. A homogeneous Neumann boundary has zero diffusive flux, independent of adjacent scalar value. With closed impermeable walls no advective flux crosses; periodic flux is identical on opposite faces. Prescribed scalar inflow/outflow is deferred unless a separately specified compatible velocity regime exists. At an impermeable wall, no advection from ghost scalar. For constant coefficient uniform grid and explicit forward Euler use conservative safe condition

$$dt\max_{cells}(a_{out}+d_{out})\le C_{safe}\le 0.8,$$

where a_out is sum of outward positive normal speeds divided by corresponding cell spacing, d_out is sum of outgoing diffusion coefficients (κ/h² on internal faces, 2κ/h² on Dirichlet faces, zero on homogeneous Neumann); for periodic constant velocity this reduces to `dt*(|u|/dx+|v|/dy+2κ*(1/dx²+1/dy²)) <= C_safe`. Nonzero prescribed Neumann/source may violate a maximum principle physically. No clipping as a substitute for positivity. For divergence-free source-free velocity and nonnegative initial/boundary scalar, this monotone update preserves nonnegativity within roundoff if the actual local weights meet the criterion. For pure diffusion a discrete Fourier mode decays by the forward-Euler factor, independent analytic continuous solution is used for convergence. Time accuracy is first order, centered interior diffusion spatial accuracy second order. Upwind advection is first order spatially; do not claim high-order transport from smooth interpolation in the renderer. An optional implicit backward-Euler diffusion implementation may use sparse SPD solve and remove explicit diffusion stability restriction, but must independently verify its accuracy and maximum principle before exposure; not required for v1.0.

### 4.4 Momentum predictor and pressure projection

Implement a nonincremental projection with pressure-free predictor as the v1.0 baseline; naming must identify the actual nonincremental method. At time n, form

$$\mathbf u^*=\mathbf u^n+dt[-N_h(\mathbf u^n)+\nu L_v\mathbf u^n+\mathbf f^n].$$

Here N_h uses donor-cell conservative fluxes on each face-centered control volume. For the u equation, u transport through its east/west faces uses averages of adjacent u values for advecting speed; through north/south faces uses the adjacent v values averaged in x. Upwind the transported u based on the sign of that speed. Use the transposed construction for v. Use common fluxes on shared control-volume faces; where tangential ghost values enter use the declared BC. For fixed normal faces skip evolution; set prescribed normal values before projection. For v1.0 fixed walls have zero normal velocity; periodic channels use a body force, not pressure outlet. Compute local momentum CFL/diffusion rate on actual staggered control volumes, including ghost contributions, with the same conservative safety budget; for incompressible data enforce an additional conservative global bound from max absolute components and diffusion. Reject a user-fixed dt above admission, rather than silently subdividing; adaptive mode logs substeps. Recalculate before each step and limit the last step to exact final/event time. Explicit scheme is not unconditionally stable; pressure projection does not cure transport instability. Limit dt growth (default ≤1.25× previous) and do not accept nonfinite fields.

Pressure correction solves

$$L p=\frac{\rho}{dt}D\mathbf u^*,\quad \mathbf u^{n+1}=\mathbf u^*-\frac{dt}{\rho}Gp.$$

For closed or periodic domains, check compatibility integral of RHS before removing its mean. A tiny mean consistent with roundoff may be removed and recorded; a meaningful nonzero imbalance is a boundary/assembly failure, not silently fixed. Solve `−L p = −ρ/dt D u*` with zero-mean gauge. For all-periodic grids use discrete FFT eigenvalues `−4 sin²(π kx/Nx)/dx² −4 sin²(π ky/Ny)/dy²` for L, zero mode set to 0; for homogeneous-Neumann or mixed periodic/Neumann rectangular grids use verified sparse gauge-reduced SPD matrix (remove row and column of reference pressure, solve then subtract mean); optionally DCT later. CG only on SPD; preconditioner positive definite; check solver info and true residual on full original operator after gauge shift. A solver returning a warning cannot be accepted because the field looks plausible. Reimpose exact normal boundaries and periodic duplicates consistently, then recompute divergence. Tangential ghost conditions are refreshed whenever operators consume them. Report pressure residual norm and postprojection divergence; for a pressure residual `r=Lp−ρ/dt D u*`, discrete identity `D u_new = −dt/ρ r` holds on consistent operators. Gate with dimensionless reference scales and absolute floors: scaled L∞ divergence ≤1e−8 on standard small reference cases; pressure residual chosen to meet this, including near-zero RHS. This is a target, not a universal bound for poorly conditioned grids. If failed, terminate or retry with tighter solve and preserve diagnostic reason; do not publish successful state. Velocity projection is orthogonal on free faces for zero normal BC, hence cannot increase discrete face kinetic energy except roundoff; the full forced/viscous/advection step may legitimately change energy.

### 4.5 Diagnostic semantics and errors

Use face-weighted discrete energy (unique free faces and appropriate boundary half-cell weights); UI may show center-interpolated energy only as separately labeled approximation. Compute cell velocity by averaging adjacent faces, cell pressure directly, and vorticity via consistent differences at vertices then average to cells, or a documented cell-centered stencil with ghost BC; record location and interpolation. Circulation of a closed curve via line quadrature is an approximate diagnostic. Physical momentum and energy balances require boundary work and source terms; do not demand conservation in a driven cavity. Report integrated scalar mass, net boundary flux and source, scaled balance residual, min/max; flow divergence L2/L∞, pressure residual, kinetic energy, enstrophy, max speed, CFL, timestep, wall flux, elapsed physical time, solver iterations. Signed vorticity colormap centered at zero with explicit scale. Use relative L2 = norm(error)/max(norm(reference), declared absolute scale floor). For near-zero reference use scaled absolute error; avoid percentage on zero. Every test declares norm, sampling positions, scales, resolution, physical duration, timestep, backend and precision.

For convergence use at least 3 resolutions, common physical time, same analytical case, dt selected to separate temporal/spatial order where possible, `p=log(e_h/e_h/2)/log 2`; if errors near floating point floor, report inconclusive. The cavity benchmark is a comparison to published numerical profiles, not an exact solution or experimental validation. Incompressible 2D laminar modeling does not establish real 3D turbulent predictiveness. NASA verification guidance: https://www.grc.nasa.gov/www/wind/valid/tutorial/verassess.html and https://www.grc.nasa.gov/www/wind/valid/tutorial/tutorial.html. Ghia, Ghia & Shin, JCP 48 (1982), 387–411, DOI https://doi.org/10.1016/0021-9991(82)90058-4. Acquire and verify reference samples with permitted provenance; do not copy unexplained online tables or label numerical benchmark as physical experiment.

### 4.6 Admission and complexity

For N=NxNy, explicit updates, divergence and diagnostics O(N); periodic FFT pressure O(N log N) time/O(N) memory. Sparse iterative solve O(kN) arithmetic for k iterations on fixed-degree stencil, k depends on condition number and preconditioner; sparse direct solve fill is not O(N) in general. No dense N×N pressure matrix. Default grid 128×128, normal interactive maximum 512×512; CLI may admit larger only by byte budget (default total estimated working set 1 GiB, configurable within host limits) and explicit max step count (default 100,000), max frames (2,000), max output (2 GiB). Include array copies, pressure solver workspace, snapshots, encoding frame buffers and stored fields in estimate. Refuse before allocation, including malicious declared dimensions or overflowing multiplication; use Python integer checked arithmetic. Optional memory mapping/chunking later; no all-frame RAM requirement. Stable CFL may require many steps; show cost estimate and allow cancel. No claim that full speed is real-time on arbitrary hardware.

## 5. Data, API and reproducibility contract

Commit JSON Schema draft 2020-12 and an equivalent typed runtime validator; JSON Schema alone cannot enforce cross-field numerical constraints. All lengths are SI, and time is physical seconds; display units convert at the boundary. Reject duplicate keys, unknown fields except explicitly namespaced `extensions`, NaN/Inf, excessive nesting and unsupported schema majors. Default values are materialized before canonical hashing. JSON numbers must be finite; booleans are not numeric fields. UUID or stable slug identifiers are unique; names are display-only and cannot be filesystem paths. Project has no executable expressions; sources and initial conditions use allowlisted typed primitives, not eval or arbitrary Python. Below is a valid target shape to implement and test, not an already existing file.

```json
{
  "schema_version": "1.0.0",
  "id": "periodic-vortex-01",
  "title": "Taylor–Green vortex",
  "model": "incompressible_2d",
  "grid": {"nx": 64, "ny": 64, "lx_m": 6.283185307179586, "ly_m": 6.283185307179586},
  "fluid": {"density_kg_m3": 1.0, "nu_m2_s": 0.02},
  "boundary": {
    "left": {"kind": "periodic"}, "right": {"kind": "periodic"},
    "bottom": {"kind": "periodic"}, "top": {"kind": "periodic"}
  },
  "initial": {"kind": "taylor_green", "amplitude_m_s": 1.0, "mode_x": 1, "mode_y": 1},
  "body_force": {"kind": "constant", "value_m_s2": [0.0, 0.0]},
  "scalars": [{"id": "dye", "unit": "1", "diffusivity_m2_s": 0.005,
    "initial": {"kind": "gaussian", "center_m": [3.0, 3.0], "sigma_m": 0.25, "amplitude": 1.0},
    "boundary": {"left": {"kind":"periodic"}, "right":{"kind":"periodic"},
      "bottom":{"kind":"periodic"}, "top":{"kind":"periodic"}}, "source": {"kind":"none"}}],
  "solver": {"method": "mac_donor_projection", "precision": "float64", "backend": "cpu",
    "timestep": {"mode": "adaptive", "max_dt_s": 0.01, "safety": 0.5},
    "pressure": {"method": "auto", "rtol": 1e-10, "atol": 1e-12, "max_iterations": 10000}},
  "run": {"duration_s": 2.0, "sample_period_s": 0.05, "seed": 42},
  "view": {"field": "vorticity", "palette": "diverging", "range_mode": "fixed", "range": [-2.0, 2.0]},
  "extensions": {}
}
```

Allowed model tags `scalar_2d` and `incompressible_2d`. A scalar-only project may omit fluid properties and define `velocity` as zero, constant, or analytical periodic divergence-free Taylor–Green field; velocity and momentum-solving modes are mutually exclusive. Validate analytical mode constraints (equal physical wavenumbers for the simple Taylor–Green definition; for unequal wavenumbers use a streamfunction construction with properly scaled components or reject). Grid dimensions integer; positive lengths and finite spacing; positive duration and sample interval; safety in (0,0.8]; nonnegative diffusivities; density positive; seed integer 0..2^64−1. For a wall, boundary object adds `tangential_speed_m_s` (signed along +y for left/right, +x for top/bottom), normal velocity is fixed zero; only allowed combinations are all periodic, all wall, or paired periodic x with wall y (and rotated counterpart if tested). The baseline supports stationary walls or constant tangential speed; no arbitrary time expressions. Scalar boundary `dirichlet` has `value`; `neumann` has `outward_gradient_per_m`, default zero only when materialized; periodic scalar must match fluid periodic axes. Constant source value is in scalar units/s; optional source shape is explicit. Initial primitive tags `uniform`, `gaussian`, `rectangle`, `disk`, `fourier_mode`, `taylor_green`, `rest`, `poiseuille`, `couette` are typed and model-specific. Define each shape's sampling (center sample or cell average); do not conflate. Gaussian near periodic seam is evaluated with shortest wrapped displacement when explicitly periodic; for analytical convergence use a smooth Fourier mode rather than nonsmooth minimum-image derivatives. Initial flow arrays are admitted only through validated typed import, and projection of non-solenoidal input must be an explicit, logged option. Provide a dry-run preview of the corrections. No silent flow reset.

### 5.1 Result format

Project directory `.afluid` is a directory bundle in v1.0. It contains `project.json`, `runs/<run-id>/manifest.json`, `diagnostics.csv`, `frames/index.json`, arrays as `.npy` (or `.npz` with strict decompression limits), `checkpoints/`, `exports/` and `logs/`. Never use pickle or numpy allow_pickle=True. Frame entries include integer sequence, physical time, accepted-step index, relative file path, dtype, shape, grid location, unit, checksum and semantic role; cell-centered and staggered fields are not interchangeable. `manifest.json`: schema version, run ID, status, project canonical SHA256, exact materialized project, backend name/version, git revision if available, NumPy/SciPy versions, OS/CPU/thread configuration, seed and RNG algorithm, initial/accepted dt sequence, warning/error codes, frame list hash, optional parent checkpoint, diagnostics units, scientific scope and validation state. Use relative confined paths, reject symlinks/reparse points escaping root, verify sizes/hashes before allocation, and atomic rename of files with a transaction marker/manifest committed last. File locks prevent two writers to the same run; use unique temp siblings and explicit overwrite policy. Cancelled or failed runs remain visibly partial with complete accepted frames only; never reuse an old run ID to hide failure. Loading unsupported majors returns a structured error; minor migrations preserve original backup and have explicit mapping and roundtrip tests.

Schedule snapshots at exact requested physical times by limiting step to next event rather than interpolating unless interpolation explicitly requested. Time at t=0 included. If final duration is not a multiple of sample interval, include final once; no duplicate near floating-point equality. Use integer event index × interval and a relative time tolerance to avoid repeated increments and zero steps. Checkpoint includes raw staggered state, scalar fields, current time, next event index, step controller state and RNG state; resume on same pinned backend should match uninterrupted output within strict reference tolerance. User can fork a checkpoint with changed physics but new run identity and lineage; not labeled a resume.

### 5.2 Public Python SDK and CLI

Expose immutable `Project`, `GridSpec`, `SolverSpec`, `BoundarySpec`, `RunOptions`, `RunResult`, `FieldFrame`, `DiagnosticRecord` and structured `ValidationIssue`. Proposed Python signatures: `load_project(path) -> Project`, `validate(project) -> list[ValidationIssue]`, `estimate(project, limits=None) -> ResourceEstimate`, `run(project, *, output, on_progress=None, cancel=None, limits=None) -> RunResult`, `open_run(path) -> RunResult`, `frame(result, index, field) -> FieldFrame`, `resume(checkpoint, *, output, cancel=None) -> RunResult`, `export(result, *, kind, path, view=None, timeline=None) -> ExportResult`, `experiment(name, **parameters) -> Project`, `compare(result, reference) -> ComparisonReport`, `sweep(project, parameter, values, *, output) -> SweepResult`. Callback receives immutable lightweight event; errors propagate as typed exceptions and never masquerade as success. Document whether frame is read-only memory-mapped data or copy. No Qt dependency for SDK/CLI. Test the API via installed wheel from a working directory outside repository.

```
aetherfluid doctor --json
aetherfluid list-experiments
aetherfluid init --experiment taylor-green --output vortex.afluid
aetherfluid validate vortex.afluid --json
aetherfluid run vortex.afluid --output runs/vortex --json
aetherfluid inspect runs/vortex --json
aetherfluid compare runs/vortex --reference taylor-green --json
aetherfluid sweep vortex.afluid --param fluid.nu_m2_s --values 0.01,0.02,0.04 --output sweeps/vortex
aetherfluid export runs/vortex --kind png --field vorticity --frame 10 --output vortex.png
aetherfluid export runs/vortex --kind mp4 --field vorticity --fps 30 --output vortex.mp4
aetherfluid export runs/vortex --kind scientific --output vortex-data
aetherfluid resume runs/vortex/checkpoints/latest.json --output runs/resumed
aetherfluid studio [project-path]
```

CLI exit codes: 0 success, 2 invalid usage/config, 3 missing capability, 4 numerical failure, 5 resource rejection, 6 IO/schema error, 7 verification failed, 130 user cancellation. JSON mode emits a single machine-readable result on stdout, progress and warnings to stderr; nonzero exit has stable error code and reason. `doctor` checks actual local binaries and Qt support without downloading. `--help` is available headlessly. Paths support spaces, Greek and Unicode, Windows drive letters. No shell interpolation of project paths. Installation scripts and commands below must be tested literally, not only via imports. Expose status `queued/running/completed/cancelled/failed` with legal transitions; cancel and complete race resolved under lock, only one terminal state.

## 6. Studio and scientific visual language

Native Qt desktop: top command bar (new/open/save, validate, run/pause/cancel, physical time, export), project tree/experiment library at left, central field canvas with pan/zoom and aspect lock, right inspector for grid/physics/BC/source/field/probe, bottom dock for synchronized timeline, diagnostics and comparisons. Dark/light high contrast themes; keyboard shortcuts, tab focus, tooltips with units, scalable labels and no color-only distinction. At 1280×720 essential controls fit or dock-scroll; larger workspace supports multiple synchronized panes. Editing a running project creates a draft; it cannot change the run snapshot. Pause stops scheduling next step; playback pause only freezes playback and is clearly different. Display actual step, total simulated time, progress, backend and precision. No spinning fake progress while solver stalled. Show a clear numerical-failure banner with details and resume/fork options where valid.

Field visualization modes: scalar concentration, speed magnitude, signed u/v, signed vorticity, gauge pressure, divergence, vectors, streamlines, pathlines and passive particles. Vector arrow lengths represent actual velocity with explicit scale or normalized direction with distinct legend. Decimate arrows for readability based on view, not by altering scientific field. Streamlines integrate frozen velocity field at one frame (RK2/RK4, step relative to grid); pathlines integrate time-dependent stored fields with declared linear interpolation and stop if frame sampling insufficient or particle leaves domain. Periodic wraps preserve physical topology; wall particles stop at crossing rather than teleport; no stochastic reinjection unless explicitly enabled as visualization-only. Dye opacity is not density. For each probe show physical coordinates, native sample location and interpolation method. Contours use established plotting algorithms, indicate interpolation and do not imply subgrid resolution. Colorbar fixed range default during playback; global auto range computed from stored frames, per-frame auto is a separately labeled mode. Diverging maps center at zero; log maps require positive values or explicit masked values. Mark invalid/masked data with distinct hatch/color and do not silently substitute zero. Maintain aspect ratio, origin and axis direction; avoid Qt downward-y leakage. Vortex overlays, streamlines and camera movement do not modify solution. Provide small multiples and reference overlays with shared units, synchronized time, and independent scale labels where necessary.

Animation timeline stores rational fps, frame count, physical time mapping, camera keyframes, field/overlay changes, annotations and hold segments. Default physical playback linearly maps output frames to nearest stored physical time with the actual shown timestamp; if interpolate, tag every interpolated sample and use linear field interpolation only for visualization. Do not interpolate categorical mask or discrete events. Render from stored arrays, not from GUI screenshots or reruns. CPU offscreen Matplotlib Agg and SVG rendering uses same semantic scene description as Qt. For SVG allow raster-embedded heatmap and vector axes/legend/arrows; document hybrid output. Export presets: journal 2400×1600 PNG at declared DPI, slide 1920×1080, poster SVG, teaching film 1920×1080 30 fps. Use accessible palettes (e.g. viridis/cividis, balanced diverging) and font fallback; verify no clipped legends/ticks; title, units, case/model/backend and time visible. Never generate decorative vortices disconnected from numerical data. Optional cinematic scenes use fades, camera keyframes, side-by-side comparisons, equation annotations and captions, not fabricated motion or AI-generated scientific fields. v1.0 includes a basic deterministic timeline editor with trim, speed, hold and caption changes; K4 expands multi-scene composition.

## 7. Twelve required editable reference experiments

Each example is a real project, with short theory note, parameters, expected qualitative and quantitative behavior, independent comparison, known limitations and suggested edits. Keep fast CI versions distinct from showcase versions. Reference values derived independently, not snapshots of the production solver.

| ID | Case and setup | Expected evidence |
|---|---|---|
| EX01 | Periodic pure diffusion, c=1+0.5 cos(2πx/L), κ>0 | mean 1; amplitude exp(−κk²t); convergence |
| EX02 | Closed-wall diffusion of localized dye | mass constant, nonnegative, variance decreases |
| EX03 | Periodic constant-speed translation of smooth scalar | exact translated Fourier mode; first-order upwind error and mass |
| EX04 | Advection–diffusion Fourier mode | translated/decayed exact solution; phase and amplitude error |
| EX05 | Analytical periodic cellular flow | particle trajectory and closed-streamline distinction; zero discrete divergence after construction/projection |
| EX06 | Projection of synthetic periodic gradient plus solenoidal field | gradient eliminated, mean velocity retained |
| EX07 | Taylor–Green vortex, square 2π domain, u=sin x cos y, v=−cos x sin y | exact continuum velocity factor exp(−2νt), pressure per derivation below |
| EX08 | Plane Couette, stationary bottom, moving top, periodic x | u=U y/H, v=0; steady linear profile |
| EX09 | Plane Poiseuille, periodic x, two fixed walls, constant f_x | u=f_x y(H−y)/(2ν); flow rate per depth f_x H³/(12ν) |
| EX10 | Lid-driven cavity Re=100, no-slip, top speed U | steady centerline comparison with Ghia numerical data, corner limitation |
| EX11 | Periodic shear-layer roll-up at declared resolution, perturbation and ν | vorticity evolution, convergence sensitivity; no turbulence claim |
| EX12 | Dye transport in decaying Taylor–Green flow | mass, boundedness, synchronized probes and video |

For EX07 pressure gauge p=ρ/4[cos(2x)+cos(2y)]exp(−4νt) for the stated u=sin x cos y and v=−cos x sin y: (u·∇)u=0.5 sin(2x) A², (u·∇)v=0.5 sin(2y) A²; −∇p/ρ balances advection. Velocity on staggered locations initialized analytically; square equal spacing yields discrete divergence zero by equal sine factors. For unequal spacing construct discrete curl of a vertex streamfunction to maintain divergence. Error compare exact solution at face coordinates and physical time, not cell averages. The baseline donor-cell scheme adds numerical diffusion; do not set a spectral-level tolerance for its Taylor–Green decay. EX08/09 compare after steady convergence or initialize exact profiles and measure one-step residual; cell-center analytic sampling and boundary ghost discretization can incur O(h²) wall offset for quadratic profile. EX10 requires steady residual threshold on velocity change per unit time, e.g. scaled L2 ≤1e−5 over 100 consecutive steps, not arbitrary animation length; compare published points via documented interpolation excluding ambiguous corner points. At 128² target normalized RMS ≤0.035 each centerline and max ≤0.08; improve resolution or scheme only without moving thresholds. If not steady within budget mark UNVERIFIED/FAILED, not approximate PASS. For EX11 initial perturbation seeded; do not compare chaotic fields pointwise across long horizons. Validate short-time convergence and diagnostic distributions; no unsupported assertion of physical turbulent behavior.

## 8. Implementation campaigns A–F — mandatory initial release

Every subcampaign below is a unique requirement with dependency, deliverables, measurable acceptance gate and falsifier. Implement in topological order; parallel work is permitted only on disjoint ownership surfaces. All acceptance tests use the real public or production code path unless explicitly oracle-only. Every numeric tolerance is prospective and must be fixed before measurement. Gates marked as targets are not observed results. Store evidence under `reports/<campaign>/<id>/` with command, actual revision, environment, seed, exit status, artifact hashes and raw results. If a target is unattainable, diagnose the method/fixture; do not silently weaken it. All 30 must close before a v1.0 claim. Use `pytest -m scoped` only if marker really selects relevant tests; full matrix at F5.

### Campaign A — Foundations and core contract

#### A1 — Repository and dependency baseline
- **Depends:** none. **Implement:** inspect existing repository, branches and CI; preserve working code. Lock Python/core/desktop/dev wheels for both platforms, project metadata, editable install, standalone CLI version/doctor, dependency and license manifests. Add ADR for Cartesian CPU reference, no network on execution.
- **Accept:** clean venv installed package imports with no Qt in core, `doctor --json` identifies capabilities, tests from outside checkout on Windows and Ubuntu; actual versions/hashes recorded. **Attack:** missing optional packages, unavailable display, offline installation using wheelhouse; no hidden download.

#### A2 — Typed projects, units and schema
- **Depends:** A1. **Implement:** validated immutable schema in §5, typed BC/initial/force models, materialized defaults, error paths, schema evolution and JSON examples. Convert display units once at API edge; require valid scalar/velocity regime combination.
- **Accept:** valid example roundtrips identically in canonical form; 100+ seeded invalid mutations rejected with path-specific error; schema/runtime agree on primitive cases. **Attack:** bool dimensions, NaN, duplicate keys, wrong wall normals, unsupported future model, excessive lengths.

#### A3 — MAC grid and discrete operator foundation
- **Depends:** A2. **Implement:** face/cell layout, coordinate helpers, periodic duplicate synchronization, ghost BC, divergence/gradient/Laplacian and separate scalar flux interfaces. Vectorize with NumPy; document independent faces and signs.
- **Accept:** on rectangular 7×13, 16×16 and 31×9 grids constant derivatives zero, discrete summation-by-parts scaled residual ≤1e−12, `D(Gp)` matches assembled L ≤1e−12 relative; linear interior derivative exact. **Attack:** transpose dx/dy, unequal aspect, corners, periodic endpoint duplication, singleton dimension rejected.

#### A4 — Runtime, storage and resource admission
- **Depends:** A2–A3. **Implement:** immutable run snapshot, scheduler, event times, cancellation, checkpoint manifests, atomic writes, budgets for buffers/steps/disk and strict `.npy` load. Establish state machine and structured failure codes.
- **Accept:** interrupted save leaves previous project readable; noninteger sample schedule emits t=0 and final once; resume identical timestep sequence and fields within 1e−12 on deterministic fixture; admission rejects oversized shape before allocation. **Attack:** truncated NPY, path traversal, concurrent writer, disk-full, cancel/complete race.

#### A5 — SDK/CLI vertical slice
- **Depends:** A1–A4. **Implement:** public signatures and CLI from §5, first executable diffusion-only 1-step case with real frames (B1 solver may be completed here as shared prerequisite). Error code mapping, package import smoke, strict JSON stdout and progress.
- **Accept:** SDK and CLI same project produce equal configuration hash and identical float64 fields on same host; `init/validate/run/inspect` commands work outside checkout; invalid input nonzero. **Attack:** spaces/Greek in path, no write access, headless host, cancellation. Do not advertise absent B–F functions.

### Campaign B — Scalar transport and diffusion

#### B1 — Explicit finite-volume diffusion
- **Depends:** A3, A4. **Implement:** centered diffusion face flux with periodic, Dirichlet and Neumann BC; conservative forward-Euler update; diffusivity=0 identity, mass/flux diagnostics and actual dt bound. Use 1D mode embedded in 2D for independent check.
- **Accept:** EX01 on 32/64/128 grids with dt proportional to h² gives observed order ≥1.8 on nonfloor errors; periodic mass error ≤1e−11 normalized; EX02 nonnegative and variance nonincreasing at safe dt. **Attack:** Dirichlet factor 2, negative κ, asymmetric spacing, unsafe timestep.

#### B2 — Prescribed-velocity conservative advection
- **Depends:** B1. **Implement:** shared upwind face flux, positive/negative velocity, periodic wraps, zero normal wall flux and analytically divergence-free velocity construction via discrete curl where necessary. Never apply generic interpolation to replace conservative flux.
- **Accept:** EX03 smooth periodic wave translated ±x and ±y, order ≥0.8 on 32/64/128 with fixed CFL; constant field preserved for discrete solenoidal flow ≤1e−12; mass error ≤1e−11. **Attack:** nonzero normal wall velocity, wrong donor sign, duplicate periodic flux, divergent imported velocity.

#### B3 — Coupled advection–diffusion and sources
- **Depends:** B1–B2. **Implement:** one conservative combined explicit step, safe sum of advection/diffusion rates, constant and typed localized sources, boundary integral and cumulative source budget. Source-free positivity no clipping.
- **Accept:** EX04 phase/amplitude converge toward independent analytic mode; mass balance residual ≤1e−10 normalized on 100 steps; uniform source increases mean by s*t to ≤1e−12 on periodic domain. **Attack:** separately stable processes whose combined rate exceeds bound; nonzero outward Neumann gradient sign; source physically drives negative values (report, don't clip).

#### B4 — Timestep controller and solver diagnostics
- **Depends:** B3, A4. **Implement:** local outgoing rate, adaptive bound and growth limit, fixed step rejection, event split, finite checks, per-step log including requested/effective dt and governing constraint. Treat zero rates as unconstrained by physics, still cap by event/max_dt.
- **Accept:** across 100 randomized small fields every accepted dt satisfies logged local bound recomputed independently; 10×unsafe fixed step fails before state mutation; final event error ≤1e−12 scaled. **Attack:** dt underflow, zero speed and κ, extremely small cells, changing velocity exceeding prior bound.

#### B5 — Scalar experiment suite and independent reference
- **Depends:** B1–B4, A5. **Implement:** EX01–05 project presets, analytic Fourier solution, scalar budget CSV and documented optional FiPy comparison with equivalent boundary and time discretization (not required dependency). Separate reference code from production.
- **Accept:** five cases run via CLI, analytic/conservation gates pass, two repeat runs equal same-host arrays; generated CSV values checked against raw arrays. **Attack:** swapped axes, wrong units, phase sign, scalar ghost leakage and source accounting. Preserve error curves even if nonmonotone.

### Campaign C — Incompressible flow and vortices

#### C1 — Pressure Poisson and projection
- **Depends:** A3, A4. **Implement:** periodic FFT with discrete eigenvalues; sparse gauge-fixed SPD solve for wall/mixed regimes; compatibility check, actual solver residual and divergence verification. Do not hide nonzero net flux by subtracting mean.
- **Accept:** synthetic periodic gradient plus discrete curl on 32×48, mixed and closed wall manufactured pressure fields; gradient eliminated, free solenoidal component retained within scaled L2 1e−9; divergence ≤1e−8; constant gauge shift immaterial. **Attack:** nonzero incompatible RHS, disconnected gauge not supported, CG nonconvergence, incorrect continuous eigenvalues, dt/ρ scaling.

#### C2 — Momentum flux and viscosity
- **Depends:** C1, B4. **Implement:** donor-cell staggered conservative convective fluxes, centered viscous stencil, wall tangential ghost values and constant acceleration; protect fixed normal faces. Use flux sharing and no dense operators.
- **Accept:** uniform periodic flow stays uniform to 1e−12 scaled over 100 steps; diffusion-only shear mode converges at ≥1.8 with dt∝h²; summed periodic convective flux cancels ≤1e−11 scaled. **Attack:** reversed velocity, wall ghost sign, unequal grid, zero ν, conflicting normals, nonfinite acceleration.

#### C3 — End-to-end flow stepping and passive scalar coupling
- **Depends:** C1–C2, B3–B4. **Implement:** predictor/projector, dt recalculation, scalar update driven by declared time-level velocity (use u^n for both updates in first-order baseline), accepted-state transaction, initial solenoidality checks and wall conditions. Store p at correction time with documented approximation.
- **Accept:** 100 periodic and closed steps yield scaled max divergence ≤1e−8 each, zero normal wall flux and nonnegative source-free dye; no change if pressure solve fails. **Attack:** reject mismatched scalar periodicity, stalled pressure solver, stale velocity in timestep budget, state partially mutated on error.

#### C4 — Wall channels, cavity and flow configuration
- **Depends:** C3. **Implement:** periodic channel Couette/Poiseuille, cavity lid BC and typed parameter presets, steady-state criterion, centerline and flow-rate probes. Validate no-slip via reconstructed boundary trace, not adjacent cell value.
- **Accept:** Couette linear profile normalized L2 ≤0.005 at 64² after convergence; Poiseuille normalized L2 ≤0.01 and discharge relative error ≤0.01 at 64 cells across channel; cavity all wall normals zero. **Attack:** reversed lid, zero viscosity steady Poiseuille invalid, incorrect half-height convention, corner double assignment, premature steady classification.

#### C5 — Vortex experiments and physical diagnostics
- **Depends:** C3–C4. **Implement:** Taylor–Green, shear layer, passive dye coupled flow, vorticity, discrete energy/enstrophy, projection energy test and reproducible perturbation. Store diagnostic definitions and pressure gauge.
- **Accept:** Taylor–Green velocity at t=0.5, ν=0.02, 2π box, 64² relative L2 ≤0.10 and convergence at ≥0.7 across 32/64/128; unforced decaying case energy trend consistent with dissipative scheme; projection alone never increases face energy beyond 1e−12 scaled. **Attack:** sign of curl, fake conserved energy in driven cavity, comparing centered to face samples, pressure sign reversal.

### Campaign D — Verification laboratory and experiments

#### D1 — Analytic reference and manufactured fields
- **Depends:** B5, C5. **Implement:** independent analytical evaluator for all soluble cases; discrete Poisson oracle built separately for tiny grids; manufactured smooth source terms with sign/unit derivation; normalized error metrics and masks.
- **Accept:** exact synthetic arrays produce zero errors; injected 1% perturbation measured as prescribed; finite-difference derivative consistency and independent dense tiny-grid solve agree ≤1e−10. **Attack:** oracle imports production gradient or same incorrect coordinate mesh; mismatched timestamp and unit; zero reference norm.

#### D2 — Convergence and conservation reports
- **Depends:** D1. **Implement:** automated three-level grid/time refinement, fixed physical horizon, separate dt vs h studies, CSV/JSON curves, observed order and inconclusive-floor flag. Mass flux/source, projection residual and divergence cross-checks.
- **Accept:** B1/B2/C5 prescribed order gates reproduced, no false p when error hits floor; sample counts and resource totals recorded. **Attack:** compare different physical time, change viscosity with resolution, normalize away near-zero errors, discard unfavorable grid.

#### D3 — Published cavity benchmark
- **Depends:** C4, D1. **Implement:** provenance-checked Ghia Re=100 centerline dataset (or independently transcribed verified subset with rights), interpolation to actual points, steady residual, error tables and plotted reference markers. Document numerical benchmark vs experiment.
- **Accept:** 128² cavity satisfies §7 gates or refine without weakening criteria; both centerlines, signed values and steady residual recorded, no skipped inconvenient samples. **Attack:** Re mismatch, top/bottom coordinate flip, wrong x/y components, using only maximum speed, declaring steady on low dt.

#### D4 — Full experiment catalogue and parameter sweeps
- **Depends:** D1–D3. **Implement:** all 12 editable examples with theory, units, scripts, reference diagnostics; deterministic serial sweep, one run ID per parameter, cancellation and partial results, comparison view data. Validate changes before running each.
- **Accept:** every example completes fast profile with specified reference/invariant gates; sweep over three ν values gives distinct project hashes and physically ordered EX07 decay; invalid parameter rejected. **Attack:** duplicate values, failed middle job, mutated base project, duplicate run IDs, stale output reused as new evidence.

#### D5 — Reliability, adversarial science and workload harness
- **Depends:** D2–D4, A4. **Implement:** seeded property tests, BC sign checks, nonfinite rejection, resource/timestep exhaustion, checkpoint parity, reproducibility matrix and benchmark runner described in §11. Store failing cases and actual evidence.
- **Accept:** 200 small admissible randomized scalar/projection fixtures with all invariant gates; one reproducible numerical-failure case and one resource rejection verified; reference suite reports machine-readable totals, not only console text. **Attack:** deliberately invert flux or gradient sign and verify tests fail; mutation test cannot count as passed production run.

### Campaign E — Scientific desktop studio

#### E1 — Workspace, editor and persistence
- **Depends:** A2, A4, D4. **Implement:** Qt shell, editable project inspector, live validation, new/save/open, undo/redo on draft, experiment browser, dirty indicator and unsaved change dialog. No physics logic in UI.
- **Accept:** Qt test opens each preset, edits ν, saves and reloads exact draft, undo/redo restores value; 1280×720 controls reachable, keyboard focus path works. **Attack:** corrupt project, disabled unsupported BC, stale saved state, Unicode paths, user cancels dialog.

#### E2 — Run controller and synchronized timeline
- **Depends:** E1, C3, D5. **Implement:** worker bridge and bounded latest-frame queue; progress, pause/resume/cancel, immutable snapshot, run history, seek/playback by actual times and run-vs-view state. Export not yet required here.
- **Accept:** run, pause for at least 0.5 s with no new scheduled step after in-flight completion, resume and finish; cancel emits one terminal state and retains frames; UI timer p95 delay <100 ms on reference workload (record hardware). **Attack:** rapid run clicks, close during work, worker exception, stale event from prior run, snapshot mutated by editor.

#### E3 — Field rendering, vectors and contours
- **Depends:** E2, C5. **Implement:** all §6 scalar/vector field modes, aspect-correct coordinates, fixed/global color ranges, legends, contour overlay, selected field and probe coordinate/value. Use shared semantic scene.
- **Accept:** asymmetric known field maps four corners and arrow directions correctly; selected probe matches reference within interpolation tolerance; signed maps zero midpoint, no clipping at 720p. **Attack:** all-constant/zero range, NaN display, axis flip, periodic duplicate, pressure gauge comparison.

#### E4 — Streamlines, pathlines and comparison dashboards
- **Depends:** E3, D2–D4. **Implement:** frozen streamline and time-dependent pathline integrators, particle seeding, periodic topology, synchronized comparison plots, diagnostics and analytic overlays. Separate visual particles from solver state.
- **Accept:** constant field streamline straight, periodic pathline crosses and wraps correctly; rotation fixture endpoint error ≤0.01 L with appropriate step; changing overlay leaves run hash unchanged; compare two runs on common physical times with labels. **Attack:** stagnant velocity, wall collision, interpolation across missing frames, long path resource cap, autoscale misleading comparison.

#### E5 — UX refinement, accessibility and offline studio smoke
- **Depends:** E1–E4. **Implement:** high-quality themes, accessible palettes, keyboard controls, responsive docks, helpful error panels, software raster fallback, packaging-independent startup and screenshot suite. Provide polished showcase layouts for vortex/cavity/scalar experiments.
- **Accept:** actual screenshots at 1280×720 and 1920×1080 reviewed for clipping/readability; Qt test covers edit-run-inspect-seek-save; launch without GPU or network; no orphan workers after close. **Attack:** high DPI 150%, missing font, display unavailable (CLI still works), bad project, non-English paths.

### Campaign F — Exports, interoperability and initial release

#### F1 — Publication-grade PNG/SVG
- **Depends:** E3–E5. **Implement:** headless scene renderer, export presets and custom dimensions, legend/units/time, vector curves/arrows and documented hybrid SVG field. Atomic writes with overwrite confirmation.
- **Accept:** decode PNG dimensions exactly, parse SVG XML and verify text/embedded image and bounds; golden semantic screenshot tests with bounded pixel tolerance per platform; exported field metadata matches stored frame. **Attack:** missing fonts, zero range, overly long titles, invalid output path, renderer accidentally recomputes physics.

#### F2 — Timeline and actual MP4 encoding
- **Depends:** F1, E2. **Implement:** deterministic frame plan, trim/speed/hold/caption editor, local FFmpeg pipe or bounded temp sequence, ffprobe verification, progress and cancellation. Frame manifest maps every output frame to source time; default 1080p/30 fps.
- **Accept:** encode a 3 s 90-frame 1920×1080 film, ffprobe confirms frame count/rational rate/dimensions and duration within 1 frame, sample decoded frames match selected scientific states; repeat has identical frame plan (bitwise codec output not required). **Attack:** missing FFmpeg, encoder failure, disk full, cancellation, malicious file name, nonmonotonic timeline.

#### F3 — Scientific exchange, SDK and CLI closure
- **Depends:** F1–F2, D4, A5. **Implement:** CSV probes/diagnostics, raw NPY field bundle with schema/hash/units/location, optional VTK XML through verified library only if available, exchange contracts §10, CLI export/sweep/compare/resume parity. Ship self-contained exchange examples.
- **Accept:** reimport roundtrip exact float64 arrays and metadata; independent NumPy script reconstructs scalar mass and divergence within 1e−10 scaled; CLI/SDK export results agree; corrupted hash rejected. **Attack:** wrong staggered location, wrong endian, object dtype, traversal, missing field/time units. No claim of live sibling integration without observed test.

#### F4 — Installation, distribution and documentation
- **Depends:** E5, F3. **Implement:** native install/launch scripts, wheelhouse workflow, pinned dependencies, doctor, user guide, theory/limits, examples, notices and SBOM. No mandatory external solver, no admin required for venv path. Document FFmpeg acquisition and offline verification.
- **Accept:** fresh Windows/Ubuntu setup following literal commands, installed wheel import and CLI from outside checkout, network-disabled run/export, uninstall removes only owned environment. Review upstream licenses against actual selected binaries. **Attack:** no ffmpeg, Python version mismatch, partial install, spaces in path, no network, rerun installer idempotence.

#### F5 — Release integration and evidence closure
- **Depends:** A1–F4. **Implement:** full CI matrix, requirement/claim/assumption ledger, independent verification and falsification pass, regression suite, reproducibility and benchmark records, screenshots and one actual demo MP4. Review PR diff and release notes; no merge without authority.
- **Accept:** all 30 A–F entries VERIFIED on applicable evidence; clean native matrix green on exact final commit, 12 experiments reproducible, public CLI workflows work, all mandatory exports decode and offline CPU lane pass; no open critical defects. **Attack:** stale green CI, skipped mandatory tests, fixture circularity, weakened thresholds, optional backend absent, package import from checkout only. Any remaining material gap makes v1.0 NOT COMPLETE.

## 9. Campaigns G–L — advanced expansions

The following are independently gated future engineering requirements, not aspirational feature names. Each has a bounded initial model and explicit acceptance gate. Never expose an advanced method until its own tests pass. The implementation session may execute one or several campaigns in dependency order after v1.0 closure; keep native CPU operation and the old schema compatible. If a capability is optional, its absence is a supported state, but acceptance of that capability itself requires real execution where advertised. A passing base lane does not certify optional backends. New backend/model tags are explicit; no existing project changes solver without user choice. Preserve old example hashes and regression outputs where semantically applicable; version a changed method rather than silently overwrite. Additional complexity targets are conditional and may not override scientific validity.

### Campaign G — Higher-order transport, geometry and 3D

#### G1 — Bounded second-order scalar transport
- **Depends:** F5, B3. **Implement:** MUSCL piecewise-linear reconstruction with minmod or monotonized-central limiter, conservative face flux, SSPRK2 time integration for explicit advection; compatible diffusion update and stage-level CFL checks. Use periodic and closed-wall modes first. Document TVD guarantee only under stated 1D scalar assumptions; no universal multidimensional monotonicity claim.
- **Accept:** smooth periodic sinusoid at fixed CFL, 32/64/128 grids gives observed order ≥1.6 in L1 and improves finest-grid error versus B2 at equal resolution; step-profile 1D test preserves range within 1e−12 and conserves mass ≤1e−11. **Attack:** limiter at zero slope, sign change, new extrema near seam, stage CFL violation, incorrect diffusion time-level. Keep baseline selectable.

#### G2 — Geometry, imported meshes and topology validation
- **Depends:** F5, A2. **Implement:** versioned polygon/mesh model, rectangles/circles/polygons with units, meshio candidate import for VTK/Gmsh formats, orientation/degeneracy/nonmanifold and bounds validation, preview and deterministic voxelization of static solid obstacles onto Cartesian cells. This is a geometry layer, not a cut-cell solver. Record signed area, resolution, mask and geometry hash. No arbitrary CAD repair promise.
- **Accept:** polygon area and centroid agree with independent shoelace fixtures ≤1e−12 scaled; circle mask area error decreases with refinement and ≤3% at 128 cells across diameter; imported simple mesh roundtrips connectivity/units; invalid topology rejected. **Attack:** self-intersection, holes with reversed orientation, duplicate nodes, huge declared counts, NaN vertex, path traversal. A polygon feature may not claim physically exact boundary representation.

#### G3 — Static masked-domain pressure and momentum
- **Depends:** G2, C1–C3. **Implement:** staircase obstacle BC on solid-fluid faces, face-based fluid connectivity, one pressure gauge per connected component, compatibility check per component, no normal flux at solid interface, tangential ghost wall condition and conservative scalar masking. Reject unsupported isolated sliver/topology or implement well-defined zero-degree treatment. Never use Cartesian FFT across masks.
- **Accept:** two disconnected fluid chambers independently project to scaled divergence ≤1e−8 and have zero interface flux; scalar mass conserved in each closed component ≤1e−10; grid-aligned rectangular obstacle symmetry within 1e−6 on symmetric fixture; verify pressure matrix SPD after independent gauge removal. **Attack:** global-only gauge, diagonal-touch false connectivity, obstacle touching boundary, isolated one-cell pocket, pressure leaking through solid, resolution-dependent drag reported without convergence.

#### G4 — Three-dimensional structured incompressible core
- **Depends:** G1, C3, D5. **Implement:** x/y/z staggered faces and cell fields, 3D flux/viscosity/pressure operators, periodic FFT and closed-wall sparse reference, 3D timestep and memory accounting, z-directed BC and vorticity vector. Limit initial 3D to rectangular boxes; no turbulence/DNS claim. CPU reference default 32³; admission before 128³ or larger. Reuse shared schema versioned extensions.
- **Accept:** 3D periodic synthetic gradient removed with scaled L∞ divergence ≤1e−8; uniform flow exact ≤1e−12, Fourier diffusion mode order ≥1.8 on 16³/32³/64³; 2D extruded invariant case agrees with 2D reference within 1e−10 for equivalent operators. **Attack:** swapped z axis, duplicate periodic planes, anisotropic grid, memory overflow, missing boundary condition. No implicit planar fallback.

#### G5 — 3D scientific field viewer and volume exports
- **Depends:** G2, G4, F1–F2. **Implement:** orthogonal slices, vector glyphs, isosurfaces via tested marching-cubes/VTK routine, streamlines, camera and crop, VTK image/rectilinear grid interchange via verified library. Software slice fallback required; optional PyVista volume rendering capability reported explicitly. Isovalue and interpolation recorded.
- **Accept:** sphere scalar isosurface radius within 2 grid spacings; slices agree with raw arrays exactly at grid locations; 3D field exported and read by independent VTK/mesh reader with shape/location/unit metadata; CPU-only slice animation 90 frames decodes. **Attack:** reversed winding, wrong origin/spacing, all-constant iso range, GPU absent, large volume admission, surface render suggests unmeasured resolution.

### Campaign H — Pressure solvers, high accuracy and unstructured foundations

#### H1 — Fast pressure solver alternatives
- **Depends:** G3, C1. **Implement:** separable DCT/FFT for compatible rectangular BC, cached matrix assembly, optional PyAMG SPD-compatible preconditioner on masked system; preserve true residual and per-component gauge. Profile before adoption, no mandatory backend. Compare finite-volume operator eigenvalues, not continuous Laplacian.
- **Accept:** random discrete manufactured p on rectangular and masked grids, methods agree in pressure differences ≤1e−8 scaled and divergence ≤1e−8; test sizes 64²–512², disclose time/setup/memory and iteration counts; no speedup claim without measured comparison. **Attack:** wrong transform type/normalization, DC singularity, stale mask cache, nonsymmetric preconditioner, loose convergence criterion.

#### H2 — Higher-order temporal projection
- **Depends:** G1, H1, C3. **Implement:** a named verified second-order fractional-step scheme (e.g. incremental pressure correction with CN diffusion and compatible second-order advection). Write derivation of intermediate pressure and wall treatment; distinguish velocity and pressure convergence. Use periodic smooth solutions first; wall accuracy must be separately assessed. Selectable method, default remains baseline until qualified.
- **Accept:** fixed fine spatial grid or discrete manufactured solution, three timestep refinements show velocity temporal order ≥1.8 away from error floor; periodic Taylor–Green and wall Couette steady conditions meet original gates; solver residual unchanged. **Attack:** startup first-step order loss, variable dt coefficients, pressure at half vs full time, wall splitting error, comparing temporal convergence in spatially dominated regime.

#### H3 — High-order periodic spectral reference
- **Depends:** G4, D2. **Implement:** periodic pseudo-spectral incompressible solver in 2D initially with Fourier projection, 2/3-rule dealiasing for quadratic products, Hermitian symmetry and explicit treatment of Nyquist modes, mean mode, viscosity integration and CFL. Use SciPy FFT; document no solid boundaries. This is a distinct model/discretization for smooth periodic research.
- **Accept:** Taylor–Green at 64² t=0.5 with adequate dt relative velocity L2 ≤1e−5; independent Fourier mode derivative and aliasing triad tests; divergence ≤1e−10 scaled, real field imaginary residual ≤1e−12. **Attack:** using discrete MAC eigenvalues in spectral mode, aliasing from product, nonsquare physical wavenumber, zero mode division, nonperiodic project rejected.

#### H4 — Unstructured scalar finite volumes
- **Depends:** G2, B3. **Implement:** triangular 2D mesh scalar diffusion/advection adapter using established library or explicitly verified cell-volume/face geometry, conservative internal flux and boundary tags. Start with orthogonal-compatible or corrected nonorthogonal diffusion where scheme justified; no full unstructured NS claim. Mesh quality gate and local stability from face area/cell volume.
- **Accept:** constant field invariant, pairwise internal flux cancellation ≤1e−12, manufactured smooth diffusion on three shape-regular meshes observed L2 order ≥1.0, mass error ≤1e−10 on closed mesh; boundary tags persist export. **Attack:** sliver cells, inconsistent orientation, nonorthogonality above supported threshold, missing boundary face, duplicate face, wrong area weighting.

#### H5 — External incompressible CFD adapter
- **Depends:** H4, F3. **Implement:** explicit optional OpenFOAM case adapter for one steady/transient laminar cavity or channel tutorial with pinned distribution, process runner, typed case fields, solver log parsing, mesh/time import and documented Linux/WSL setup. Do not execute arbitrary scripts embedded in imported cases. Separate license review, external executable version and capability checks.
- **Accept:** actual pinned solver runs local tutorial offline and exports mesh/velocity/pressure; centerline profile meets D3 threshold and dimensions/units verified; missing executable gracefully unavailable while all core tests pass. **Attack:** divergent residual, missing output time, invalid path, distribution-specific dictionary syntax, external timeout and cancel, fake success from process exit alone. Record adapter's own supported OS matrix.

### Campaign I — Heat transfer, compressibility and buoyancy

#### I1 — Thermal diffusion and energy accounting
- **Depends:** B3, H4 optional. **Implement:** actual thermal model `ρ cp ∂tT = ∇·(k∇T)+q` with positive cp and k≥0, constant material first; typed temperature, heat flux and volumetric source in SI; distinguish K from °C display offset. Rectangular finite-volume base, insulated/isothermal boundaries. Track total sensible energy relative to declared reference T.
- **Accept:** insulated uniform heating slope q/(ρcp) within 1e−10 scaled; 1D steady slab linear T and Fourier heat flux within 1% at 64 cells; periodic mode order ≥1.8. **Attack:** confuse diffusivity with conductivity, Celsius offset used in absolute T, wall flux sign, source energy double-counted, negative absolute temperature rejected.

#### I2 — Boussinesq buoyancy
- **Depends:** I1, C3, H2 optional. **Implement:** couple temperature to momentum acceleration `−β(T−T_ref) g` with vector g physical gravitational acceleration (downward), constant reference density elsewhere; define Ra, Pr and approximation applicability `|βΔT| << 1`, flag out-of-range. Rectangular heated cavity with explicit thermal BC and no-slip walls, conservative temperature transport. Do not model full variable-density compressibility.
- **Accept:** uniform reference temperature leaves flow unchanged; warm blob accelerates opposite g in appropriate early-time projected fixture; zero β reproduces uncoupled run ≤1e−12; refine low-Ra cavity and compare Nusselt to independently sourced reference with predeclared ≤5% target at sufficient resolution. **Attack:** buoyancy sign, absolute pressure offset, inconsistent heat flux normalization, non-small βΔT; reject unsupported regime rather than extrapolate.

#### I3 — One-dimensional compressible Euler solver
- **Depends:** F5, G1. **Implement:** separate conservative finite-volume Euler model for ideal gas `U=(ρ,ρu,E)`, `F=(ρu,ρu²+p,u(E+p))`, `p=(γ−1)(E−ρu²/2)` with γ>1; robust Rusanov flux baseline, reflective/transmissive/periodic BC, CFL based on |u|+sound speed, positivity rejection/retry without hidden floors. New model has no incompressible projection.
- **Accept:** uniform state exact; periodic conservation of mass/momentum/total energy ≤1e−10 scaled; Sod shock tube at t=0.2 with standard left/right state, 400 cells normalized density L1 ≤0.06 versus independent exact Riemann reference; pressure/density positive. **Attack:** negative internal energy due to cancellation, vacuum not supported, invalid γ, reflected momentum sign, missing boundary flux budget, oversize dt.

#### I4 — Higher-resolution compressible transport
- **Depends:** I3. **Implement:** conservative MUSCL reconstruction, limited slopes, SSPRK2 and positivity-preserving admissibility checks with fallback to declared low-order flux; optional HLLC only after robust verification. Extend to 2D Cartesian Euler with directional face fluxes and multidimensional CFL. Record fallback count and shocks as resolution-dependent features.
- **Accept:** smooth advected entropy wave convergence ≥1.6 L1 over three levels; Sod improves density error over I3 at 400 cells, 2D extruded tube agrees with 1D solver within 1e−10 for equivalent step schedule; energy balance ≤1e−9. **Attack:** strong rarefaction, negative reconstructed pressure, odd/even shock oscillation, unequal spacings, inconsistent corner BC. No supersonic vehicle certification.

#### I5 — Thermal/compressible experiment studio
- **Depends:** I1–I4, E3. **Implement:** thermal fields, heat flux arrows, temperature gradients, Mach number, density/pressure/energy dashboards, shock-tube space-time map, thermal cavity sweeps. Editors expose only compatible BCs and model parameters; unit conversions and nondimensional numbers visible. Export model-specific diagnostic schema and scientific film.
- **Accept:** run one thermal slab, one buoyant cavity and one shock tube from UI; probe time/space matches raw arrays, legend units correct and exported MP4 verified; incompatible incompressible pressure field cannot be selected on unsupported model. **Attack:** density mistaken for dye, pressure gauge vs thermodynamic pressure, °C/K offset, wrong shock coordinate, interpolation across discontinuity labeled.

### Campaign J — Multiphase flow, turbulence and validation

#### J1 — Conservative interface transport
- **Depends:** G1, G3. **Implement:** volume-fraction transport for two labeled immiscible regions in prescribed divergence-free velocity, use bounded conservative geometric VOF or well-documented conservative bounded transport; if algebraic method smears interface, state explicitly. Alpha in [0,1], shared face phase flux, volume budget, reconstruction visualization. No surface tension or density coupling yet.
- **Accept:** periodic translating disk volume error ≤1e−10 scaled, bounds ±1e−12, shape error (L1 fraction) decreases across 64/128/256; 1D translation verifies wrap. **Attack:** negative fractions, clipping mass loss, diagonal advection, obstacle intersection, fake interface sharpening by renderer.

#### J2 — Variable-density two-phase flow and surface tension
- **Depends:** J1, G3, H1. **Implement:** consistent phase mass/momentum transport, variable-density projection `D((1/ρ)Gp)=D u*/dt`, positive bounded material coefficients and consistent face interpolation, balanced surface-tension force/curvature estimate, capillary timestep. Start with matched viscosity and modest density ratio ≤10 unless qualified. Distinguish gravity-driven from capillary cases. No high-ratio industrial claim.
- **Accept:** density ratio 1 and zero tension reduces to base within 1e−9 for same discretization; stationary droplet 2D Laplace jump σ/R within 10% at ≥32 cells across radius, normalized parasitic velocity ≤0.05 based on declared capillary speed and refinement trend; phase volume error ≤1e−8 over 100 steps. **Attack:** wrong 2D curvature factor, inconsistent mass flux, pressure coefficient nonpositive, capillary instability, zero σ branch.

#### J3 — Turbulence-model research adapter
- **Depends:** G4, H5. **Implement:** initially a bounded optional RANS adapter using established external implementation (e.g. k–ω SST or k–ε where appropriate); document wall functions, near-wall resolution/y+ assumptions, boundary turbulence quantities, coefficients and numerical convergence. No default turbulence closure invented in-house. Include one fully documented validation case with independent numerical/experimental provenance and uncertainty.
- **Accept:** run actual pinned adapter on a canonical fully developed channel or backward-facing-step reference; predeclare normalized profile RMS ≤10% and relevant scalar integral ≤10% where reference supports that tolerance; report y+, grid convergence and model uncertainty. **Attack:** compare different Re, ignore wall treatment, nonphysical negative turbulence variable, conflate 2D resolved vortex with DNS, claim validity from residual only.

#### J4 — LES and turbulence diagnostics
- **Depends:** H3, G4, J3 optional. **Implement:** periodic 3D energy spectra with shell normalization, resolved kinetic energy and enstrophy, structure functions and dissipation budget; optional explicit subgrid model only with derivation and tested filter-width convention. For finite-grid runs label resolved scales, never claim DNS without resolution study. Provide inertial-range slope only on declared fitted interval and uncertainty, not presumed −5/3.
- **Accept:** synthetic single Fourier mode has energy in correct shell and Parseval balance ≤1e−10; isotropic synthetic spectrum reproduced within binning error; optional LES test reports resolved/subgrid energy budgets and three-resolution comparison, no universal model claim. **Attack:** one-sided factor, Nyquist shells, unequal physical spacing, fitting too few bins, hidden numerical dissipation.

#### J5 — External compressible and verification suite
- **Depends:** I4, H5, J3. **Implement:** optional SU2 or OpenFOAM compressible adapter for canonical nonreacting case; typed mesh and solver result import, native/external comparison with equivalent model, reference data license and uncertainty register. Provide benchmark suite with laminar cavity, channel, shock tube, thermal slab, and one optional external turbulence case.
- **Accept:** actually run supported external solver offline and compare one shared compressible fixture against independent reference; record all discrepancies and convergence, no cherry-picking. Missing solver leaves adapter UNVERIFIED, not core failed. **Attack:** mismatch gas γ/BC/units, invalid restart, different mesh compared as speedup, residual-only validation, external format ambiguity.

### Campaign K — Inverse experiments, interoperability and scientific storytelling

#### K1 — AetherGrid coupling and field exchange
- **Depends:** F3, G4. **Implement:** inspect actual AetherGrid schemas; implement a versioned adapter for structured scalar/vector fields and masks, preserving origin, spacing, location, boundary/periodicity, units, axes and time. If sibling unavailable, ship offline conformance fixture without claiming live compatibility. Explicit resampling operation with conservation checks.
- **Accept:** two-way 2D and 3D exchange on asymmetric fields; exact roundtrip on same grid, conservative remap integral error ≤1e−10 on nested grids for cell averages; integration with real sibling revision only when available. **Attack:** face/cell confusion, staggered component shapes, origin flip, ghost cells exported, unknown schema major, lost masks.

#### K2 — AetherMathStudio and AetherPhysics scientific bridges
- **Depends:** F3, G2, D2. **Implement:** export PDE definitions, convergence curves, typed matrix/vector datasets, trajectory/probe series and field slices. For particle physics bridge use prescribed velocity field interpolation with declared one-way coupling and drag law; two-way momentum exchange not supported until independently specified. No executable expressions imported silently.
- **Accept:** symbolic/reference solution and numerical series agree with D2 fixtures, particle constant-velocity trajectory analytic error ≤1e−8 scaled, unit/location metadata roundtrip; actual sibling adapters tested on pinned revisions or clearly marked unverified. **Attack:** silently nondimensionalize, mismatched time base, duplicate particles, two-way force claim without conservation, field outside support.

#### K3 — Inverse parameter identification and uncertainty
- **Depends:** D4, I1 optional. **Implement:** SciPy bounded least-squares fitting for diffusivity/viscosity from synthetic probe data with fixed sampling, objective units and weights; independent holdout probes, seeded noise, identifiability via Jacobian singular values and profile likelihood or bootstrap. Optional PhiFlow differentiated path only if gradient verified. No guarantee of unique inference from insufficient observations.
- **Accept:** synthetic periodic diffusion with known κ recovered within 2% noise-free on sufficiently refined grid; noisy 50-seed experiment reports bias and interval coverage, no invented precision; degenerate constant field flagged nonidentifiable. **Attack:** train/holdout leakage, inverse crime (generate data analytically or different solver), parameter bounds, flat objective, gradient sign and scaling, failed optimization status.

#### K4 — Advanced scientific film and composition
- **Depends:** F2, G5, I5. **Implement:** local multi-scene timeline, keyframed camera/overlay, equations, captions, split-screen case comparison, plots synchronized to physical time, narration optional via local preinstalled tool only, and AetherMotion/AetherCartoon/AetherRendering exchange if actual contracts accessible. Retain per-frame source references, interpolation and holds. No generative imagery substituted for scientific data.
- **Accept:** produce 30 s 1080p film with at least three scenes (vortex decay, channel comparison, thermal or shock experiment); ffprobe verifies duration within frame; decode sampled frames and compare plotted probe/field data; save/reopen timeline yields same plan. **Attack:** mismatched run IDs, crossfade obscures scale, missing field, incompatible frame rate, canceled export, external asset provenance missing.

#### K5 — AetherScholar research package and batch automation
- **Depends:** K1–K4, F3. **Implement:** export self-contained experiment bundle with methods, equations, citations, configuration hashes, raw data, plots, uncertainty/convergence report and reproducible commands; import into actual AetherScholar if available. Batch CLI supports manifest of runs, fail-fast or continue policy, durable results, no external scripts by default. Include machine-readable bibliographic references and license notes.
- **Accept:** rebuild two report figures from bundle alone with independent script, verify checksums and parameter lineage; 5-case batch with one invalid case returns explicit failure while preserving others under continue policy. **Attack:** reference mismatch, missing raw data, altered checksum, run from newer schema, failed job reported completed, unsupported claim in auto-generated methods.

### Campaign L — Acceleration, numerical assurance and research release

#### L1 — Profile-guided CPU acceleration
- **Depends:** F5, H1, G4. **Implement:** profile kernel/pressure/memory/IO separately; evaluate vectorization, buffer reuse and optional Numba for proven hot kernels. Preserve precision, boundary and timestep semantics. Keep reference CPU selectable, no fast-math unless separately qualified. Avoid thread oversubscription and record JIT compile cost.
- **Accept:** compare on identical workloads/precision, all R03/R04/D gates pass and field differences within predeclared 1e−9 scaled; benchmark at least 3 sizes, 10 measured repetitions and disclose cold/warm times; adoption target ≥1.25× median on at least one representative bottleneck without >10% regression on small cases, else preserve baseline. **Attack:** JIT hidden setup, skipped diagnostics, altered dt, reduced precision, race/order effects, cache-warm-only claims.

#### L2 — Optional GPU backend
- **Depends:** L1, H1. **Implement:** CuPy or other evaluated local GPU backend for supported periodic scalar/projection kernels, explicit device capability and memory estimator, float64 reference, transfer accounting and fallback only before run with new backend record. No mandatory GPU or network install. Unsupported BCs clearly unavailable.
- **Accept:** on real supported GPU run parity with CPU over 100 accepted steps, scalar mass ≤1e−10 and divergence ≤1e−8 scaled, field discrepancy ≤1e−8; report transfer-inclusive speed and memory; CPU-only CI unchanged. No GPU hardware means this gate UNVERIFIED, not PASS. **Attack:** VRAM exhaustion, asynchronous exception, hidden device-host copies, different eigenvalues, nondeterministic reduction, incorrect auto fallback midrun.

#### L3 — Large data, checkpointing and reproducible scaling
- **Depends:** G4, A4, L1. **Implement:** bounded chunked arrays (evaluate Zarr/HDF5 with safe dependency/license), lazy field access, checkpoint migration, incremental diagnostics, resumable exports and explicit storage quotas. Evaluate domain decomposition only when supported by measured workload; no distributed infrastructure by default. Data layout includes chunk shape, codec/version and checksum.
- **Accept:** run 128³ reference case within declared RAM/disk budget on qualifying host, peak RSS observed, seek frames without loading entire history; resume parity ≤1e−9 and damaged chunk detected; reproduce export from stored data without solver. **Attack:** partial chunk write, stale manifest, corrupt compression header, concurrent writer, quota exhaustion, old checkpoint incompatible.

#### L4 — Independent scientific assurance and uncertainty audit
- **Depends:** H2–H4, I1–I4, J1–J5, K3, L1–L3 where applicable. **Implement:** structured V&V matrix per model/backend, analytic/manufactured/independent solver/external reference comparisons, grid/time convergence, GCI only under asymptotic assumptions, uncertainty separation (numerical/model/input), fault injection and mutation analysis. Separate reviewer from implementation role; evidence roots must not share producer functions for key numerical tests.
- **Accept:** every advertised solver has at least one independent reference and three-level convergence or justified nonconvergence regime; intentionally sign-flipped pressure, swapped axes, wrong density and flux mutants are detected; all observed violations retained with repaired revision and dependent reruns. **Attack:** circular oracle, shared discretization bug, changing acceptance thresholds after observing data, missing failed runs, overstated physical validation. Do not declare broad SOTA.

#### L5 — Advanced release, portability and closure
- **Depends:** all advertised G–L capabilities, L4. **Implement:** full native matrix plus optional backend lanes, signed-off dependency/license inventory, package and offline wheelhouse verification, migration/regression suite, final benchmark report and documentation with model-specific applicability. Compile requirement ledger with all 60 IDs and actual evidence state, separate core release from optional features.
- **Accept:** exact final revision green for all mandatory lanes; all required expanded gates VERIFIED or explicit user-accepted deviation with limited claim; no unverified backend advertised as supported; install/run/export smoke on clean Windows and Ubuntu, archived raw results and evidence hashes. **Attack:** skip optional feature silently, stale evidence, release artifact built from different commit, license uncertainty, regressions in A–F, unsafe migration. Prepare PR/release instructions but do not merge/publish without authority.

## 10. Ecosystem integration contracts

The common exchange envelope is a versioned *proposal*, not evidence of already existing interoperability. Implement offline producer/consumer validation in F3 and inspect actual siblings before writing adapters in K. The common envelope may be extended through a namespaced extension key, but unknown required fields or major versions are rejected. No sibling is a mandatory core dependency; all adapters must be lazy and independently discoverable by `doctor`. Use a file boundary and documented Python functions rather than a local server for v1.0.

```json
{
  "schema_version": "1.0.0",
  "kind": "aether.scientific.field_series",
  "producer": {"name":"AetherFluid", "version":"1.0.0"},
  "run_id": "vortex-example",
  "project_sha256": "<actual 64 lowercase hex characters at serialization>",
  "coordinate_system": {"axes":["x","y"],"handedness":"right-handed xy, +z out of plane", "length_unit":"m", "time_unit":"s"},
  "grid": {"shape_cells":[64,64], "array_axes":["y","x"], "origin_m":[0,0], "spacing_m":[0.09817477042468103,0.09817477042468103], "periodic_axes":["x","y"]},
  "fields": [{"id":"u", "unit":"m/s", "location":"x_face", "shape":[64,65],"dtype":"<f8", "periodic_endpoint_duplicate":true}],
  "frames_index":"frames/index.json",
  "diagnostics":"diagnostics.csv",
  "provenance":"provenance.json"
}
```

This illustrative envelope requires an actual hash and real files when generated; angle-bracket description is not valid instance data and must be replaced by serializer, never shipped as a successful fixture. Use explicit array byte order, rank and component identity, actual physical time per frame and coordinate-to-index transform. Pressure gauge and `per_unit_depth` metadata accompany relevant fields. Cell data not silently interpreted as vertex data. A consumer that only supports cell fields can request explicit interpolation with a documented error/quality flag. Use physical unit conversion once, not automatically based on string similarity. AetherGrid imports/exports native grid topology and scalar/vector fields; AetherMathStudio receives sampled PDE solution, convergence series, analytic expressions as inert text and matrices with row/column semantics; AetherScholar receives an evidence package containing citation identifiers, methods, exact parameters, diagnostic data, figures and reproducible commands. AetherPhysics may consume sampled velocity for visualization or one-way drag; AetherControl may consume a probe time series with uniform or explicitly irregular timestamps; AetherSignal may consume a pressure/velocity probe only after uniform sampling or a declared resampling operation. AetherAtlas geographic overlays are outside this Cartesian model unless a projected coordinate transform and boundary model are explicitly added. AetherCosmos is not a fluid model and receives no implied orbital hydrodynamics. AetherRendering/AetherMotionStudio may consume frame plans, images and metadata, not ownership of solver state. Do not execute code in exchange artifacts. Use actual SHA256 of data and validate file locations/lengths. Distinguish trusted local files from untrusted imports even offline.

## 11. Benchmark and independent assurance protocol

### 11.1 Workloads and targets (prospective, not measurements)

| Workload | Fixed setup and metric | Target on documented reference desktop (4+ logical x64 cores, 8 GiB RAM) |
|---|---|---|
| W1 scalar | periodic 128², one tracer, 1000 safe steps, no frame export, diagnostics at fixed intervals | median step <10 ms; peak RSS <300 MiB above interpreter baseline |
| W2 periodic flow | 128² Taylor–Green, float64, 500 steps, FFT projection and diagnostics | median step <30 ms, divergence gate unchanged |
| W3 cavity | 128² Re=100, fixed accuracy and pressure tolerance | report full time-to-steady, iterations and peak memory; no artificial fixed speed requirement |
| W4 live desktop | 128² field, arrows and probe plots, simulation worker running | playback ≥20 fps for stored frames, UI timer p95 delay <100 ms, no unbounded queue |
| W5 export | 90 frames 1080p 30 fps CPU encoding from stored run | report elapsed time, peak RSS, file size, codec, actual decoded frame count |
| W6 scale | scalar/periodic flow 64²,128²,256²,512²; later 16³–128³ | report median and p95 step, memory, pressure solve and setup, no false extrapolation |

These are engineering targets, not guarantees on an unspecified device. Benchmark host CPU model, physical/logical cores, RAM, OS, power state, Python/BLAS/FFT versions, thread limits, exact revision and commands must be recorded. Warm up at least 3 iterations, measure at least 10 independent timed batches with same seed and workload (report median, p95, min/max and optionally bootstrap CI). For compiled or GPU backends report cold setup separately, transfers and synchronization included in end-to-end time. Equal physical duration, timestep schedule, model, boundary, precision, accuracy and diagnostics are mandatory for speed comparison. Compare baseline and optimized backends on the same host; no cross-machine speedup claim. Include pathological aspect ratio, near-zero flow, dense mask, pressure iteration limit and IO-heavy workload. Do not claim SOTA based on a benchmark against the project's own naive path. Performance targets are secondary to scientific correctness; if missed, preserve results, profile and record limitation. No tests removed from CI to improve elapsed time.

### 11.2 Scientific test strategy

Three independent levels: (1) analytic mathematical solution at native sample locations; (2) independently assembled tiny-grid operators or reference library with equivalent discretization; (3) convergence and published benchmark comparison. These are complementary, not interchangeable. In particular a finite-volume field can match a second implementation sharing the same wrong stencil, so use mass budget, summation-by-parts, exact Fourier decay and projection identity as separate discriminators. Test near-zero and nonzero reference scale, mixed boundary conditions, anisotropic grid and coordinate orientation. Tests must catch sign flips, axis transposition, pressure scaling error, duplicate periodic face and scalar mass leak. Treat stable but inaccurate solutions as failing convergence. Verification is numerical correctness of modeled equations; validation against physical observations is a separate future qualification. NASA reference in §4.5 guides the distinction. Do not use proprietary data without permission.

Record each failure: F-ID, requirement, reproduction command, observed error, hypothesis, earliest invalidated phase (contract/spec/implementation/integration), repaired paths, dependent tests, exact repair revision and independent result. After three same-cause failed repairs without new evidence or changed premise mark BLOCKED. Keep negative outcomes visible. Evidence state `VERIFIED` only for actually executed matching gate; `PARTIAL`, `UNVERIFIED`, `FAILED`, `N/A` with rationale. A generated file or successful import is not a solver validation. Independent reviewer checks raw evidence rather than accepting implementation narrative. Skills are design aids, not proof of independently executed agents; OmO native planning fallback is appropriate here because no runtime bridge was exposed. No claim of external certification, formal proof or industrial readiness.

## 12. Installation, operational workflow and CI

Python 3.11/3.12 target, validate wheel support on both OS before final lock. No mandatory Docker, WSL, admin, cloud, GPU or Blender. Windows PowerShell venv launcher uses `& "$PSScriptRoot\.venv\Scripts\python.exe" -m aetherfluid @args` after checking venv, not `Invoke-Expression`; Linux uses resolved script directory and `exec "$root/.venv/bin/python" -m aetherfluid "$@"`. Installer creates only local venv, installs from pinned hashes, optionally `--offline-wheelhouse` with `--no-index --find-links`; rejects missing wheels and never silently falls back to downloads. Online setup may retrieve dependencies with explicit installation consent; runtime is offline. FFmpeg and ffprobe must be discoverable via user path or explicit `AETHERFLUID_FFMPEG`/`AETHERFLUID_FFPROBE`; verify actual versions/encoders and license. Use native Python scripts or shell wrappers with error propagation; no unconditional execution-policy change or global package install. Document Ubuntu desktop libraries needed by Qt for real display and offscreen tests; core does not import Qt. Use software renderer for default scientific UI and Agg for headless exports. Windows paths and unicode must be tested. Install script accepts `--core-only`/`-CoreOnly` only as explicit reduced capability; MP4 and GUI required for full release.

Expected natural invocations from repository root (implement and test exactly):

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
.\aether.ps1 doctor --json
.\aether.ps1 studio
.\aether.ps1 init --experiment taylor-green --output demo.afluid
.\aether.ps1 run demo.afluid --output demo-run
.\aether.ps1 export demo-run --kind mp4 --field vorticity --output demo.mp4
```

```bash
bash ./install.sh
./aether.sh doctor --json
./aether.sh studio
./aether.sh init --experiment taylor-green --output demo.afluid
./aether.sh run demo.afluid --output demo-run
./aether.sh export demo-run --kind mp4 --field vorticity --output demo.mp4
```

CI jobs: scoped core lint/type/schema/unit/science by campaign; Ubuntu and Windows native Python 3.11/3.12 matrix at F5 with actual locked install and built wheel; `pytest` complete mandatory tests; offscreen Qt with actual interaction smoke plus platform-specific desktop screenshot evidence; FFmpeg encode/ffprobe/decode test, CLI commands from outside checkout, package build and dependency/license/SBOM, network-denied runtime test (guard socket in process and isolated network when available, record strength), deterministic fixture run and same-host replay, artifact upload of reports on failure and success. Full matrix must include actual Windows integration, not only Ubuntu with Windows workflow syntax. Optional GPU/WSL/external solver jobs separate, never required for core; advertised optional capability requires actual qualification lane. Use scoped jobs during implementation but do not manufacture green by skipping required jobs; cancelled, timed out or skipped mandatory tests are not pass. Pin actions to reviewed immutable SHAs where possible; minimal permissions, no secrets. Limit artifact sizes and avoid including private user data. CI on exact release commit, verify observed conclusion, not just workflow existence. Human screenshot review complements image tests, not replaces them.

Proposed sprint sequencing: A+minimal B1 establishes vertical slice; B and C numerical kernel; D science gates before UI polish; E and F may overlap only where independent interfaces are fixed. Reserve full matrix for F5; use targeted tests on every changed component. Keep branch `feature/aetherfluid-v1` or existing authorized equivalent; inspect current branch before creating anything. Small atomic commits tied to requirement IDs. If green and user asks for merge, inspect head/base and CI again, reconcile concurrent work, merge only with authority. No repository mutation in this handoff. Advanced campaigns should use separate branches/PRs with predecessor evidence and preserve main until explicitly merged.

## 13. Copy-ready repository instructions

### 13.1 Complete AGENTS.md content

```markdown
# AetherFluid — engineering instructions

## Scope and authority
Read the current Master Implementation Handoff, actual repository instructions and branch/CI before editing. The handoff defines product contracts; current user authority defines permitted external actions. Never infer merge, deploy, license change, destructive cleanup or publication authority. Preserve user changes and existing tested functionality. Record branch/head, base, active campaign, predecessor and evidence. Resolve contradictions explicitly; never resurrect superseded state.

## Core code first
Build the minimal vertical slice from schema to actual numerical arrays, diagnostics and CLI. Then expand scientific models in dependency order, then desktop/export/package. No placeholder functions, decorative fluid simulation, fake progress, hardcoded output, fabricated benchmark or weakened tests. Do not add auth/server/cloud/Blender/GPU requirements. Default CPU float64, native Windows/Ubuntu, local offline. Reuse established libraries for FFT, linear algebra, plotting, encoding; verify pinned dependencies and licenses. No sibling imports in core; adapters optional and capability-gated.

## Numerical invariants
SI internally; array axes y,x (z,y,x only after qualified 3D); cell scalars/pressure and staggered face velocities distinct. Validate all finite numeric inputs, shape, spacing, BC pairing, limits and model applicability before allocation. Periodic duplicated endpoints synchronized, not double counted. Scalar flux shared across adjacent cells; mass change equals source and net boundary flux. Never clip to fake positivity. Actual dt must satisfy combined local stability budget. Projection uses consistent D,G,L=DG; verify compatibility, pressure gauge, true residual, postprojection divergence; fail on incompatible flux or solver nonconvergence. Wall normal velocity exact; tangential ghost values declared; record corner convention. Diagnostics preserve units, time, gauge, location and normalization. No physical accuracy claims beyond tested regime. Optional methods cannot silently change baseline semantics.

## Runtime, persistence and visuals
CLI, SDK and GUI use the same production runner. Immutable project snapshot, read-only frames, bounded worker traffic, main-thread Qt widgets. Run failures and cancellations produce explicit status and complete accepted frames only. No eval, pickle, traversal, unsafe archive extraction or uncontrolled allocation. Atomic manifests, checksums and scoped cleanup. Render actual stored fields with axes, scales, units and time; distinguish streamlines/pathlines, scalar/density and interpolated/solved values. Video must encode and decode actual frames. Do not use GUI timing as physical solver clock.

## Verification
For each requirement ID store implementation files, exact command, environment, seed, revision, result and evidence path. Test analytic or manufactured solutions at native locations, independent operator oracles and convergence, not only snapshot equality. Test boundaries, signs, anisotropic grids, mass/flux, gauge, resource rejection, failures, cancellation, portability and offline behavior. No tolerance changes after results without explicit documented contract review. Use scoped tests in development; run full native matrix at F5 and L5. Failed/skipped/cancelled required checks do not pass. Preserve failing fixtures, diagnose root cause, repair smallest affected surface and rerun dependent gates. After three unchanged-cause failed repair attempts mark BLOCKED. Separate implementation review and assurance; no fictional independent execution.

## Evidence and delivery
Report VERIFIED/PARTIAL/UNVERIFIED/FAILED/N/A with rationale per ID. Real hashes only. Record benchmark equivalence, hardware, setup, warmup/repetitions, distributions, accuracy and failures. No claims of SOTA, certified CFD or production-proven absent evidence. Keep README, commands, schemas, API, tests, examples and notices synchronized. Commit reviewable changes and prepare PR only as authorized. Do not merge automatically. Continue from actual head and causal ledger, not memory alone.
```

### 13.2 Complete CLAUDE.md content

```markdown
# AetherFluid — execution and continuation

Follow AGENTS.md and the Master Implementation Handoff. Read them once fully at start, then consult only relevant sections unless the contract changes. Inspect `git status`, branch/head, upstream/base, active PR and current CI before making changes. Do not reread unrelated files or regenerate completed code. Use campaign ledger as an index, not as proof: inspect actual paths and relevant test evidence. Preserve existing work and user authority.

Execute A1–F5 in dependency order; minimal diffusion vertical slice may be built during A5 after B1's prerequisites. No G–L feature is required in v1.0 unless explicitly requested. For expansion, validate predecessor closure, create an authorized branch and execute selected G–L gates. Reuse NumPy/SciPy and established libraries; do not reinvent FFT/Krylov/encoding. Maintain MAC grid conventions, conservative scalar flux, compatible pressure projection, gauge, boundary conditions, timestep stability, reference accuracy and reproducibility. Implement science first, then GUI and exports. All user-facing functions must work through the actual solver and stored data. Do not fabricate screenshots, measurements, CI conclusions, scientific claims or file hashes.

Run relevant scoped tests after each batch, preserve failures and evidence; full native Windows/Ubuntu CI at F5/L5. If environment cannot execute a gate, mark UNVERIFIED and provide exact next command. Avoid repeated whole-repository reading and repeated full CI for minor changes. Do not change tests or numerical semantics to make a run green. Use separate falsification and assurance passes with independent oracle paths where practical. Respect local CPU-only/offline installation and explicit resource budgets. No network use during runtime, cloud keys, mandatory GPU or Blender.

At checkpoint write active campaign, exact head, completed IDs with evidence, open IDs, failures/rejected alternatives, changed assumptions and next recomputable action. If chat interrupted, reconcile actual Git and CI against checkpoint before continuing. Never silently restart or merge. Report compactly: changed files/commits, tests observed, blockers, remaining work and PR link if actually created. No unauthorized push/merge/release or destructive operation.
```

## 14. Initial execution prompt

```text
Execute the attached AetherFluid Master Implementation Handoff end to end.
Activate Trillion Protocol.
Use UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator v2.0, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel and any other relevant available skills.
Target repository: https://github.com/SaridakisStamatisChristos/AetherFluid
Inspect actual repository, current branch, CI, existing code and instructions. Read the attached specification in full. Implement A1–F5, all 30 initial subcampaigns, in dependency order. Follow core-code-first development. Build a genuinely usable local-first offline CPU-capable CFD and transport studio for Windows and Ubuntu, with 2D Cartesian scalar diffusion, conservative advection, incompressible MAC projection, vortices, channels, cavities, scientific experiments, interactive field graphics, CLI, Python SDK and SVG/PNG/scientific/MP4 exports. Preserve numerical contracts, boundary flux, mass, pressure residual, divergence, stability, units and reproducibility. Reuse established libraries with license/provenance. Make autonomous reversible engineering decisions, use scoped verification during development and full CI at F5. No placeholders, fabricated benchmarks, weakened gates, mandatory cloud/GPU/Blender or unsupported scientific claims. Prepare implementation branch and PR; do not merge until authorized. Preserve G–L for subsequent expansion. Report actual evidence and unresolved gates, not just completed files.
```

## 15. Expansion execution prompt

```text
Continue AetherFluid from the actual repository and latest accepted A–F implementation. Activate Trillion Protocol. Use UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator v2.0, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel and relevant skills. Target https://github.com/SaridakisStamatisChristos/AetherFluid . Read the same Master Implementation Handoff, AGENTS.md, CLAUDE.md and campaign ledger. Inspect branch/head, PR, CI and evidence ancestry; close any remaining A–F gaps before declaring initial release complete. Execute G1–L5 in topological order (or the specific authorized campaign range), all 30 advanced gates, including qualified 3D/geometry, pressure solver improvements, high-order transport, thermal and compressible models, multiphase/validated external turbulence capabilities, inverse experiments, interoperability and acceleration. Preserve CPU reference, backwards compatibility and A–F tests. Optional backend absence is not evidence of qualification; advertise only verified support. Keep actual numerical accuracy, conservation, resource limits and honest benchmarking. Use scoped tests during development, full native and applicable optional matrix at L5. Prepare PR with evidence, no automatic merge. Continue from actual state after interruptions; never resurrect stale results or weaken acceptance.
```

## 16. Handoff closure record

This session produces a specification only. No target repository was inspected or modified; its branch, head, license, CI and dependencies remain unknown. All implementation requirement IDs start UNVERIFIED. The structural completeness check and standalone numerical oracle calculations below qualify the specification's form and selected numerical premises only, not a future implementation. The user explicitly requested cross-skill collaboration: R7 contract/evidence workflow used as primary specification discipline, Trillion architecture/handoff and assurance as separate review perspectives, Algorithm Foundry for numerical contracts and benchmark discipline, Cognitive Expansion for bounded expansion design, Aether Synthesis for explicit capability/evidence boundaries and OmO native planning fallback. No real parallel external workers or independent execution runtime claimed. The Trillion Protocol request is treated as a deeper planning/review mode, not a claim of increased compute hardware. The initial CPU-first planar scope, proposed data format, libraries, tolerances and dependency split are specification decisions subject to actual verification. No unsupported readiness claim. Next action: open a separate implementation session, attach this document, provide initial prompt and actual target repository access.

### 16.1 Observed specification-only checks

- Structural audit: all 60 unique headings A1–L5 in order; each contains dependency, implementation, acceptance and adversarial fields.
- Standalone NumPy reference calculation: periodic Fourier diffusion on 32/64/128 cells, κ=0.02, T=0.2, dt chosen as T/ceil(T/(0.15 h²/κ)). Relative L2 errors normalized by the exact perturbation amplitude: 6.25785e-05, 1.3519e-05, 3.17901e-06; observed refinement orders 2.210684, 2.088336 (both ≥1.8).
- Standalone periodic MAC projection fixture: 48×32 unique-face grid, dx=0.07, dy=0.13, seeded discrete curl plus manufactured gradient; seed 42. Discrete FFT Laplacian, zero mode removed. Relative L2 solenoidal recovery error 4.12187e-16, maximum absolute discrete divergence 8.91731e-13, projected/predictor face energy ratio 0.517285. The two error values meet their prospective small-case limits; the projection reduces energy. This is a numerical demonstration of the periodic formula, not a test of the future code or wall solver.
- Environment for these calculations: Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0; standalone local execution, not Windows/Ubuntu release CI. No performance benchmark measured. No actual repository solver, UI, installer, external adapter or package was validated.
