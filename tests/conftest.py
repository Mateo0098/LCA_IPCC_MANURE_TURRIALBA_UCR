"""Fuentes históricas para pruebas de las matrices provisionales."""

import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def provisional_m1_m2_sources(tmp_path, monkeypatch):
    """Ejercita la matriz M1–M2 con su propia integración en una carpeta de prueba."""
    import inventory_data_provenance as provenance

    baseline = "afd6fe78057076e446ff9f9da2058c71fa244427"
    filenames = {
        "integration": "muestreos_integracion_interjornada_provisional.csv",
        "mass_transformation": "muestreos_transformacion_masa_interjornada.csv",
    }
    for key, filename in filenames.items():
        path = tmp_path / filename
        path.write_bytes(subprocess.check_output([
            "git", "-c", f"safe.directory={ROOT.as_posix()}",
            "show", f"{baseline}:processed/{filename}",
        ], cwd=ROOT))
        monkeypatch.setitem(provenance.ACTIVE_SOURCES, key, path)
    monkeypatch.setattr(provenance, "require_acv_promotion_ready", lambda: None)
