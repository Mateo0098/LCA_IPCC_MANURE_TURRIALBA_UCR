"""La corrida productiva acepta fuentes vigentes y rechaza productos híbridos."""

from __future__ import annotations

import csv
import shutil
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import acv_experimental_inputs as sources  # noqa: E402
import sampling_ingestion_config as config  # noqa: E402
import validate_acv_outputs as validator  # noqa: E402
import validate_ef31_operational_inventory as ef31  # noqa: E402


@pytest.fixture(scope="module")
def inputs():
    estimates, transformations = sources.require_acv_promotion_ready()
    chemistry, masses = validator.validate_promoted_inputs(estimates, transformations)
    ledger = {r["stage"][:2]: r for r in validator._rows(validator.P / "reactive_n_ledger.csv")}
    p = {r["parameter"]: float(r["value"])
         for r in validator._rows(validator.P / "reactive_n_ledger_parameters.csv")}
    return estimates, chemistry, masses, ledger, p


def test_current_scientific_pipeline_passes():
    validator.main()


def test_promotion_refuses_incomplete_origin(monkeypatch):
    monkeypatch.setattr(config, "SOURCES", [r for r in config.SOURCES if r["jornada"] != "M3"])
    with pytest.raises(ValueError, match="M3 no está completa"):
        sources.require_acv_promotion_ready()


def test_promotion_refuses_stale_normalization(monkeypatch, tmp_path):
    stale = tmp_path / sources.OBSERVATIONS_PATH.name
    with stale.open("w", encoding="utf-8", newline="") as stream:
        rows = validator._rows(sources.OBSERVATIONS_PATH)
        rows[0]["valor"] = "0"
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    monkeypatch.setattr(sources, "OBSERVATIONS_PATH", stale)
    with pytest.raises(ValueError, match="fuentes experimentales vigentes"):
        sources.require_acv_promotion_ready()


def test_promotion_refuses_incompatible_experimental_units(monkeypatch, tmp_path):
    incompatible = tmp_path / sources.OUTPUT.name
    with incompatible.open("w", encoding="utf-8", newline="") as stream:
        rows = validator._rows(sources.OUTPUT)
        rows[0]["unidad"] = "kg"
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    monkeypatch.setattr(sources, "OUTPUT", incompatible)
    with pytest.raises(ValueError, match="unidad.*incompatible"):
        sources.require_acv_promotion_ready()


@pytest.mark.parametrize(("stage", "column", "value"), [
    ("A4", "jornadas_n_ex", "M2"),
    ("A2", "transformacion_n_acv", "ninguna"),
])
def test_promotion_refuses_incompatible_active_parameters(inputs, stage, column, value):
    estimates, chemistry, _, _, _ = inputs
    edited = {**chemistry, stage: {**chemistry[stage], column: value}}
    with pytest.raises(ValueError, match=stage):
        validator.validate_promotion(estimates, edited)


@pytest.mark.parametrize(("stage", "field"), [
    ("A2", "n_total_in_kg"), ("A4", "tan_in_kg"), ("B2", "n2o_n_indirect_vol_kg"),
    ("B1", "mass_balance_residual_kg"),
])
def test_ledger_refuses_nonclosure_or_incompatible_transfer(inputs, stage, field):
    _, chemistry, masses, ledger, p = inputs
    changed = {**ledger, stage: {**ledger[stage], field: float(ledger[stage][field]) + 1.0}}
    with pytest.raises(ValueError, match=stage):
        validator.validate_nitrogen(changed, masses, chemistry, p)


def test_emissions_refuse_an_extra_route_and_incorrect_n_to_molecule_conversion(inputs):
    _, chemistry, masses, ledger, p = inputs
    emissions = validator.by_stage(
        validator._rows(validator.P / "ACV_resumen_emisiones.csv"), "Escenario", "Etapa")
    bad_no3 = {**emissions, "A1": {**emissions["A1"], "NO3_ec13": ledger["A1"]["n_leach_runoff_kg"]}}
    with pytest.raises(ValueError, match="A1 NO3_ec13"):
        validator.validate_emissions(bad_no3, ledger, masses, chemistry, p)
    extra_route = {**emissions, "A2": {**emissions["A2"], "N2O_ec14": "1.0"}}
    with pytest.raises(ValueError, match="A2.*rutas"):
        validator.validate_emissions(extra_route, ledger, masses, chemistry, p)


def test_impact_rejects_incompatible_normalization(monkeypatch, tmp_path):
    for name in ("ACV_resumen_emisiones.csv", "masa_total_escenario_etapa.csv",
                 "acv_factores_equivalencia.csv", "acv_inventario_recursos_operativos.csv"):
        shutil.copyfile(ef31.P / name, tmp_path / name)
    name = "acv_impacto_por_etapa_escenario.csv"
    rows = validator._rows(ef31.P / name)
    rows[0]["impacto_eutrofizacion_marina_kg_neq_por_kg_estiercol_fresco"] = "1"
    with (tmp_path / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    monkeypatch.setattr(ef31, "P", tmp_path)
    with pytest.raises(AssertionError, match="impacto_eutrofizacion_marina"):
        ef31.main()


def test_provisional_manuscript_refuses_current_acv():
    with pytest.raises(RuntimeError, match="plantilla.*incompatible"):
        sources.require_manuscript_inputs("PROVISIONAL M1–M2")
