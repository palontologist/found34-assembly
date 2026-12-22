# 2-week experiment — contact-verified Ethernet connector insertion

## One-line question

> Can a **small** found 34 stack (existing PlugInEthernet phase engrams + deterministic
> contact/seated reflex + optional <50k-param classifier) reach **>90% first-attempt,
> >95% with recovery** on one connector family (Ethernet RJ45 plug insertion), with
> seated detection F1 >0.95 and cycle time measured on a bench cell?

## Task

**T1 — Ethernet (RJ45) plug insertion into a fixed port** (then reverse: disconnect),
parametrized over:
- 2 plug types (patch cable plug; panel/keystone adapter) — later expand to the
  GB300-style connector family (2 large + 2 small cable connectors, PCB/spring pins,
  bayonet plugs);
- initial pose perturbations: ±5 mm x/y, ±3° yaw, ±5 mm height with re-approach;
- lighting/cable colour variation.

**Existing assets (no new demos needed for motion):**
- `G1_Dex1_PlugInEthernet`: 1,009 episodes / 496,037 frames, 100% contact-segmented,
  vision phase engrams p0 128px / p1,p2 96px (334 KB each);
- `G1_Dex1_DisconnectEthernet`: 1,025 episodes / 323,878 frames, contact-segmented;
- flight replay/audit tooling and 32-task supervisor calibration from 2026-12-22.

## Sensors

| Sensor | Why | Sampling |
|---|---|---|
| Wrist 6-axis F/T sensor | contact trigger, search force, seated signature, jam/damage cap | ≥500 Hz |
| Joint current / torque residual (fallback / extra) | cheap force proxy if no F/T; compare signal quality | ≥500 Hz |
| Wrist macro camera (≥640×480) | align plug over socket; visual confirmation of seated | 30 fps |
| Overhead camera | task context / failure video | 30 fps |
| Gripper encoder (existing) | width/plug retained proxy | policy rate |
| Optional mic / continuity | "click" / electrical seated check as label source, not required for control | — |

Safety: force cap 15–25 N (start 10 N), insertion speed ≤10 mm/s, e-stop + watchdog;
all actuator commands pass the found 34 deterministic safety gate.

## Metrics

Primary:
- **First-attempt insertion success** (seated verified, no human help)
- **Recovered success** (after jam/search/backoff within time budget)
- **Seated-detection F1 / precision / recall** vs human video/continuity label
- **Cycle time** (s per insertion; compare to ~124–160 s GB300-class multi-connector cycles)
- **Peak / RMS insertion force**, **jam rate**, **false seated rate**, **damage rate**

Secondary:
- Success vs initial pose offset (tolerance curve)
- Force signature separability (AUC) — force-only vs vision-only vs hybrid
- Model size / latency: policy chunk ms, detector µs, total params
- Data efficiency: success vs number of training trials (0 / 50 / 200 / 500)

## Two-week plan

### Week 1 — Instrument, baseline, detector
- **Day 1–2:** bench rig + sensor logging (force/depth/wrist cam), sync clocks; replay
  `PlugInEthernet` engrams in sim/hardware at low speed; record **50 baseline trials**
  (human teleop or scripted) → label contact, seated, jam events.
- **Day 3–4:** implement/calibrate `seated_detector.py` on real traces; add search
  primitive (spiral/force-guarded) and safety cap; test synthetic + replay traces.
- **Day 5:** freeze the primitive manifest + metrics dashboard; baseline numbers
  (vision-only engram, no force supervision; force detector + scripted align).

### Week 2 — Close the loop, perturb, measure
- **Day 6–7:** integrate contact reflex with existing approach/align engrams; run
  **100 trials** fixed fixture (success, seated F1, cycle time, force).
- **Day 8:** add pose/plug/lighting perturbations; **100 more trials**; collect
  failure taxonomy (misalign, cable drag, partial seat, false seat, jam).
- **Day 9:** train tiny seated classifier (if thresholds insufficient) on
  force/current/depth features; ablate: vision-only / force-only / hybrid;
  compare against a larger heuristic or external baseline if available.
- **Day 10:** **100 held-out trials** + 10 min demo video + short report; go/no-go.

**Go/no-go gate:** ≥90% first-attempt and ≥95% with recovery on T1, seated F1 ≥0.95,
zero damage, cycle time recorded; otherwise document the failure mode and iterate one
connector variant at a time.

## Expected results / risk register

- *Hypothesis:* force-seated supervision + small engrams beats vision-only by a large
  margin and is competitive with a much larger general policy on this narrow task.
- **Risks:** no F/T sensor → test joint-current proxy first; cable/plug compliance
  dominates force signature → add visual width/click features; fixture occlusion →
  wrist camera mount; G1 wrist/plug alignment → use compliant RCC or low-gain impedance.
- **What success buys:** a measured, fundable "contact-verified connector insertion"
  demo and the primitive schema to port to the wider LABIT operation families
  (screwing, press-fit, inspection).
