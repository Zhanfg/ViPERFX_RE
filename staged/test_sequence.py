import unittest
from dataclasses import replace
from sequence import Snapshot, Decision, decide, finish

GOOD = Snapshot(True, True, False, True, True, True)
class TestSequence(unittest.TestCase):
    def test_prepare(self):
        self.assertEqual(decide(GOOD), Decision.PREPARE_VIPER)
    def test_disabled(self):
        self.assertEqual(decide(replace(GOOD, viper_enabled=False)), Decision.DOLBY_ONLY)
    def test_late(self):
        self.assertEqual(decide(replace(GOOD, hal_has_started=True)), Decision.DOLBY_ONLY)
    def test_gate_fail(self):
        self.assertEqual(decide(replace(GOOD, dolby_gate_ok=False)), Decision.STOP_AND_REPORT)
    def test_conflicts(self):
        for f in ("xml_owner_matches", "base_hash_matches", "driver_ready"):
            self.assertEqual(decide(replace(GOOD, **{f:False})), Decision.DOLBY_ONLY)
    def test_success(self):
        self.assertEqual(finish(driver_verified=True, xml_verified=True, hal_started_early=False, restore_verified=False), Decision.VERIFIED_PAIR)
    def test_partial_failure(self):
        self.assertEqual(finish(driver_verified=True, xml_verified=False, hal_started_early=False, restore_verified=True), Decision.RESTORE_DOLBY)
    def test_failed_restore(self):
        self.assertEqual(finish(driver_verified=False, xml_verified=False, hal_started_early=False, restore_verified=False), Decision.STOP_AND_REPORT)
    def test_race(self):
        self.assertEqual(finish(driver_verified=True, xml_verified=True, hal_started_early=True, restore_verified=True), Decision.RESTORE_DOLBY)
if __name__ == "__main__":
    unittest.main()
