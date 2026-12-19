"""Calcula consumos operativos foreground desde parámetros canónicos."""

from __future__ import annotations

from math import isfinite
from pathlib import Path

import pandas as pd

from compute_acv_impact_equivalents import load_functional_reference
from imn_operational_factors import add_operational_emissions, load_imn_factors


ROOT = Path(__file__).resolve().parents[1]
PARAMETERS = ROOT / "processed" / "acv_parametros_operativos.csv"
MASSES = ROOT / "processed" / "masa_total_escenario_etapa.csv"
OUTPUT = ROOT / "processed" / "acv_inventario_recursos_operativos.csv"


def load_parameters() -> dict[str, float]:
    table = pd.read_csv(PARAMETERS)
    if table["parametro"].duplicated().any():
        raise ValueError("Hay parámetros operativos duplicados.")
    values = dict(zip(table["parametro"], pd.to_numeric(table["valor"], errors="raise")))
    required = {
        "model_year_days", "pump_mechanical_power_kw", "pump_motor_efficiency",
        "pump_wash_minutes", "pump_washes_per_day",
        "tractor_diesel_l_per_hour", "tractor_operation_minutes", "tractor_cycle_days",
    }
    missing = required - values.keys()
    if missing:
        raise ValueError(f"Faltan parámetros operativos: {sorted(missing)}")
    if any(not isfinite(values[name]) or values[name] <= 0 for name in required):
        raise ValueError("Todos los parámetros operativos deben ser positivos y finitos.")
    return values


def functional_reference() -> float:
    return load_functional_reference(MASSES)


def build_inventory(
    parameters: dict[str, float],
    reference_kg: float,
    *,
    washing_period: str = "Régimen publicado de mayo de 2022 a mayo de 2023",
) -> pd.DataFrame:
    days = parameters["model_year_days"]
    pump_input_kw = parameters["pump_mechanical_power_kw"] / parameters["pump_motor_efficiency"]
    washes_per_year = days * parameters["pump_washes_per_day"]
    # El tiempo de lavado aproxima el tiempo efectivo de funcionamiento de la bomba.
    pump_hours = washes_per_year * parameters["pump_wash_minutes"] / 60.0
    electricity = pump_input_kw * pump_hours

    operations_per_year = days / parameters["tractor_cycle_days"]
    tractor_hours = operations_per_year * parameters["tractor_operation_minutes"] / 60.0
    diesel = tractor_hours * parameters["tractor_diesel_l_per_hour"]

    washing = {
        "flujo": "Electricidad",
        "cantidad_anual": electricity,
        "unidad": "kWh/año",
        "procedencia": "Bombeo de agua pluvial para lavado",
        "referencia_funcional_estiercol_fresco_kg": reference_kg,
        "periodo_representativo": f"{washing_period}, anualizado a {days:g} días",
        "dataset_background_pendiente": "No",
    }
    application = {
        "flujo": "Diésel",
        "cantidad_anual": diesel,
        "unidad": "L/año",
        "procedencia": "Tractor y cañón durante la aplicación",
        "referencia_funcional_estiercol_fresco_kg": reference_kg,
        "periodo_representativo": f"Patrón operativo observado el 2026-08-25 y anualizado a {days:g} días",
        "dataset_background_pendiente": "No",
    }
    rows = [
        {"escenario": "A", "etapa": 3, **washing},
        {"escenario": "A", "etapa": 4, **application},
        {"escenario": "B", "etapa": 1, **washing},
        {"escenario": "B", "etapa": 2, **application},
    ]
    out = pd.DataFrame(rows)
    out["cantidad_por_unidad_funcional"] = out["cantidad_anual"] / reference_kg
    out["unidad_por_unidad_funcional"] = out["unidad"].str.replace("/año", "/kg de estiércol fresco", regex=False)
    return out


def validate(df: pd.DataFrame) -> None:
    by_stage = {(row.escenario, int(row.etapa), row.flujo): float(row.cantidad_anual)
                for row in df.itertuples()}
    expected = {("A", 3, "Electricidad"), ("B", 1, "Electricidad"), ("A", 4, "Diésel"), ("B", 2, "Diésel")}
    if by_stage.keys() != expected or len(by_stage) != len(df):
        raise ValueError("Se requiere un recurso de lavado y uno de aplicación por escenario.")
    if any(not isfinite(value) or value <= 0 for value in by_stage.values()):
        raise ValueError("Los consumos operativos deben ser positivos y finitos.")
    if (by_stage[("A", 3, "Electricidad")] != by_stage[("B", 1, "Electricidad")]
            or by_stage[("A", 4, "Diésel")] != by_stage[("B", 2, "Diésel")]):
        raise ValueError("Los dos escenarios deben conservar los mismos consumos operativos.")


def main() -> None:
    inventory = add_operational_emissions(
        build_inventory(load_parameters(), functional_reference()), load_imn_factors()
    )
    validate(inventory)
    inventory.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    print(f"Inventario operativo: {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
