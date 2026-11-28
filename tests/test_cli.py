"""Tests de la CLI en mode démo (aucun accès réseau)."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from fuelplanner import cli


class TestCliDemo(unittest.TestCase):
    def _run(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_list_demo(self):
        code, out, _ = self._run(["--demo", "--list"])
        self.assertEqual(code, 0)
        self.assertIn("Cessna 172 SP", out)
        self.assertIn("kg/NM", out)
        self.assertIn("Global", out)

    def test_calculate_demo(self):
        code, out, _ = self._run(["--demo", "--fleet", "Cessna 172 SP", "--nm", "100"])
        self.assertEqual(code, 0)
        self.assertIn("TOTAL À EMBARQUER", out)
        # 100 NM x 0.1911 kg/NM = 19.11 kg + 30 min x 29.75 kg/h = 14.875 kg -> 34.0 kg
        self.assertIn("34.00 kg", out)

    def test_calculate_json(self):
        code, out, _ = self._run(["--demo", "--fleet", "Cessna 172 SP", "--nm", "100", "--json"])
        self.assertEqual(code, 0)
        res = json.loads(out)
        self.assertAlmostEqual(res["trip_kg"], 19.1, places=1)
        self.assertAlmostEqual(res["reserve_kg"], 14.9, places=1)
        self.assertEqual(res["total_kg_ceil"], 34)
        self.assertFalse(res["source_fallback_global"])

    def test_fallback_global_when_fleet_has_no_data(self):
        code, out, _ = self._run(["--demo", "--fleet", "Planeur ASK21", "--nm", "50", "--json"])
        self.assertEqual(code, 0)
        res = json.loads(out)
        self.assertTrue(res["source_fallback_global"])
        self.assertAlmostEqual(res["conso_kg_per_nm"], 2.7867, places=4)

    def test_liters_use_category_density(self):
        code, out, _ = self._run(["--demo", "--fleet", "A320neo", "--nm", "100", "--unit", "L", "--json"])
        self.assertEqual(code, 0)
        res = json.loads(out)
        self.assertEqual(res["density_kg_per_l"], 0.80)  # Liner : Jet A1
        self.assertAlmostEqual(res["total"], res["total_kg"] / 0.80, places=0)

    def test_density_option_overrides(self):
        code, out, _ = self._run(["--demo", "--fleet", "A320neo", "--nm", "100", "--unit", "L",
                                  "--density", "0.5", "--json"])
        self.assertEqual(json.loads(out)["density_kg_per_l"], 0.5)

    def test_cost_from_liters(self):
        code, out, _ = self._run(["--demo", "--fleet", "Cessna 172 SP", "--nm", "100", "--json"])
        res = json.loads(out)
        self.assertAlmostEqual(res["cout_estime"], round(res["total_kg"] * 0.88, 2))
        self.assertAlmostEqual(res["total_l"], round(res["total_kg"] / 0.72, 1), places=1)

    def test_negative_reserve_and_inf_rejected(self):
        code, _, err = self._run(["--demo", "--fleet", "Cessna 172 SP", "--nm", "100", "--reserve-min", "-600"])
        self.assertEqual(code, 2)
        self.assertIn("réserve", err)
        code, _, err = self._run(["--demo", "--fleet", "Cessna 172 SP", "--nm", "inf"])
        self.assertEqual(code, 2)
        code, _, err = self._run(["--demo", "--fleet", "Cessna 172 SP", "--nm", "100", "--unit", "L",
                                  "--density", "nan"])
        self.assertEqual(code, 2)

    def test_unknown_fleet_fails(self):
        code, _, err = self._run(["--demo", "--fleet", "Xyz 999", "--nm", "100"])
        self.assertEqual(code, 2)
        self.assertIn("inconnu", err)

    def test_missing_args_fail(self):
        code, _, err = self._run(["--demo"])
        self.assertEqual(code, 2)
        self.assertIn("--fleet", err)

    def test_csv_mode(self):
        csv_path = "data/sample_flights.csv"
        code, out, _ = self._run(["--csv", csv_path, "--list"])
        self.assertEqual(code, 0)
        self.assertIn("Cessna 172 SP", out)
        self.assertIn("DC-3", out)


if __name__ == "__main__":
    unittest.main()
