# Camera, Input & Immersive Navigation System

## Responsibility
Provide a reusable, clean, template-free UE5 runtime exploration controller supporting Free Fly, Grounded Walk, Orbit, Guided Tour, Camera Presets, canonical Home reset, quality switching, motion pause, HUD toggle, and clean exit—verified with real Win32 keyboard and mouse input.

## Suggested controls for a finished scene

Treat this table as a design target. Advertise only bindings verified in the current package. The Blueprint starter uses DefaultPawn movement, configurable teleport presets, Home, G/O viewpoints, time dilation, quality commands, suppression of engine messages and quit. Add real mode logic in scene-owned code or Blueprints.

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
  1. **Blueprint scaffold**. Set `UE5_EXPLORER_CONFIG` to a JSON file with unused `pawn_path` and `gamemode_path` asset names. The generator refuses to overwrite existing assets. Keep a custom controller when refining an existing level.
  2. **Optional C++ runtime module** (`assets/cpp_runtime_template/LiveSceneExplorerPawn.*`), when `env_check.py` confirms a compatible MSVC + WinSDK toolchain.

## Walk Mode & Collision Requirements
- Verify ground collision, slopes, stair treads/risers, bridge decks, doorways, railings, and narrow passages in both directions.
- Eye height standard: **168 cm** above floor surface.
- When entering Walk (`G`) from mid-air or outside walkable bounds, trace downward for walkable ground or relocate safely to a documented landing point—never fall endlessly through the void.
- Use deliberate floor, stair and rail proxies where a convex hull would seal a doorway. Check sky, decorative meshes and distant terrain for unintended blocking. Use per-triangle collision selectively and inspect the path in both directions.

## Mode transitions and in-game guidance

- Drive the guide from the possessed Pawn's state. Show only currently valid actions, keep mouse look active and distinguish key labels from clickable buttons. Localize labels and cook the required glyphs or texture atlas.
- A compact guide can expand with Tab and hide with H. If provided, test compact → expanded → hidden → change mode → restore. Check the pause hint, preset badge clearing on manual motion, and the documented startup state after relaunch.
- In Walk, traverse a threshold and stairs, release movement and verify stopping. In Orbit, rotate and zoom while the target stays centered. During a tour, move the mouse, then press a movement key. Wait and check that automatic motion stays cancelled.
- Hold and release keys, including Shift, through mode changes. If input polling fails in the packaged build, check possession, focus and explicit pressed/released bindings. Clear transient state on focus loss and Home.

## Home Reset Semantics & Return-View Integrity
- Define explicitly in `ASSET_MANIFEST.json`: `"reset_semantics": "camera_only"` or `"camera_and_time"`.
- Pressing `Home` must cancel any active Tour/Orbit transition immediately and restore the exact Location, Rotation, and FieldOfView with zero residual velocity or stale preset override.
- Compare `01_home.png`, `02_moved_input.png` and `07_home_after_reset.png` by static landmarks and FOV. Allow for moving particles and reflections.

## Real Input Verification Rule
- Direct camera transform injection is acceptable only for supplementary visual QA captures.
- Run `scripts/ue5_capture_and_perf.py --test-inputs` against the packaged executable. It covers W, mouse motion, presets 2–5, Home and Esc. Inspect the captures and separately test the actual mode bindings, extra presets, focus recovery and custom HUD.
