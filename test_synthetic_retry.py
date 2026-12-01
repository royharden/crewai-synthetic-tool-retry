"""Check the fixed fixture and the pinned CrewAI retry path independently."""

import os
from pathlib import Path
import unittest
from unittest.mock import patch

from synthetic_retry import (
    OFFLINE_SETTINGS,
    SKU,
    SUCCESS_TOKEN,
    UNAVAILABLE,
    SyntheticBinLookup,
    run_lookup,
)


class FixtureTests(unittest.TestCase):
    def test_fixed_lookup_recovers_on_third_invocation(self) -> None:
        lookup = SyntheticBinLookup(fail_times=2)
        for _ in range(2):
            with self.assertRaisesRegex(RuntimeError, UNAVAILABLE):
                lookup.invoke(SKU)
        self.assertIn(SUCCESS_TOKEN, lookup.invoke(SKU))
        self.assertEqual(lookup.events, ["raise", "raise", "return"])

    def test_unavailable_fixture_stays_unavailable_for_the_retry_budget(self) -> None:
        lookup = SyntheticBinLookup(fail_times=100)
        for _ in range(6):
            with self.assertRaisesRegex(RuntimeError, UNAVAILABLE):
                lookup.invoke(SKU)
        self.assertEqual(lookup.events, ["raise"] * 6)

    def test_offline_settings_are_required_before_crewai_import(self) -> None:
        with patch("synthetic_retry.os.environ", dict.fromkeys(OFFLINE_SETTINGS, "false")):
            with self.assertRaisesRegex(RuntimeError, "offline study environment"):
                run_lookup(fail_times=2)


class CrewAIRetryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if any(os.environ.get(setting) != "true" for setting in OFFLINE_SETTINGS):
            raise RuntimeError("set the offline study environment before importing CrewAI")
        upstream = Path(os.environ["CREWAI_STUDY_UPSTREAM"]).resolve(strict=True)

        import crewai
        from crewai.tools import tool_usage
        from crewai.utilities import tool_utils

        if crewai.__version__ != "1.15.33":
            raise RuntimeError("expected CrewAI 1.15.33 from the pinned checkout")
        for module in (crewai, tool_usage, tool_utils):
            if upstream not in Path(module.__file__).resolve().parents:
                raise RuntimeError(f"{module.__name__} must load from the pinned checkout")

    def test_two_failures_then_retry_returns_the_bin(self) -> None:
        result, events = run_lookup(fail_times=2)
        self.assertEqual(events, ("raise", "raise", "return"))
        self.assertIn(SUCCESS_TOKEN, result)

    def test_exhausted_retries_report_failure(self) -> None:
        result, events = run_lookup(fail_times=100)
        self.assertIn("Moving on then", result)
        self.assertNotIn(SUCCESS_TOKEN, result)
        self.assertTrue(3 <= len(events) <= 6, events)
        self.assertEqual(events, ("raise",) * len(events))
