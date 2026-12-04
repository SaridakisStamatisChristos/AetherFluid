# A–F closure evidence

This is a release candidate evidence ledger, not a declaration of full acceptance.

- Baseline 85e4188: actual complete native/science qualification run 47409510031 passed. Four native artifacts and scientific results were recovered and checked; see baseline-artifacts.json.
- Scoped integration a0d76892, run 47417892131: 101 passed, 14 warnings. Added independent temporal convergence, flux mutation, all-case deterministic replay, decoded video and worker lifecycle tests.
- Scoped integration 5d2fd989 (47418242591), 7ce9dc41 (47418816833) and 3f56fad3 (47419628484): successful. Intermediate release runs superseded by newer revisions are not final evidence.
- Prior cavity benchmark: 128², Re=100, RMS u=0.0023104331924588685 and v=0.0035602054065107295; max errors 0.005281466934811417 and 0.007071617694923843. No threshold relaxed.
- Native locks recovered from actual artifacts and validated against published PyPI hashes; exact checkout and per-artifact SHA-256 now recorded.
- New closure: live committed snapshots, aligned comparison, probe CSV and history, requested/effective step and governing constraint logs, persistent sweep ledger, export progress and cancellation, full-resolution decoded-frame comparison, native W4/W5 and showcase artifacts.

## Outstanding qualification
Exact final-head CI, final screenshot inspection, execution of the five-case CLI replay, independent wall/rotation and semantic pixel tests, full benchmark reference hardware characterization and distribution-license review are not inferred from code existence or earlier green runs. Windows offline runtime smoke is not OS-level network isolation; Ubuntu has a dedicated namespace test. W4 offscreen timing is a software event-loop measurement, not a physical display measurement. W5 process RSS excludes the FFmpeg subprocess. Factual published reference data and upstream bundled licenses require distribution review before public redistribution. No license selection, merge, or external certification is implied.

G–L are preserved in the original master specification and remain future work.

## Windows interoperability repair

Run 47420851418 at b0e1600: both Ubuntu native lanes and science passed; both Windows lanes had 107 passing tests and two multimedia failures (FFmpeg 9.1 removed -vsync; Chocolatey shim cancellation left an open file handle). See failures/F-004.md. Repair is committed with strict regression assertions; fresh exact-head results required.

Run 47425424616: all 110 tests passed on Windows 3.12; remaining failure was native desktop screenshot geometry. Actual artifact showed 1748×720 instead of 1280×720 and missing Qt font glyphs. See failures/F-005.md; repaired candidate requires a fresh native matrix.

## RC1 designation

Exact head d2f6640 passed scoped integration 47430775200 and all five release lanes 47430775211. Twelve native desktop screenshots across Windows and Ubuntu, three cases and two target resolutions, were inspected; actual dimensions are correct and text readable. The scientific artifact independently confirms the published Re=100 cavity numerical target. Evidence manifest: [rc1-evidence.json](rc1-evidence.json). Windows W4 achieved 18.94 FPS versus 20 FPS target, while Ubuntu achieved 28.72 FPS; both timer p95 targets passed. Windows W5 memory unavailable. These are open nonfunctional qualification items, not silently waived. MIT selected for original code; binary/reference redistribution review remains open. RC1 is not a full A–F acceptance or certified release. Version/license/documentation changes follow the tested revision; new CI is separate.
