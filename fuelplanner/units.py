"""Unités d'affichage du carburant.

Interne : tout est en kilogrammes (kg), comme `fuel_depart`/`fuel_arrivee` du site
(SimAddon envoie des kg). Affichage : kg, litres (via la densité), gallons US,
gallons impériaux, car les avions des simulateurs imposent souvent leur unité.
"""

from __future__ import annotations

import math
from typing import Optional

# Densités approximatives (loisir : l'à-peu-près suffit, la densité reste modifiable).
AVGAS_DENSITY_KG_PER_L = 0.72   # Avgas 100LL : pistons
JETA1_DENSITY_KG_PER_L = 0.80   # Jet A1 : turbines
DEFAULT_DENSITY_KG_PER_L = AVGAS_DENSITY_KG_PER_L

# Catégories FLEET_TYPE.type supposées à turbine (donc Jet A1). Les autres : Avgas.
JETA1_CATEGORIES = {"liner", "jet", "helico", "hélico", "turboprop"}

LITERS_PER_GAL_US = 3.785411784
LITERS_PER_GAL_IMP = 4.54609

# litres par unité (None = unité de base, le kg, sans densité)
UNITS = {
    "kg":      {"label": "Kilogrammes (kg)",    "suffix": "kg",      "liters_per_unit": None},
    "L":       {"label": "Litres (L)",          "suffix": "L",       "liters_per_unit": 1.0},
    "gal_us":  {"label": "Gallons US",          "suffix": "gal US",  "liters_per_unit": LITERS_PER_GAL_US},
    "gal_imp": {"label": "Gallons impériaux",   "suffix": "gal imp", "liters_per_unit": LITERS_PER_GAL_IMP},
}
DEFAULT_UNIT = "kg"


def default_density(category: Optional[str]) -> float:
    """Densité par défaut selon la catégorie du fleet_type : Jet A1 pour les turbines, sinon Avgas."""
    if category and category.strip().lower() in JETA1_CATEGORIES:
        return JETA1_DENSITY_KG_PER_L
    return AVGAS_DENSITY_KG_PER_L


def _check_density(density: float) -> None:
    if not isinstance(density, (int, float)) or not math.isfinite(density) or density <= 0:
        raise ValueError("La densité (kg/L) doit être un nombre strictement positif.")


def kg_to_liters(value_kg: float, density: float = DEFAULT_DENSITY_KG_PER_L) -> float:
    _check_density(density)
    return value_kg / density


def convert_from_kg(value_kg: float, unit: str = DEFAULT_UNIT,
                    density: float = DEFAULT_DENSITY_KG_PER_L) -> float:
    """Convertit une quantité en kg vers l'unité d'affichage choisie."""
    u = UNITS.get(unit)
    if u is None:
        raise ValueError(f"Unité inconnue : {unit!r} (attendu : {sorted(UNITS)})")
    if u["liters_per_unit"] is None:
        return value_kg
    return kg_to_liters(value_kg, density) / u["liters_per_unit"]


def unit_suffix(unit: str) -> str:
    u = UNITS.get(unit)
    if u is None:
        raise ValueError(f"Unité inconnue : {unit!r}")
    return u["suffix"]


def convert_result(res: dict, unit: str = DEFAULT_UNIT,
                   density: float = DEFAULT_DENSITY_KG_PER_L) -> dict:
    """Enrichit un résultat fuel_needed() avec les valeurs dans l'unité choisie.

    Ajoute : unit, density_kg_per_l, trip, reserve, total, total_ceil, conso_per_nm,
    conso_per_h, et total_l (litres, pour information). Les champs *_kg restent.
    """
    _check_density(density)
    out = dict(res)
    out["unit"] = unit
    out["density_kg_per_l"] = density
    for src, dst in (("trip_kg", "trip"), ("reserve_kg", "reserve"), ("total_kg", "total")):
        out[dst] = round(convert_from_kg(res[src], unit, density), 2)
    out["total_ceil"] = int(math.ceil(convert_from_kg(res["total_kg"], unit, density)))
    out["total_l"] = round(kg_to_liters(res["total_kg"], density), 1)
    if res.get("conso_kg_per_nm"):
        out["conso_per_nm"] = round(convert_from_kg(res["conso_kg_per_nm"], unit, density), 4)
    if res.get("conso_kg_per_h"):
        out["conso_per_h"] = round(convert_from_kg(res["conso_kg_per_h"], unit, density), 2)
    return out


def estimated_cost(res: dict, prix_kg: Optional[float]) -> Optional[float]:
    """Coût estimé : kg embarqués x prix du kg du site (None si pas de prix).

    Le site calcule le coût carburant en kg x prix (M-12) : même formule ici.
    """
    if not prix_kg:
        return None
    return round(res["total_kg"] * prix_kg, 2)
