# User guide

Open the studio and double-click an experiment in the left catalogue. Edit the JSON draft in the inspector; SI units and primitive names follow the project schema. Validate before run. A running simulation owns an immutable snapshot, so editing the draft cannot change it. Pause solver stops scheduling steps, not physical time playback. Cancel preserves accepted stored frames and a visibly cancelled run manifest.

The center view supports scalar, speed, signed velocity, pressure, vorticity and divergence fields, vectors, contours and frozen streamlines. Pan/zoom using the plot toolbar and click a cell to inspect the nearest sampled value. The timeline uses stored physical timestamps; playback uses nearest stored time. Global color ranges are computed across stored frames. A fixed range can be set explicitly; signed maps are symmetric about zero.

The SDK/CLI are headless. Every run directory contains the project, a manifest with exact project hash and environment, native NPY fields with checksums, frame index, diagnostics and step CSV. Checkpoints point to an accepted stored frame and can resume in a new run directory. Scientific bundle export verifies each field before copying.

MP4 encoding uses local FFmpeg with libx264 and verifies dimensions, rational frame rate, duration and decoded frame count using ffprobe. The timeline dialog permits trim, speed, hold and caption changes; a frame mapping sidecar identifies the actual stored source time. SVG embeds a raster heatmap with vector axes/text/overlays. Do not equate smooth rendering with higher-order numerical accuracy.

Read the master handoff for governing equations, signs, error definitions, reference case criteria, scope limits and the G–L expansion plan. Initial qualification is incomplete; do not use this product for safety-critical engineering.

## Probe history and sweep provenance

Click the field to inspect a physical point and plot its stored-time history. Export the same probe headlessly with:

```bash
python -m aetherfluid probe run --field dye --x 0.2 --y 0.3 --output probe.csv --json
```

CSV records units, requested and sampled locations, time and the nearest-cell method. Face fields are averaged to cells. Each sweep writes a durable sweep.json with input hashes, member statuses and completed run identifiers. Step logs retain requested and effective timestep and the governing constraint. Video export reports encoded-frame progress and supports cancellation before publishing the verified film. The release qualification workflow produces actual native screenshots, a 1080p film and measured desktop/encoding artifacts, with exact-revision hash inventories.
