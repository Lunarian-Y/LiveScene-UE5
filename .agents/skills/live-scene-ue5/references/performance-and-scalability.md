# Performance, VRAM & Scalability Optimization

## Responsibility
Measure real hardware performance honestly, isolate bottlenecks with UE5 profiling tools, optimize without silently degrading visual fidelity, and deliver clear, repeatable quality tiers.

## Hardware-Adaptive Targets (Targets ≠ Measurements)

Always detect actual hardware first via `scripts/env_check.py`. Initial reference laptop (i7-13620H, RTX 4060 Laptop 8 GB VRAM, 16 GB RAM):

| Quality Tier | Target Goal (Reference RTX 4060 8 GB) | Key Settings (`DefaultScalability.ini`) |
| --- | --- | --- |
| **Performance** (`sg.* 0`) | High framerate / lower-spec fallback | SSR reflections, lower Lumen probe resolution, 1024 shadow resolution, `ViewDistanceScale=0.7` |
| **Balanced** (`sg.* 1`) | **1080p ~60 FPS target** | Lumen Software RT (`DownsampleFactor=16`), half-res Lumen reflections, VSM bias `0.5` |
| **High** (`sg.* 2`) | **1080p/1440p 45–60 FPS target** | Full-res Lumen reflections, VSM bias `0.0`, `ViewDistanceScale=1.25` |
| **Cinematic** (`sg.* 3`) | Showcase visual priority + smooth frame pacing | High Lumen gather (`DownsampleFactor=8`), VSM bias `-0.5`, 4K shadow cap, `ViewDistanceScale=1.5` |

*Never report targets as measured results. Report exact actual measured numbers, and state explicitly when a hardware target is not met along with concrete tradeoffs.*

## Strict Honesty & Parity Rules

Distinguish explicitly in every report:
- Output display resolution vs. internal render resolution (`r.ScreenPercentage`)
- Super-resolution mode (Native / TSR / DLSS—only if verified installed)
- Native rendered FPS vs. frame-generated display FPS
- Dedicated GPU VRAM (`nvidia-smi memory.used`), process RAM (`psutil RSS`), and UE5 texture pool budget (`r.Streaming.PoolSize`)
- **Prohibited**: Never secretly lower `r.ScreenPercentage`, disable Lumen/shadows, delete visible foliage/props, or enable frame generation to claim an "equal-quality" speedup.

## Profiling & Measurement Protocol

1. **Prefer packaged builds** over Editor PIE. Use **Development** builds for `CsvProfiler`, `Stat Unit`, `Stat GPU`, `ProfileGPU`, `Stat Streaming`, and **Unreal Insights**; distinguish Development diagnostics from final **Shipping** runtime runs (Shipping strips `CsvProfiler`).
2. **Required test viewpoints / scenarios**:
   - Home establishing view
   - Hero close-up
   - Highest geometric/foliage complexity angle
   - Water / high-reflection view (if present)
   - Continuous fly/walk traversal route
3. **Required metrics per run** (`scripts/ue5_capture_and_perf.py`):
   - Hardware, GPU driver, UE5 version, build config (`Development`/`Shipping`), exact resolution & quality tier
   - Warmup duration (exclude cold PSO/shader compile frames separately from steady-state!) and actual sample duration
   - Mean FPS, Mean frame time (ms), **P95 frame time (ms)**, **P99 frame time (ms)**, hitch counts (`>33.3ms`, `>50ms`)
   - GameThread / RenderThread / GPU ms (from `CsvProfiler`) + GPU VRAM MiB & Process RAM MiB
   - Any unavailable metric must be explicitly labeled `"unavailable"` with reason.

## Reject misleading comparisons

1. Use a fresh output directory and one Development process. Run `ue5_capture_and_perf.py --exe <exe> --out-dir <run> --profile --frames 1200` as a startup probe. The frame count is a budget. Sampling starts at launch, and the warmup option delays the first still. The legacy `warmed_steady_state` field only trims a small prefix. Check the actual interval before reporting steady-state FPS.
2. Match the CSV filename to the current log, require fresh data and the expected frame count and footer. Check normal engine shutdown. A profiling return code of 777003 needs those checks and a separate clean Shipping exit test. Keep missing data unavailable.
3. For traversal, log input timestamps and match a recorded event in the CSV. Capture a landmark or HUD label at each stop. Exclude focus jumps, switches and warmup. Reject runs that end before the last measurement window. Increase the frame budget for fast machines and allow enough time for slow ones.
4. Read back each actual quality group, render scale, AA, shadow and reflection setting. Compare the last applied value. Capture size may include Windows DPI scaling. Record requested and internal resolutions separately.
5. Repeat in reverse order. Report median results and run variation. If the direction reverses, preserve the baseline configuration. A VSM queue warning alone does not justify enabling Nanite globally. Compare affected assets in a copy and include shadow quality, P95/P99, VRAM and package size.

## Bottleneck-First Optimization Order

1. **Identify the limiter first**: GameThread (CPU logic/ticks), RenderThread (draw calls/culling), GPU (VSM/Lumen/overdraw/shaders), or VRAM/Streaming (texture pool thrash).
2. **Keep an A/B baseline**: Save baseline screenshots + `capture_perf_report.json` before changes; change one variable at a time and verify visual parity under identical pose, resolution, and exposure.
3. **High-leverage real-time fixes**:
   - Disable WPO shadow invalidation on distant foliage (`WorldPositionOffsetDisableDistance`) to stop VSM page thrashing.
   - Instance repeated rocks/foliage/fittings (ISM/HISM) to slash RenderThread draw calls.
   - Right-size texture resolutions (1K–2K tiled vs. unnecessary 4K/8K) to stay comfortably under 8 GB VRAM.
   - Bound translucent/particle overdraw and avoid unnecessary `Tick` on static actors.
