"""Tests des conversions d'unités (fuelplanner.units). Unité interne : kg."""

import math
import unittest

from fuelplanner.calc import fuel_needed
from fuelplanner.units import (AVGAS_DENSITY_KG_PER_L, JETA1_DENSITY_KG_PER_L,
                               LITERS_PER_GAL_IMP, LITERS_PER_GAL_US, convert_from_kg,
                               convert_result, default_density, estimated_cost,
                               kg_to_liters, unit_suffix)


class TestConvertFromKg(unittest.TestCase):
    def test_kg_identity(self):
        self.assertEqual(convert_from_kg(42.5, "kg"), 42.5)

    def test_kg_ignores_density(self):
        self.assertEqual(convert_from_kg(42.5, "kg", density=0.5), 42.5)

    def test_liters_with_density(self):
        self.assertAlmostEqual(convert_from_kg(72.0, "L", density=0.72), 100.0)
        self.assertAlmostEqual(convert_from_kg(80.0, "L", density=0.80), 100.0)

    def test_gallons_us(self):
        self.assertAlmostEqual(convert_from_kg(LITERS_PER_GAL_US, "gal_us", density=1.0), 1.0, places=9)
        self.assertAlmostEqual(convert_from_kg(72.0, "gal_us", density=0.72), 100.0 / LITERS_PER_GAL_US)

    def test_gallons_imperiaux(self):
        self.assertAlmostEqual(convert_from_kg(LITERS_PER_GAL_IMP, "gal_imp", density=1.0), 1.0, places=9)

    def test_unknown_unit_raises(self):
        with self.assertRaises(ValueError):
            convert_from_kg(1.0, "xyz")

    def test_bad_density_raises(self):
        for bad in (0.0, -0.7, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                convert_from_kg(1.0, "L", density=bad)
            with self.assertRaises(ValueError):
                kg_to_liters(1.0, bad)

    def test_unit_suffix(self):
        self.assertEqual(unit_suffix("L"), "L")
        self.assertEqual(unit_suffix("kg"), "kg")
        self.assertEqual(unit_suffix("gal_us"), "gal US")
        self.assertEqual(unit_suffix("gal_imp"), "gal imp")
        with self.assertRaises(ValueError):
            unit_suffix("xyz")


class TestDefaultDensity(unittest.TestCase):
    def test_turbines_jet_a1(self):
        for cat in ("Liner", "liner", "Jet", "Helico", " Liner "):
            self.assertEqual(default_density(cat), JETA1_DENSITY_KG_PER_L)

    def test_pistons_avgas(self):
        for cat in ("Monomoteur", "Bimoteur", "", None):
            self.assertEqual(default_density(cat), AVGAS_DENSITY_KG_PER_L)


class TestConvertResult(unittest.TestCase):
    def setUp(self):
        # 100 NM x 0.2 kg/NM = 20 kg ; réserve 30 min x 30 kg/h = 15 kg ; total 35 kg
        self.res = fuel_needed(100.0, 0.2, 30.0, reserve_min=30.0)

    def test_kg_unchanged(self):
        out = convert_result(self.res, unit="kg")
        self.assertEqual(out["total"], 35.0)
        self.assertEqual(out["total_ceil"], 35)
        self.assertEqual(out["unit"], "kg")
        self.assertAlmostEqual(out["total_l"], round(35.0 / 0.72, 1))

    def test_liters(self):
        out = convert_result(self.res, unit="L", density=0.8)
        self.assertAlmostEqual(out["total"], 43.75, places=2)
        self.assertEqual(out["total_ceil"], 44)
        self.assertAlmostEqual(out["conso_per_nm"], 0.25, places=4)
        self.assertEqual(out["total_kg"], 35.0)  # kg toujours présents
        self.assertEqual(out["density_kg_per_l"], 0.8)

    def test_gal_us(self):
        out = convert_result(self.res, unit="gal_us", density=0.72)
        litres = 35.0 / 0.72
        self.assertAlmostEqual(out["total"], litres / LITERS_PER_GAL_US, places=2)
        self.assertEqual(out["total_ceil"], math.ceil(litres / LITERS_PER_GAL_US))
        self.assertAlmostEqual(out["conso_per_h"], 30.0 / 0.72 / LITERS_PER_GAL_US, places=2)

    def test_estimated_cost_uses_liters(self):
        out = convert_result(self.res, unit="kg", density=0.8)
        self.assertEqual(estimated_cost(out, 2.0), round(out["total_l"] * 2.0, 2))
        self.assertIsNone(estimated_cost(out, None))


if __name__ == "__main__":
    unittest.main()
