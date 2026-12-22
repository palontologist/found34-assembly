"""Primitive graph for connector insertion (schema + helpers).

Muscle Memory currently hard-codes phase ids 0/1/2 (approach / grasp-lift /
place-release).  Assembly needs a variable primitive graph per connector family;
this module defines that schema and a default RJ45 insertion order.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class PrimitiveSpec:
    name: str
    kind: str                       # "engram" | "reflex" | "check"
    rate_hz: int = 30
    engram: Optional[str] = None    # e.g. phase0_approach.pt
    reflex: Optional[str] = None    # e.g. seated_detector / spiral_force_guard
    entry: list[str] = field(default_factory=list)
    exit: list[str] = field(default_factory=list)
    max_duration_s: float = 10.0
    safety: dict = field(default_factory=dict)

    def to_dict(self):
        return asdict(self)


CONNECTOR_PRIMITIVES: list[PrimitiveSpec] = [
    PrimitiveSpec("approach", "engram", rate_hz=30, engram="phase0_approach.pt",
                  exit=["within_2cm"], max_duration_s=8.0),
    PrimitiveSpec("align", "engram", rate_hz=30, engram="phase0_align.pt",
                  exit=["pixel_err_lt_0.02"], max_duration_s=6.0),
    PrimitiveSpec("contact", "reflex", rate_hz=500, reflex="seated_detector",
                  entry=["aligned"], exit=["CONTACT"], max_duration_s=4.0,
                  safety={"force_cap_N": 20.0, "speed_mm_s": 10.0}),
    PrimitiveSpec("search", "reflex", rate_hz=500, reflex="spiral_force_guard",
                  entry=["CONTACT"], exit=["INSERTING", "JAM"], max_duration_s=5.0,
                  safety={"spiral_radius_mm": 2.5, "force_cap_N": 20.0}),
    PrimitiveSpec("insert", "reflex", rate_hz=500, reflex="seated_detector",
                  entry=["INSERTING"], exit=["SEATED", "JAM"], max_duration_s=4.0,
                  safety={"force_cap_N": 20.0, "speed_mm_s": 5.0}),
    PrimitiveSpec("verify_seated", "check", rate_hz=30,
                  entry=["SEATED"], exit=["verified"],
                  safety={"methods": ["seated_signature", "gripper_width"]}),
]


def build_connector_manifest(task: str = "EthernetRJ45_insert",
                             engram_dir: str = "artifacts/unibot/brain/tasks/G1_Dex1_PlugInEthernet",
                             primitives: list[PrimitiveSpec] | None = None) -> dict:
    prims = primitives or CONNECTOR_PRIMITIVES
    return {
        "task": task,
        "schema_version": "0.1",
        "engram_dir": engram_dir,
        "rates_hz": {"policy": 30, "contact_reflex": 500},
        "safety": {"force_cap_N": 20.0, "max_tip_speed_mm_s": 10.0, "estop": True},
        "primitives": [p.to_dict() for p in prims],
    }
