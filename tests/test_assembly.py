import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from assembly.seated_detector import AssemblyState, SeatedConfig, SeatedDetector  # noqa: E402
from assembly.primitives import build_connector_manifest  # noqa: E402


class SeatedDetectorTest(unittest.TestCase):
    def _run(self, pairs, cfg=None):
        det = SeatedDetector(cfg or SeatedConfig())
        for f, d in pairs:
            det.update(f, d)
        return det

    def test_seated_by_depth_and_force(self):
        pairs = [(0.1, 0.0001 * i) for i in range(10)]                 # approach
        pairs += [(1.8, 0.0005)]                                         # contact
        pairs += [(2.0 + 0.5 * i, min(0.008, 0.0005 + 0.0002 * i)) for i in range(1, 50)]
        det = self._run(pairs)
        self.assertEqual(det.state, AssemblyState.SEATED)
        self.assertTrue(any("seated" in e.reason or "click" in e.reason for e in det.events))

    def test_seated_by_click_drop(self):
        pairs = [(0.1, 0.0 * i) for i in range(10)]
        pairs += [(1.8, 0.0005), (3.0, 0.001), (6.0, 0.004), (13.0, 0.006), (4.0, 0.006), (3.5, 0.006)]
        cfg = SeatedConfig(seated_depth=0.02)  # force click path only
        det = self._run(pairs, cfg)
        self.assertEqual(det.state, AssemblyState.SEATED)
        self.assertTrue(any("click_drop" in e.reason for e in det.events))

    def test_jam_by_force_cap(self):
        pairs = [(0.1, 0.0)] * 5 + [(25.0, 0.001)]
        det = self._run(pairs)
        self.assertEqual(det.state, AssemblyState.JAM)

    def test_jam_by_stall(self):
        pairs = [(0.1, 0.0)] * 5 + [(1.8, 0.0005)]
        pairs += [(8.0, 0.0006)] * 12
        det = self._run(pairs)
        self.assertEqual(det.state, AssemblyState.JAM)

    def test_no_contact(self):
        pairs = [(0.1, 0.0005 * i) for i in range(80)]
        det = self._run(pairs)
        self.assertEqual(det.state, AssemblyState.NO_CONTACT)

    def test_manifest_primitives(self):
        m = build_connector_manifest()
        names = [p["name"] for p in m["primitives"]]
        self.assertEqual(names, ["approach", "align", "contact", "search", "insert", "verify_seated"])
        self.assertEqual(m["rates_hz"]["contact_reflex"], 500)


if __name__ == "__main__":
    unittest.main()
