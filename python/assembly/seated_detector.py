"""Force/depth/width signature state machine for contact-verified insertion.

The Muscle Memory grasp supervisor verifies a grasp from gripper stall/gap.
This module extends the same idea to insertion: detect first contact, track the
insertion ramp, and declare SEATED from force/depth/width signatures (plateau,
click/spike-drop, or target depth), while flagging JAM / NO_CONTACT states.

Input samples are taken from a wrist F/T sensor (axial force in N) or a
joint-current/torque residual proxy, plus insertion depth (m) and optional plug
width.  Deliberately deterministic and tiny: runs inside the 500-1000 Hz reflex
layer; an optional learned classifier can replace/extend it later.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class AssemblyState(str, Enum):
    APPROACH = "APPROACH"
    CONTACT = "CONTACT"
    INSERTING = "INSERTING"
    SEATED = "SEATED"
    JAM = "JAM"
    NO_CONTACT = "NO_CONTACT"


@dataclass
class SeatedConfig:
    # contact detection
    contact_force: float = 1.5          # N, first touch
    insert_force: float = 4.0           # N, clearly pushing
    depth_contact: float = 0.001        # m, insertion starts
    # seated criteria
    seated_force_min: float = 4.0       # N, sustained force needed with depth
    seated_depth: float = 0.008         # m, expected insertion depth (configurable)
    seated_depth_tol: float = 0.0015    # m, tolerance on seated depth
    hold_n: int = 3                     # consecutive samples satisfying seated condition
    spike_force: float = 12.0           # N, click/spike threshold
    spike_drop_ratio: float = 0.60      # force after click <= ratio * peak
    spike_window: int = 12              # samples to observe peak -> drop
    # jam / safety
    force_cap: float = 20.0             # N, hard safety limit -> JAM
    stall_force: float = 6.0            # N, high force with no depth progress
    min_progress: float = 0.0002        # m, per sample
    stall_n: int = 10                   # samples
    # budget
    max_travel: float = 0.030           # m, max approach travel without contact
    max_samples: Optional[int] = None    # optional timeout


@dataclass
class DetectorEvent:
    sample: int
    state: AssemblyState
    reason: str
    force: float
    depth: float
    width: Optional[float] = None


class SeatedDetector:
    def __init__(self, config: SeatedConfig | None = None):
        self.cfg = config or SeatedConfig()
        self.state = AssemblyState.APPROACH
        self.events: list[DetectorEvent] = []
        self.n = 0
        self.force = 0.0
        self.depth = 0.0
        self.max_force = 0.0
        self.peak_force = 0.0
        self._seated_run = 0
        self._stall_run = 0
        self._peak_idx = 0
        self._history: list[dict] = []
        self._emit("init")

    # ------------------------------------------------------------------ helpers
    def _emit(self, reason: str, width: Optional[float] = None):
        self.events.append(DetectorEvent(self.n, self.state, reason, self.force, self.depth, width))

    def _set(self, state: AssemblyState, reason: str):
        if state != self.state:
            self.state = state
        self._emit(reason)

    def update(self, force: float, depth: float, width: Optional[float] = None) -> AssemblyState:
        """Feed one sample (force N, depth m); returns the current state."""
        cfg = self.cfg
        self.n += 1
        f = float(force); d = float(depth)
        self.force, self.depth = f, d
        self.max_force = max(self.max_force, f)
        self._history.append({"n": self.n, "f": f, "d": d, "w": width,
                              "state": self.state.value})
        if cfg.max_samples is not None and self.n > cfg.max_samples and self.state not in (AssemblyState.SEATED, AssemblyState.JAM):
            self._set(AssemblyState.NO_CONTACT, "timeout")
            return self.state
        if self.state in (AssemblyState.SEATED, AssemblyState.JAM):
            return self.state

        # hard safety / jam checks first
        if f >= cfg.force_cap:
            self._set(AssemblyState.JAM, f"force_cap:{f:.1f}>{cfg.force_cap:.1f}")
            return self.state
        if len(self._history) >= 2:
            progress = d - self._history[-2]["d"]
            if f >= cfg.stall_force and progress < cfg.min_progress:
                self._stall_run += 1
            else:
                self._stall_run = 0
            if self._stall_run >= cfg.stall_n:
                self._set(AssemblyState.JAM, f"stall_at_force:{f:.1f}")
                return self.state

        if self.state == AssemblyState.APPROACH:
            if d > cfg.max_travel:
                self._set(AssemblyState.NO_CONTACT, "max_travel_without_contact")
                return self.state
            if f >= cfg.contact_force:
                self.state = AssemblyState.CONTACT
                self._emit(f"contact:{f:.2f}N")
            return self.state

        if self.state == AssemblyState.CONTACT:
            if f < cfg.contact_force * 0.5 and d <= cfg.depth_contact:
                self._set(AssemblyState.APPROACH, "contact_lost")
                return self.state
            if d > cfg.depth_contact or f >= cfg.insert_force:
                self.state = AssemblyState.INSERTING
                self._emit(f"inserting:depth={d*1000:.2f}mm,force={f:.2f}N")
            return self.state

        if self.state == AssemblyState.INSERTING:
            # click / spike-drop seated signature
            if f > self.peak_force:
                self.peak_force = f
                self._peak_idx = self.n
            if (self.peak_force >= cfg.spike_force
                    and (self.n - self._peak_idx) <= cfg.spike_window
                    and f <= cfg.spike_drop_ratio * self.peak_force
                    and d >= cfg.depth_contact):
                self._set(AssemblyState.SEATED, f"click_drop:peak={self.peak_force:.1f}->{f:.1f}")
                return self.state
            # depth + sustained force seated signature
            in_depth = abs(d - cfg.seated_depth) <= cfg.seated_depth_tol or d >= cfg.seated_depth - cfg.seated_depth_tol
            if in_depth and f >= cfg.seated_force_min:
                self._seated_run += 1
                if self._seated_run >= cfg.hold_n:
                    self._set(AssemblyState.SEATED, f"seated_depth_force:depth={d*1000:.2f}mm,force={f:.2f}N")
                    return self.state
            else:
                self._seated_run = 0
        return self.state

    def summary(self) -> dict:
        return {
            "state": self.state.value,
            "samples": self.n,
            "max_force": round(self.max_force, 3),
            "final_force": round(self.force, 3),
            "final_depth_mm": round(self.depth * 1000, 3),
            "events": [{"n": e.sample, "state": e.state.value, "reason": e.reason} for e in self.events],
        }
