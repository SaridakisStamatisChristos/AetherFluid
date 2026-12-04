# Editable reference experiments

All quantities are SI. Each project is an ordinary JSON file with materialized defaults on load. Run `aetherfluid run examples/<name>.afluid --output <new-run>` and `aetherfluid compare <new-run> --reference <name>`. Default profiles are short demonstrations, not full convergence or steady-state qualifications.

| Example | Theory and expected diagnostics |
|---|---|
| [diffusion](diffusion.afluid/project.json) | Periodic Fourier mode decays by exp(-κk²t); compare mass and L2. |
| [closed-dye](closed-dye.afluid/project.json) | No-flux walls: total dye mass conserved; diffusion reduces variance. |
| [translation](translation.afluid/project.json) | Constant velocity translates Fourier mode by U t; compare phase and mass. |
| [advection-diffusion](advection-diffusion.afluid/project.json) | Analytic Fourier translation and exponential attenuation, coupled timestep limit. |
| [cellular](cellular.afluid/project.json) | Divergence-free discrete cellular velocity; dye transported without sources. |
| [projection](projection.afluid/project.json) | Synthetic gradient and discrete curl; pressure projection removes gradient. |
| [taylor-green](taylor-green.afluid/project.json) | Viscous vortex decay exp(-2νt) for unit wavenumber; track energy and error. |
| [couette](couette.afluid/project.json) | Linear steady wall-driven profile; compare native face velocities. |
| [poiseuille](poiseuille.afluid/project.json) | Parabolic channel flow driven by acceleration; compare velocity and discharge. |
| [cavity](cavity.afluid/project.json) | Re=100 moving lid; fast profile is not steady benchmark qualification. |
| [shear-layer](shear-layer.afluid/project.json) | Periodic shear-layer evolution; monitor divergence and energy, no claim of experimental validation. |
| [vortex-dye](vortex-dye.afluid/project.json) | Taylor–Green flow carries a passive dye; mass and nonnegativity tracked. |

For published cavity qualification run `aetherfluid qualify-cavity --nx 128 --duration 30 --output cavity-qualified`. Preserve failures and raw evidence.
