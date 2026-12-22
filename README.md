# found 34 — Assembly (contact-verified connector insertion)

> **Solo high-value task experiment:** take one connector family — starting from the
> UniBot **Ethernet plug-in / disconnect** tasks we already have engrams and demos for —
> and build a small, edge-native, contact-verified insertion model that can be demoed
> to industry.

This is the found 34 instinct layer applied to real assembly work: **small local phase
engrams + a deterministic contact/force reflex + explicit "seated" verification**.
No giant VLA. One connector family, measured to production-style metrics.

## The structural gap we are closing

Muscle Memory's current engrams are pick-place shaped:

```
approach(0) -> grasp/lift(1) -> place/release(2)
```

Assembly is longer-horizon and contact-dominated:

```
approach -> align -> contact -> search -> insert -> verify seated -> fasten -> inspect
```

Vision alone cannot close a connector: sub-millimetre tolerance needs force/current/tactile
feedback (FINEST, Peg-in-Bench, ForceLab exist for this reason). Our existing
`contact-verified grasp supervisor` is the right pattern; the extension is a
**contact-verified insertion supervisor**: contact trigger, force-guarded search,
insertion ramp, and **seated detection from force/depth/width signatures** (with
camera/continuity verification).

## Why Ethernet (RJ45) first

We already have the motion data and phase engrams:

| Task | Episodes | Frames | Labels | Vision engrams |
|---|---:|---:|---|---|
| `G1_Dex1_PlugInEthernet` | 1,009 | 496,037 | 100% contact-segmented | p0 128px, p1/p2 96px |
| `G1_Dex1_DisconnectEthernet` | 1,025 | 323,878 | 100% contact-segmented | p0 128px, p1/p2 96px |

- right-hand dominant, repeatable plug/socket geometry;
- clear insertion/seated/click mechanics transferable to the wider connector family
  (2 large + 2 small cable connectors, PCB/spring pins, bayonet plugs);
- we can start **without new data collection** for the motion engrams, and spend the
  two weeks on contact sensing + seeded geometry.

## What is in this repo (scaffold)

| Path | Role |
|---|---|
| `docs/experiment-2week.md` | Task, sensors, metrics, 2-week plan, gates, model-size budget |
| `docs/architecture.md` | Primitive graph, contact reflex, seated detector, interface with Muscle Memory |
| `python/assembly/seated_detector.py` | Force/depth/width signature state machine: approach → contact → insert → seated/jam |
| `python/assembly/primitives.py` | Connector insertion primitive graph + per-primitive spec schema |
| `scripts/synth_force_demo.py` | Synthetic force/depth traces (success, jam, no-contact) demo |
| `tests/test_assembly.py` | Seated-detector + primitive-graph tests |

## Quickstart

```bash
python -m unittest discover -s tests -v
python scripts/synth_force_demo.py
```

## Small model budget

The model stays **small**:

- existing Muscle Memory phase engrams: **~0.8M params each / ~334 KB per phase** (CPU, single-digit ms/chunk);
- seated detector: threshold state machine now, optional 1D-CNN/MLP over force/current/depth/vision **<50k params**;
- residual calibration: a few KB of per-connector thresholds.

Total still ~1M-class, trainable/fine-tunable on CPU from **a few hundred labelled trials** plus the existing 1,000+ Ethernet demo episodes.

## Honest scope

- This is a bench experiment, not a certified production cell. Force caps, velocity limits and an e-stop are assumed.
- Without a wrist F/T sensor, a **joint-current / torque residual** can act as a weaker force proxy; the seated detector takes a generic `force` channel so either source plugs in.
- Gesture/assembly engrams are not retrained here — we first test whether the **contact/verification layer** turns existing PlugInEthernet engrams into a reliable seated insertion.

## Links

- Muscle Memory / Brain Router: https://github.com/palontologist/unibot-muscle-memory
- Model + live dataset: https://huggingface.co/palontologist/found34-muscle-memory
- SpeechSign → signs project: https://github.com/palontologist/found34-signs
- UniBot submission template: https://github.com/unitreerobotics/unibot_submission

MIT License.
