"""Tests de non-régression de l'IHM tkinter (montée réelle de la fenêtre, source démo).

Skippés si pas d'affichage (CI headless) : tk.TclError -> skipTest.
"""

import unittest

try:
    import tkinter as tk
    from fuelplanner.gui import FuelPlannerApp
    from fuelplanner.sources import SampleSource
    TK_AVAILABLE = True
except Exception:
    TK_AVAILABLE = False


@unittest.skipUnless(TK_AVAILABLE, "tkinter indisponible")
class TestGuiUnits(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as e:
            self.skipTest(f"pas d'affichage : {e}")
        self.root.withdraw()
        self.app = FuelPlannerApp(self.root, {"base_url": "https://skywings.ovh",
                                              "csv_path": None, "demo": True})
        self.app._on_stats_loaded(SampleSource().fetch())
        self.root.update()

    def tearDown(self):
        self.root.destroy()

    def _calculate(self):
        self.app.fleet_combo.current(0)
        self.app.nm_var.set("100")
        self.app.reserve_var.set("30")
        self.app.on_calculate()
        self.root.update()
        return self.app.result.get("1.0", "end"), self.app.status_var.get()

    def test_calculate_default_unit_kg(self):
        """Régression : la combobox affichait un label, le calcul plantait ('Unité inconnue')."""
        content, status = self._calculate()
        self.assertIn("TOTAL", content)
        self.assertIn("34.00 kg", content)
        self.assertNotIn("inconnue", status)
        self.assertEqual(self.app.density_entry.winfo_manager(), "")  # pas de densité en kg

    def test_calculate_liters_shows_density_and_kg(self):
        self.app.unit_var.set("Litres (L)")  # label affiché dans la combobox
        self.app._on_unit_changed()
        self.root.update()
        self.assertEqual(self.app.density_entry.winfo_manager(), "grid")
        content, status = self._calculate()
        self.assertIn(" L ", content)
        self.assertIn("= 34.0 kg", content)  # équivalent kg en fin de ligne
        self.assertNotIn("inconnue", status)

    def test_density_follows_category(self):
        labels = list(self.app._fleet_by_label)
        liner = next(i for i, l in enumerate(labels) if "Liner" in l)
        self.app.fleet_combo.current(liner)
        self.app._on_fleet_changed()
        self.assertEqual(self.app.density_var.get(), "0.8")
        self.app.fleet_combo.current(0)
        self.app._on_fleet_changed()
        self.assertEqual(self.app.density_var.get(), "0.72")

    def test_calculate_gal_us(self):
        self.app.unit_var.set("Gallons US")
        self.app._on_unit_changed()
        self.root.update()
        content, _ = self._calculate()
        self.assertIn("gal US", content)
        self.assertIn("34.0 kg", content)

    def test_negative_reserve_status_not_crash(self):
        self.app.fleet_combo.current(0)
        self.app.nm_var.set("100")
        self.app.reserve_var.set("-60")
        self.app.on_calculate()
        self.assertIn("réserve", self.app.status_var.get().lower())

    def test_bad_nm_shows_status_error_not_crash(self):
        self.app.fleet_combo.current(0)
        self.app.nm_var.set("abc")
        self.app.on_calculate()
        self.root.update()
        self.assertIn("invalide", self.app.status_var.get())


if __name__ == "__main__":
    unittest.main()
