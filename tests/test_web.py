"""Tests du serveur web local (source démo, aucune réseau)."""

import http.client
import json
import threading
import unittest

from fuelplanner.web import build_server


class TestWebServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = build_server("127.0.0.1", 0,
                                  {"base_url": "https://skywings.ovh",
                                   "csv_path": None, "demo": True})
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def _get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("GET", path)
        r = conn.getresponse()
        body = r.read()
        conn.close()
        return r.status, body

    def test_index_served_with_logo(self):
        status, body = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn(b"/assets/logo.png", body)
        self.assertIn("Planificateur carburant".encode("utf-8"), body)

    def test_logo_png(self):
        status, body = self._get("/assets/logo.png")
        self.assertEqual(status, 200)
        self.assertTrue(body.startswith(b"\x89PNG"))

    def test_units_endpoint(self):
        status, body = self._get("/api/units")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual([u["code"] for u in data["units"]], ["L", "gal_imp", "gal_us", "kg"])
        self.assertEqual(data["default_unit"], "kg")
        self.assertEqual(data["densities_kg_per_l"], {"avgas": 0.72, "jeta1": 0.80})

    def test_fuel_stats_demo(self):
        status, body = self._get("/api/fuel_stats")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertIn("fleet_types", data)
        self.assertIn("global", data)

    def test_compute_kg_default(self):
        status, body = self._get("/api/compute?fleet=Cessna%20172%20SP&nm=100")
        self.assertEqual(status, 200)
        res = json.loads(body)
        self.assertEqual(res["unit"], "kg")
        self.assertEqual(res["unit_suffix"], "kg")
        self.assertAlmostEqual(res["total_kg"], 34.0, places=1)
        self.assertEqual(res["total_ceil"], 34)
        self.assertFalse(res["source_fallback_global"])
        self.assertAlmostEqual(res["cout_estime"], round(res["total_kg"] * 0.88, 2))

    def test_compute_liters_category_density(self):
        status, body = self._get("/api/compute?fleet=Cessna%20172%20SP&nm=100&unit=L")
        res = json.loads(body)
        self.assertEqual(res["density_kg_per_l"], 0.72)  # Monomoteur : Avgas
        self.assertAlmostEqual(res["total"], res["total_kg"] / 0.72, places=1)

    def test_compute_gal_us(self):
        status, body = self._get("/api/compute?fleet=Cessna%20172%20SP&nm=100&unit=gal_us")
        self.assertEqual(status, 200)
        res = json.loads(body)
        self.assertAlmostEqual(res["total"], res["total_kg"] / 0.72 / 3.785411784, places=1)
        self.assertEqual(res["unit_suffix"], "gal US")

    def test_compute_density_param(self):
        status, body = self._get("/api/compute?fleet=Cessna%20172%20SP&nm=100&unit=L&density=0,8")
        self.assertEqual(status, 200)
        res = json.loads(body)
        self.assertEqual(res["density_kg_per_l"], 0.8)
        self.assertAlmostEqual(res["total"], res["total_kg"] / 0.8, places=1)

    def test_compute_bad_values_400(self):
        for q in ("nm=inf", "nm=nan", "nm=100&reserve_min=-30", "nm=100&reserve_min=abc",
                  "nm=100&unit=L&density=0", "nm=100&unit=L&density=abc"):
            status, _ = self._get("/api/compute?fleet=Cessna%20172%20SP&" + q)
            self.assertEqual(status, 400, q)

    def test_page_has_no_innerhtml(self):
        """F-04 : le résultat est construit avec textContent (libellés non interprétés)."""
        _, body = self._get("/")
        self.assertNotIn(b"innerHTML", body)

    def test_compute_comma_decimal(self):
        status, body = self._get("/api/compute?fleet=Cessna%20172%20SP&nm=100,5&unit=L")
        self.assertEqual(status, 200)
        res = json.loads(body)
        self.assertAlmostEqual(res["distance_nm"], 100.5, places=1)

    def test_compute_fallback_global(self):
        status, body = self._get("/api/compute?fleet=Planeur%20ASK21&nm=50&unit=L")
        self.assertEqual(status, 200)
        res = json.loads(body)
        self.assertTrue(res["source_fallback_global"])

    def test_compute_bad_nm(self):
        status, _ = self._get("/api/compute?fleet=Cessna&nm=abc")
        self.assertEqual(status, 400)

    def test_compute_unknown_fleet(self):
        status, _ = self._get("/api/compute?fleet=Nope&nm=100")
        self.assertEqual(status, 404)

    def test_compute_bad_unit(self):
        status, _ = self._get("/api/compute?fleet=Cessna&nm=100&unit=xyz")
        self.assertEqual(status, 400)

    def test_unknown_route_404(self):
        status, _ = self._get("/nope")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
