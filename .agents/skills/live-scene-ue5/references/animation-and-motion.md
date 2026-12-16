# Animation & Real-Time Environmental Motion

## Responsibility
Give the real-time world credible, physically sourced motion with varied rhythms while guaranteeing smooth loops, clean shadows, and reversible pause/reset behavior.

## Principles of Credible Environmental Motion

1. **Physical causation**: Every moving element must have an implied physical driver—prevailing breeze direction for foliage/banners/petals, gravity & channel gradient for water, buoyancy for floating objects, thermal draft for lantern sway or mist.
2. **Desynchronized rhythms**: Never drive trees, banners, water ripples, lanterns, and particles with the same sine frequency and phase. Vary:
   - **Frequency** (e.g. slow canopy sway `0.25–0.45 Hz`, faster leaf flutter `1.2–2.5 Hz`, lantern pendulum `0.55–0.85 Hz`, slow water swell `0.15–0.3 Hz`).
   - **Per-instance phase offset** derived from world position (`ObjectPositionWS` / `PerInstanceRandom`) so neighboring trees or lanterns never sway in robotic unison.
3. **Single authoritative clock**: Use UE5 World Time (`MaterialExpressionTime` / `Actor Tick` / `Sequencer` / `Niagara`) so global time dilation (`SetGlobalTimeDilation`) pauses and resumes all scene motion cleanly when the user presses `Space`.

## Choosing the UE5 Motion Mechanism

| Motion Type | Recommended UE5 Mechanism | Why |
| --- | --- | --- |
| Water ripples, foliage wind sway, banner ripple | Vertex World Position Offset (WPO) / UV Panner in Material | Zero CPU tick overhead, GPU-instanced across thousands of objects |
| Hanging lanterns, wind chimes, rotating waterwheel, floating buoys | Lightweight Blueprint/Actor sinusoidal transform or rotating movement component | Clean rigid-body motion with accurate shadow transforms |
| Characters, wildlife, mythic creatures | Blender Skeletal Mesh + `AnimSequence` (FBX `unreal_skeletal`) | Accurate bone deformation & seamless loop checks |
| Guided camera tour | `BP_LiveScenePawn` waypoint interpolation or `LevelSequence` (Sequencer) | Smooth easing and instant user handoff back to manual control |
| Cloth/fluid hero caches | Alembic `GeometryCache` or Chaos Cloth (only when hero justifies memory cost) | High visual fidelity for focal hero cloth/water |

## Verification Checks
- Observe from a **fixed camera** for at least 10 seconds to catch loop snaps, robotic synchronization, clipping into walls/beams, or flickering dynamic shadows.
- Verify **World Pause (`Space`)** freezes or slows ambient motion cleanly and resumes without jump-cut teleporting.
- Verify whether `Home` reset restores camera only or also resets animation/tour state according to the user's specified semantics.
