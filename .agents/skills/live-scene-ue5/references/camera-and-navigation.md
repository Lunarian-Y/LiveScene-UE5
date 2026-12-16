# Camera, Input & Immersive Navigation System

## Responsibility
Provide a reusable, clean, template-free UE5 runtime exploration controller supporting Free Fly, Grounded Walk, Orbit, Guided Tour, Camera Presets, canonical Home reset, quality switching, motion pause, HUD toggle, and clean exit—verified with real Win32 keyboard and mouse input.

## Default Control Scheme

| Input | Action |
| --- | --- |
| `W / A / S / D` | Move forward / left / backward / right |
| `Mouse` | Look pitch & yaw (or orbit azimuth/elevation in Orbit mode) |
| `Q / E` | Move down / up (Free Fly mode) |
| `Left Shift` | Hold to boost movement speed |
| `Mouse Wheel` | Adjust movement speed (Fly/Walk) or orbit radius (Orbit) |
| `1 – 5` | Jump to curated inspection camera presets |
| `Home` | Restore canonical Home camera pose & FOV (and optional world time per brief) |
| `F` | Switch to **Free Fly** mode |
| `G` | Switch to **Grounded Walk** mode (eye height ~168 cm, snaps to walkable surface) |
| `O` | Switch to **Orbit** mode around hero pivot |
| `P` | Toggle **Guided Camera Tour** (manual input cleanly cancels tour) |
| `F1 / F2 / F3 / F4` | Switch scalability tier: Performance / Balanced / High / Cinematic |
| `Space` | Pause / resume ambient world motion |
| `H` | Toggle minimal HUD / on-screen hints |
| `F11` | Toggle Fullscreen / Windowed |
| `Esc` | Cleanly exit application (`QuitGame`) or open exit menu |

Adapt keybindings when a project requires custom shortcuts and document exact controls in `README.md`.

## Zero-Template Cleanliness Rule
- Strip all default third-person/first-person starter characters, guns, crosshairs, debug HUDs, and Epic sample overlays from packaged builds.
- Use either:
  1. **Zero-compiler Blueprint runtime** (`scripts/ue5_build_explorer_bp.py` -> `/Game/Blueprints/BP_LiveScenePawn` + `/Game/Blueprints/BP_LiveSceneGameMode`), verified on UE 5.9 with zero MSVC requirement.
  2. **Optional C++ runtime module** (`assets/cpp_runtime_template/LiveSceneExplorerPawn.*`), when `env_check.py` confirms a compatible MSVC + WinSDK toolchain.

## Walk Mode & Collision Requirements
- Verify ground collision, slopes, stair treads/risers, bridge decks, doorways, railings, and narrow passages in both directions.
- Eye height standard: **168 cm** above floor surface.
- When entering Walk (`G`) from mid-air or outside walkable bounds, trace downward for walkable ground or relocate safely to a documented landing point—never fall endlessly through the void.
- Set `complex_as_simple` collision on architectural bridges, stairs, and open pavilions so auto-generated convex hulls never block archways.

## Home Reset Semantics & Return-View Integrity
- Define explicitly in `ASSET_MANIFEST.json`: `"reset_semantics": "camera_only"` or `"camera_and_time"`.
- Pressing `Home` must cancel any active Tour/Orbit transition immediately and restore the exact Location, Rotation, and FieldOfView with zero residual velocity or stale preset override.
- Verify round-trip integrity (`Home -> move/preset -> Home`) and compare `01_home.png` vs `06_home_after_reset.png` to confirm zero drift.

## Real Input Verification Rule
- Direct camera transform injection is acceptable only for supplementary visual QA captures.
- Final acceptance **must** test real keyboard and mouse events against the packaged `.exe` (via `scripts/ue5_capture_and_perf.py --test-inputs`), verifying movement, look rotation, preset switching, Home reset, focus recovery, and `Esc` clean exit.
