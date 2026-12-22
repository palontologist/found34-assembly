#!/usr/bin/env python3
"""Synthetic trace demo for SeatedDetector: success, jam, no-contact."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from assembly.seated_detector import SeatedConfig, SeatedDetector  # noqa: E402


def success_trace(n=80):
    depth = 0.0; force = 0.0
    for i in range(n):
        if i < 15:                       # approach
            depth = i * 0.00005; force = 0.1
        elif i < 25:                     # contact
            force = 1.8; depth = 0.0005
        elif i < 60:                     # insert ramp
            depth = min(0.008, (i - 25) * 0.0002)
            force = 2.0 + (depth / 0.008) * 4.0
        elif i < 65:                     # click spike
            force = 13.0; depth = 0.008
        else:                            # drop after click
            force = 4.0; depth = 0.008
        yield force, depth


def jam_trace(n=60):
    for i in range(n):
        if i < 15:
            yield 0.1, i * 0.00005
        elif i < 25:
            yield 2.0, 0.0005
        else:                            # pushing hard, no depth progress
            yield 8.0 + (i - 25) * 0.3, 0.0007


def no_contact_trace(n=80):
    for i in range(n):
        yield 0.1, i * 0.0005


def run(name, gen, cfg=None):
    det = SeatedDetector(cfg or SeatedConfig())
    for f, d in gen:
        det.update(f, d)
    print(f"== {name}: {det.state.value}")
    for e in det.events:
        if e.reason not in ("init",):
            print(f"   #{e.sample:03d} {e.state.value:10s} {e.reason}")


if __name__ == "__main__":
    run("success (depth+force+click)", success_trace())
    run("jam (force stall)", jam_trace())
    run("no contact (max travel)", no_contact_trace())
