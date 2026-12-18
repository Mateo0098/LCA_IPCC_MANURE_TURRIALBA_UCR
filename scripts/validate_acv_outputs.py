"""Validación transversal de la corrida canónica del ACV, sin generar productos."""

from __future__ import annotations

import math

from acv_experimental_inputs import require_acv_promotion_ready
from acv_factores_manejo_estiercol import obtener_factores_manejo_ipcc
from generate_acv_parametros_escenario_etapa import STAGE_MATERIALS
from sampling_integration_rules import INTEGRATION_FILENAME
from validate_ef31_operational_inventory import P, ROOT, main as validate_ef31
from validate_sampling_integration import _rows
import generate_a2_jjagwe_benchmark as benchmark


STAGES = {f"{s}{i}": material for s, i, _, material in STAGE_MATERIALS}
TRANSFERS = {"A2": "A1", "A4": "A3", "B2": "B1"}
MANAGEMENT = {"A1", "A2", "A3", "B1"}


def checked(actual, expected, subject, *, precision=1e-10):
    if not math.isclose(float(actual), expected, rel_tol=1e-12, abs_tol=precision):
        raise ValueError(f"{subject}: observado {actual}, esperado {expected}")


def by_stage(rows, scenario="escenario", stage="etapa"):
    result = {row[scenario] + row[stage]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Etapa duplicada")
    return result


def require_stages(rows, label):
    if rows.keys() != STAGES.keys():
        raise ValueError(f"{label}: se requieren exactamente las seis etapas A1–B2")


def validate_promotion(estimates, chemistry):
    require_stages(chemistry, "Parámetros")
    integrated = {(row["material"], row["variable"]): row for row in estimates}
    for stage, material in STAGES.items():
        active = chemistry[stage]
        if active["material_integrado"] != material or active["fuente_integracion"] != INTEGRATION_FILENAME:
            raise ValueError(f"{stage}: material o procedencia experimental incompatible")
        expected_conversion = (
            "multiplicar_por_fraccion_materia_seca_gravimetrica_TFG_105C" if stage == "A2" else "ninguna"
        )
        if active["transformacion_n_acv"] != expected_conversion:
            raise ValueError(f"{stage}: conversión de la base de N incompatible")
        if stage == "A2" and active["base_analitica_n_ex"] != "material preparado/seco por CIA a 80 °C durante 48 h":
            raise ValueError("A2: base analítica Dumas incompatible")
        for variable, value_field, suffix in (
            ("N total", "n_ex_pct", "n_ex"), ("materia seca", "materia_seca_pct", "materia_seca"),
            ("sólidos volátiles", "vs_t_pct", "vs_t"),
        ):
            row = integrated.get((material, variable))
            actual = (active[value_field], active[f"jornadas_{suffix}"], active[f"estado_integracion_{suffix}"])
            expected = (
                (row["valor_integrado"], row["jornadas_elegibles"], "final") if row else ("", "", "")
            )
            if actual != expected:
                raise ValueError(f"{stage}: {variable} no corresponde a la integración vigente")


def validate_masses(masses, factor, operation):
    require_stages(masses, "Masas")
    rate = operation["fraccion_generacion_diaria"]
    time_fraction = operation["permanencia_sala"] / operation["horas_dia"]
    removed = operation["estiercol_recolectado_anual"]
    collected_fraction = operation["estiercol_recolectado_animal"] / (
        operation["peso_vivo_promedio"] * rate * time_fraction
    )
    deposited = removed / collected_fraction
    remainder = deposited - removed
    water = operation["agua_lavado_diaria"] * operation["dias_ano"]
    expected = {"A1": (removed, 0), "A2": (removed * factor, 0),
                "A3": (remainder, 0), "A4": (remainder, water),
                "B1": (deposited, 0), "B2": (deposited, water)}
    for stage, (solid, liquid) in expected.items():
        row = masses[stage]
        for key, value in {
            "boniga_kg": solid, "agua_l": liquid, "masa_total_kg_eq": solid + liquid,
            "estiercol_recolectado_anual_kg": removed,
            "estiercol_total_depositado_anual_kg": deposited,
            "estiercol_remanente_anual_kg": remainder,
            "fraccion_recolectada": collected_fraction,
            "fraccion_remanente": 1 - collected_fraction,
            "flujo_referencia_anual_kg": deposited,
        }.items():
            checked(row[key], value, f"{stage} {key}", precision=5.1e-7)
        checked(row["factor_restante_a2"], factor, f"{stage} factor")
    return float(masses["A1"]["flujo_referencia_anual_kg"])


def validate_nitrogen(ledger, masses, chemistry, p):
    require_stages(ledger, "Ledger de N")
    if p["fresh_manure_tan_fraction"] != 0.60:
        raise ValueError("Fracción TAN inicial distinta de la aprobada")
    for stage in STAGES:
        row = ledger[stage]
        amounts = {key: float(value) for key, value in row.items() if key.endswith("_kg") and value}
        if any(not math.isfinite(value) or (key != "mass_balance_residual_kg" and value < 0)
               for key, value in amounts.items()):
            raise ValueError(f"{stage}: masa de N no finita o pool negativo")
        nh3, nox, n2, direct, drainage, leach = (
            amounts[key] for key in ("nh3_n_kg", "nox_n_kg", "n2_n_kg", "n2o_n_direct_kg",
                                     "n_water_loss_kg", "n_leach_runoff_kg")
        )
        if stage in TRANSFERS:
            upper = ledger[TRANSFERS[stage]]
            n, tan = (float(upper["n_total_out_kg"]), float(upper["tan_out_kg"]))
        else:
            n = float(masses[stage]["boniga_kg"]) * float(chemistry[stage]["n_ex_pct"]) / 100
            tan = 0.60 * n
        checked(row["n_total_in_kg"], n, f"{stage} entrada N")
        checked(row["tan_in_kg"], tan, f"{stage} entrada TAN")
        available = tan
        if stage in {"A3", "B1"}:
            available += (n - tan) * p["emep_slurry_mineralisation_fraction"]
        if stage in MANAGEMENT:
            family = "slurry" if stage in {"A3", "B1"} else "solid"
            expected_nh3 = (
                float(masses[stage]["boniga_kg"]) * p["komakech_nh3_factor"] * 1e-6 * 14 / 17
                if stage == "A2" else available * p[f"emep_{family}_nh3_n_fraction_tan"]
            )
            ef3 = p[f"{stage.lower()}_ef3"] if stage in {"A1", "A2"} else p["slurry_ef3"]
            checked(nh3, expected_nh3, f"{stage} NH₃–N")
            checked(nox, available * p[f"emep_{family}_no_n_fraction_tan"], f"{stage} NO–N")
            checked(n2, available * p[f"emep_{family}_n2_n_fraction_tan"], f"{stage} N₂–N")
            checked(drainage, n * p["a1_frac_leach_ms"] if stage == "A1" else 0, f"{stage} drenaje")
            checked(direct, n * ef3, f"{stage} N₂O–N directo")
            checked(leach, drainage * p["soil_frac_leach"], f"{stage} N hídrico")
            n_out = n - nh3 - nox - n2 - direct - drainage
            tan_out = available - nh3 - nox - n2
            checked(row["n_total_out_kg"], n_out, f"{stage} cierre N")
            ceiling = n_out
        else:
            checked(nh3, tan * p["emep_application_nh3_n_fraction_tan"], f"{stage} NH₃–N")
            checked(nox, n * p["emep_soil_no2_fraction_n_applied"] * 14 / 46, f"{stage} NOx–N")
            checked(direct, n * p["soil_ef1"], f"{stage} N₂O–N directo")
            checked(leach, n * p["soil_frac_leach"], f"{stage} N lixiviado")
            checked(n2 + drainage, 0, f"{stage} N₂ y drenaje de almacenamiento")
            ceiling = n - nh3
            tan_out = tan - nh3
            checked(row["n_returned_emep_kg"], ceiling, f"{stage} N retornado EMEP")
            checked(row["soil_n_remaining_after_direct_losses_kg"], ceiling - nox - direct - leach,
                    f"{stage} cierre N contable del suelo")
        if tan_out < -1e-10 or tan_out > ceiling + 1e-10 or ceiling > n + 1e-10:
            raise ValueError(f"{stage}: TAN disponible incompatible con el N total")
        checked(row["tan_out_kg"], tan_out, f"{stage} cierre TAN")
        checked(row["mass_balance_residual_kg"], 0, f"{stage} residuo")
        checked(row["n2o_n_indirect_vol_kg"], (nh3 + nox) * p["ef4_ipcc"], f"{stage} EF4")
        checked(row["n2o_n_indirect_leach_kg"], leach * p["ef5_ipcc"], f"{stage} EF5")
        checked(row["no3_kg"], leach * 62 / 14, f"{stage} nitrato")


def validate_emissions(emissions, ledger, masses, chemistry, p):
    require_stages(emissions, "Emisiones")
    for stage, row in emissions.items():
        checked(row["masa_total_kg_eq"], float(masses[stage]["masa_total_kg_eq"]), f"{stage} masa")
        n = ledger[stage]
        expected = {"NOx_as_NO2": float(n["nox_n_kg"]) * 46 / 14}
        ammonia = float(n["nh3_n_kg"]) * 17 / 14
        nitrate = float(n["no3_kg"])
        n2o = [float(n[key]) * 44 / 28 for key in (
            "n2o_n_direct_kg", "n2o_n_indirect_vol_kg", "n2o_n_indirect_leach_kg",
        )]
        if stage in MANAGEMENT:
            a = chemistry[stage]
            mcf = float(obtener_factores_manejo_ipcc(stage[0], int(stage[1]))["MCF"])
            ch4 = (float(masses[stage]["boniga_kg"]) * float(a["materia_seca_pct"]) / 100
                   * float(a["vs_t_pct"]) / 100 * p["dairy_b0_m3_ch4_per_kg_vs"]
                   * p["ch4_density_kg_per_m3"] * p["awms_assigned_stream_fraction"] * mcf / 100)
            expected.update(zip(("CH4_ec1", "NH3_ec12", "NO3_ec13", "N2O_ec2", "N2O_ec5", "N2O_ec6"),
                                (ch4, ammonia, nitrate, *n2o), strict=True))
        else:
            expected.update(zip(("NH3_ec20", "NO3_ec21", "N2O_ec14", "N2O_ec16", "N2O_ec18"),
                                (ammonia, nitrate, *n2o), strict=True))
        actual = {key: value for key, value in row.items()
                  if key not in {"Escenario", "Etapa", "masa_total_kg_eq"} and value.lower() != "nan"}
        if actual.keys() != expected.keys():
            raise ValueError(f"{stage}: especies o rutas de emisión incompatibles")
        for key, value in expected.items():
            checked(actual[key], value, f"{stage} {key}")


def validate_benchmark(chemistry, masses, emissions):
    rows = _rows(benchmark.OUTPUT)
    expected = benchmark.build_rows()
    if len(rows) != len(expected):
        raise ValueError("Contraste Jjagwe incompleto")
    for row, reference in zip(rows, expected, strict=True):
        for key, value in reference.items():
            if isinstance(value, str):
                if row[key] != value:
                    raise ValueError(f"Contraste Jjagwe incompatible: {key}")
            else:
                checked(row[key], value, f"Contraste Jjagwe {key}")
    a2 = chemistry["A2"]
    dry_mass = float(masses["A2"]["boniga_kg"]) * float(a2["materia_seca_pct"]) / 100
    nitrogen = dry_mass * float(a2["n_ex_pct"]) / 100
    ratio = float(emissions["A2"]["N2O_ec2"]) * 28 / 44 / nitrogen
    checked(rows[2]["valor_ipcc"], ratio, "A2 contraste Dumas en base húmeda")


def validate_promoted_inputs(estimates, transformations):
    chemistry = by_stage(_rows(P / "acv_parametros_escenario_etapa.csv"))
    masses = by_stage(_rows(P / "masa_total_escenario_etapa.csv"))
    operational_source = ROOT / "Academic_documents/references/parametros_operativos_sanchez_2026.csv"
    operation = {row["parametro"]: float(row["valor"]) for row in _rows(operational_source)}
    factor = next(float(row["mass_ratio_integrado"]) for row in transformations if row["tipo_fila"] == "integracion")
    validate_promotion(estimates, chemistry)
    validate_masses(masses, factor, operation)
    return chemistry, masses


def main():
    chemistry, masses = validate_promoted_inputs(*require_acv_promotion_ready())
    ledger_rows = _rows(P / "reactive_n_ledger.csv")
    ledger = {row["stage"][:2]: row for row in ledger_rows}
    if len(ledger_rows) != len(ledger):
        raise ValueError("Etapa duplicada en el ledger")
    emissions = by_stage(_rows(P / "ACV_resumen_emisiones.csv"), "Escenario", "Etapa")
    p = {row["parameter"]: float(row["value"]) for row in _rows(P / "reactive_n_ledger_parameters.csv")}
    validate_nitrogen(ledger, masses, chemistry, p)
    validate_emissions(emissions, ledger, masses, chemistry, p)
    validate_benchmark(chemistry, masses, emissions)
    validate_ef31()
    print("VALIDACIÓN TRANSVERSAL DEL ACV: PASS (promoción M3, masas, N/TAN, emisiones, impactos y foreground)")


if __name__ == "__main__":
    main()
