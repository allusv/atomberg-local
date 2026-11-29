"""Tests for metric counter decoding in the fan state parser."""

import importlib
import sys
import types
import unittest
from pathlib import Path

INTEGRATION_PATH = (
    Path(__file__).parents[1] / "custom_components" / "atomberg_local"
)
TEST_PACKAGE = "_atomberg_state_test"

# Load the pure API module without importing Home Assistant integration setup.
for name, path in (
    (TEST_PACKAGE, INTEGRATION_PATH),
    (f"{TEST_PACKAGE}.api", INTEGRATION_PATH / "api"),
):
    package = types.ModuleType(name)
    package.__path__ = [str(path)]
    sys.modules[name] = package

decode_state = importlib.import_module(f"{TEST_PACKAGE}.api.state").decode_state


class StateMetricTests(unittest.TestCase):
    def test_decodes_m1_runtime_and_energy_counters(self) -> None:
        state = decode_state("0,a,b,c,d,e,f,M1,a,b,c,10108885,112674519")

        self.assertIsNotNone(state)
        assert state is not None
        self.assertEqual(state.runtime_seconds, 10_108_885)
        self.assertEqual(state.energy_joules, 112_674_519)

    def test_ignores_counters_for_other_series(self) -> None:
        state = decode_state("0,a,b,c,d,e,f,I5,a,b,c,10108885,112674519")

        self.assertIsNotNone(state)
        assert state is not None
        self.assertIsNone(state.runtime_seconds)
        self.assertIsNone(state.energy_joules)

    def test_invalid_counters_do_not_discard_fan_state(self) -> None:
        state = decode_state("0,a,b,c,d,e,f,M1,a,b,c,-1,invalid")

        self.assertIsNotNone(state)
        assert state is not None
        self.assertFalse(state.power)
        self.assertIsNone(state.runtime_seconds)
        self.assertIsNone(state.energy_joules)

    def test_accepts_zero_and_ignores_missing_counter_fields(self) -> None:
        state = decode_state("0,a,b,c,d,e,f,M1,a,b,c,0,0")
        incomplete = decode_state("0,a,b,c,d,e,f,M1")

        self.assertIsNotNone(state)
        assert state is not None
        self.assertEqual(state.runtime_seconds, 0)
        self.assertEqual(state.energy_joules, 0)
        self.assertIsNotNone(incomplete)
        assert incomplete is not None
        self.assertIsNone(incomplete.runtime_seconds)
        self.assertIsNone(incomplete.energy_joules)


if __name__ == "__main__":
    unittest.main()
