# Architecture — contact-verified connector assembly

## Primitive graph

```
approach (vision / engram)        # coarse pre-insert pose, cm-level
  -> align (wrist cam visual)     # centre plug on socket, <1 mm target
  -> contact (force/current)      # detect first touch, stop descend
  -> search (force-guarded spiral)# x/y compliance search while in contact
  -> insert (force/depth ramp)    # push to seated depth under force cap
  -> verify seated (signature)    # force plateau/spike/drop + depth + width
  -> [fasten / inspect]           # torque spec / continuity / vision check
```

- `approach` and `align` can reuse existing Muscle Memory phase engrams (the
  `PlugInEthernet` p0 is already contact-segmented and vision-trained, 334 KB).
- `contact → search → insert → verify seated` is the new **contact reflex**:
  deterministic, 100–1000 Hz, independent of the 30 Hz policy loop.
- A per-task JSON `manifest` (schema below) chains primitives with entry/exit signals
  and timeouts, instead of hard-coded phase ids 0/1/2.

## Seated detector (`seated_detector.py`)

Input per sample: `force` (N, axial or `|F|`), `depth` (m, axial insertion travel),
optional `width` (gripper/plug opening). Output state machine:

- `APPROACH` → `CONTACT` when `force >= contact_force`
- `CONTACT` → `INSERTING` when `depth > depth_contact` or `force >= insert_force`
- `INSERTING` → `SEATED` when either:
  - force reaches `seated_force_min` **and** depth >= `seated_depth - tol` for `hold_n` samples, or
  - force peak >= `spike_force` followed by a drop to <= `spike_drop_ratio * peak` (click), or
  - depth reaches `seated_depth` with force above `seated_force_min`.
- `JAM` if `force > force_cap` (safety) or `force > stall_force` with depth progress
  below `min_progress` for `stall_n` samples → signal for micro-backoff / re-search.
- `NO_CONTACT` if max travel/time budget expires before contact.

The detector is deliberately simple and testable; once traces are recorded, its
features can feed a tiny (<50k-param) 1D-CNN/MLP classifier for connector families.

## Interface with Muscle Memory / UniBot

Add optional observation keys without breaking the existing template:
- `observation.force_torque` (up to 6, float32) or `observation.joint_current` residual
- `observation.images.cam_wrist_high` / macro wrist camera
- the existing `observation.state.*_gripper` stays for width proxy.

The assembly policy remains a standard `metadata/get_action/reset` websocket policy:
- 30 Hz phase engram chunks for approach/align,
- inner contact-loop callback at robot control rate (100–1000 Hz) handled by the
  robot bridge / Rust safety harness,
- `verify seated` emits explicit subgoal confirmation to the monitor (same pattern as
  ColorArrangement `explicit_only` visual verification).

## Primitive manifest sketch

```json
{
  "task": "EthernetRJ45_insert",
  "primitives": [
    {"name": "approach", "engram": "phase0_approach.pt", "rate_hz": 30, "exit": "within_2cm"},
    {"name": "align", "engram": "phase0_align.pt", "rate_hz": 30, "exit": "pixel_err_<0.02"},
    {"name": "contact", "reflex": "seated_detector", "rate_hz": 500, "exit": "CONTACT"},
    {"name": "search", "reflex": "spiral_force_guard", "rate_hz": 500, "exit": "INSERTING|JAM"},
    {"name": "insert", "reflex": "seated_detector", "rate_hz": 500, "exit": "SEATED|JAM"},
    {"name": "verify", "checks": ["seated_signature", "continuity?"], "exit": "SEATED"}
  ]
}
```
