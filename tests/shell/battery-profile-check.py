"""Exercise battery profile receipts with a private journal and fake hardware."""

import importlib.machinery
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
loader = importlib.machinery.SourceFileLoader(
    "battery_monitor_test", str(ROOT / "scripts/hardware/battery-monitor"))
spec = importlib.util.spec_from_loader(loader.name, loader)
monitor = importlib.util.module_from_spec(spec)
loader.exec_module(monitor)
power = monitor.power


class BatteryProfileReceipts(unittest.TestCase):
    def setUp(self):
        self.runtime = tempfile.TemporaryDirectory()
        self.addCleanup(self.runtime.cleanup)
        self.env = patch.dict(os.environ, {"XDG_RUNTIME_DIR": self.runtime.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.config = {"backend": "ppd", "battery": {"profile": "power-saver"}}
        self.status = {"source": "battery", "status": "Discharging", "level": 20}
        self.current = "balanced"
        self.writes = []
        self.device = {"backend": "ppd", "executable": "/fake/powerprofilesctl",
                       "executable_dev": 1, "executable_ino": 2}
        for target, value in (
            (power, "no_legacy_manual_receipt"),
            (power, "battery_status"),
            (power, "profile_identity"),
            (power.thermal, "native_profiles"),
            (power.thermal, "set_profile"),
        ):
            replacement = {
                "no_legacy_manual_receipt": lambda: None,
                "battery_status": lambda _config: dict(self.status),
                "profile_identity": lambda _config: dict(self.device),
                "native_profiles": lambda _backend: (self.current, ["balanced", "performance", "power-saver"]),
                "set_profile": self.set_profile,
            }[value]
            mock = patch.object(target, value, replacement)
            mock.start()
            self.addCleanup(mock.stop)

    def set_profile(self, _config, target, _journal, expected=None):
        self.assertEqual(self.current, expected)
        self.writes.append((self.status["source"], self.current, target))
        self.current = target
        return True

    def data(self):
        journal = power.Journal("fixture")
        try:
            return dict(journal.data)
        finally:
            journal.close()

    def save(self, **entries):
        journal = power.Journal("fixture")
        try:
            journal.data.update(entries)
            journal.save()
        finally:
            journal.close()

    def automatic(self):
        monitor.automatic_profile(self.config, "fixture")

    def test_source_transition_rearms_with_new_baseline_without_cross_source_restore(self):
        self.automatic()
        self.assertEqual(self.writes, [("battery", "balanced", "power-saver")])
        self.status.update(source="external", status="Charging", level=25)
        self.current = "performance"  # Native owner selected an AC profile.
        self.automatic()
        self.assertEqual(len(self.writes), 1)
        self.assertNotIn("profile", self.data())
        self.status.update(source="battery", status="Discharging", level=20)
        self.current = "balanced"  # Native owner selected a new battery baseline.
        self.automatic()
        self.assertEqual(self.data()["profile"]["before"], "balanced")
        self.assertEqual(self.writes[-1], ("battery", "balanced", "power-saver"))
        self.status.update(level=40)
        self.automatic()
        self.assertEqual(self.writes[-1], ("battery", "power-saver", "balanced"))
        self.assertNotIn("profile", self.data())

    def test_preexisting_known_invalidation_is_retired_on_same_source(self):
        self.save(source="external", automatic=True,
                  profile={"before": "balanced", "applied": "power-saver",
                           "reason": "automatic", "source": "battery"},
                  profile_invalidated={"reason": "source-transition", "from": "battery", "to": "external"})
        self.status.update(source="external", status="Charging")
        self.current = "performance"
        self.automatic()
        self.assertEqual(self.writes, [])
        self.assertNotIn("profile", self.data())
        self.assertNotIn("profile_invalidated", self.data())
        self.assertNotIn("automatic", self.data())
        self.status.update(source="battery", status="Discharging")
        self.automatic()
        self.assertEqual(self.data()["profile"]["before"], "performance")

    def test_already_selected_profile_is_not_claimed_or_restored(self):
        self.current = "power-saver"
        self.automatic()
        self.assertNotIn("profile", self.data())
        self.status.update(source="external", status="Charging")
        self.automatic()
        self.assertEqual(self.writes, [])
        self.assertNotIn("automatic", self.data())

    def test_unknown_or_same_source_invalidation_remains_blocked(self):
        for invalidation in (
            {"reason": "source-transition", "from": "unknown", "to": "battery"},
            {"reason": "user-selection", "from": "battery", "to": "battery"},
            {"reason": "external-change", "from": "battery", "to": "battery"},
        ):
            with self.subTest(invalidation=invalidation):
                self.save(source="battery", automatic=False,
                          profile={"before": "balanced", "applied": "power-saver",
                                   "reason": "automatic", "source": "battery"},
                          profile_invalidated=invalidation)
                with self.assertRaisesRegex(ValueError, "invalidated"):
                    self.automatic()
                self.assertEqual(self.data()["profile_invalidated"], invalidation)
                self.assertEqual(self.writes, [])

    def test_pending_writes_remain_blocked_through_source_transitions(self):
        for operation, reason in (("enable", "automatic"), ("restore", "automatic"), ("select", "user")):
            with self.subTest(operation=operation):
                pending = {"operation": operation, "before": "balanced", "target": "power-saver",
                           "original_before": "balanced", "reason": reason, "source": "battery",
                           "device": self.device}
                self.save(source="battery", automatic=True,
                          profile={"before": "balanced", "applied": "power-saver",
                                   "reason": "automatic", "source": "battery"},
                          profile_pending=pending)
                self.status.update(source="external", status="Charging")
                with self.assertRaisesRegex(ValueError, "unresolved profile write"):
                    self.automatic()
                self.status.update(source="battery", status="Discharging")
                with self.assertRaisesRegex(ValueError, "unresolved profile write"):
                    self.automatic()
                data = self.data()
                self.assertEqual(data["profile_pending"], pending)
                self.assertIn("profile", data)
                self.assertIn("profile_invalidated", data)
                self.assertEqual(self.writes, [])

    def test_interrupted_enable_after_native_write_is_not_replayed_or_restored(self):
        def interrupted(config, target, journal, expected=None):
            self.set_profile(config, target, journal, expected)
            raise ValueError("simulated interruption after write")

        with patch.object(power.thermal, "set_profile", interrupted):
            with self.assertRaisesRegex(ValueError, "simulated interruption"):
                self.automatic()
        self.assertEqual(self.data()["profile_pending"]["operation"], "enable")
        self.status.update(source="external", status="Charging")
        with self.assertRaisesRegex(ValueError, "unresolved profile write"):
            self.automatic()
        self.status.update(source="battery", status="Discharging")
        with self.assertRaisesRegex(ValueError, "unresolved profile write"):
            self.automatic()
        self.assertEqual(self.writes, [("battery", "balanced", "power-saver")])
        self.assertIn("profile_pending", self.data())
        self.assertNotIn("profile", self.data())

    def test_transition_during_existing_receipt_check_does_not_use_retired_effect(self):
        self.automatic()
        self.status.update(source="external", status="Charging")
        journal = power.Journal("fixture")
        try:
            with self.assertRaisesRegex(ValueError, "source transition; retry"):
                power.restore_profile(self.config, journal, "automatic")
        finally:
            journal.close()
        self.assertNotIn("profile", self.data())
        self.assertEqual(self.writes, [("battery", "balanced", "power-saver")])

    def test_transition_during_existing_apply_does_not_claim_stale_effect(self):
        self.automatic()
        self.status.update(source="external", status="Charging")
        journal = power.Journal("fixture")
        try:
            with self.assertRaisesRegex(ValueError, "source transition; retry"):
                power.apply_profile(self.config, journal, "manual")
        finally:
            journal.close()
        self.assertNotIn("profile", self.data())
        self.assertEqual(self.writes, [("battery", "balanced", "power-saver")])


if __name__ == "__main__":
    unittest.main()
