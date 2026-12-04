# Numerical methods and scientific limits

Array order is [y,x]. Cell pressure and scalar fields have shape Ny×Nx; u uses Ny×(Nx+1), v uses (Ny+1)×Nx. Periodic duplicated endpoints are synchronized but excluded from integrals. Wall normals are fixed at zero. Tangential ghost values enforce the midpoint trace; the moving lid is not silently smoothed at singular corners.

The nonincremental projection uses the same discrete D and G for Poisson assembly and correction. Periodic FFT eigenvalues are discrete sine-squared values. Closed/mixed pressure uses a symmetric gauge-reduced matrix with preconditioned CG; a size-limited direct sparse factorization is an explicit alternate linear solve for the same operator, not a new physical model. Full true residual and post-projection divergence are checked. Pressure is zero-mean and a correction-time approximation.

First-order donor-cell fluxes are conservative; centered diffusion is explicit. Combined local outgoing coefficients admit the actual timestep, and the momentum controller includes an additional conservative global bound. Fixed requested steps exceeding admission fail. Adaptive steps are limited to the exact next event and ≤1.25 growth. Scalar values are never clipped to hide instability. Cumulative scalar balance is mass change minus integrated source plus integrated outward flux.

Initial scalar primitives are center samples used as finite-volume cell-average approximations, not exact integrated shapes. Taylor–Green initialization uses a discrete vertex streamfunction to maintain solenoidality even on unequal grid spacings; the simple continuum comparison requires equal physical wavenumbers. Projection-fixture initialization is an explicit typed test case, records input and corrected divergence/recovery, and has a dry-run preview. This is not a generic arbitrary velocity import.

Face-weighted energy uses unique/free faces, wall-normal zero faces contribute zero; vorticity is a vertex-difference curl averaged to cells, and enstrophy uses that approximation. Cavity steady criterion is free-face RMS velocity change divided by physical dt and scaled by L/U²; 100 consecutive steps at ≤1e−5 are required. The published Ghia comparison is independent prior numerical data, not physical validation.

The baseline is 2D Cartesian constant-density, Newtonian, laminar-model transport. No guarantee of turbulent or 3D prediction. Use the complete master handoff for mathematical derivations, all acceptance thresholds and G–L expansion gates.
