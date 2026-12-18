"""Comprobaciones reutilizables para conclusiones y gráficos de una misma corrida."""

from __future__ import annotations

import csv
import math
import tempfile
from pathlib import Path

from PIL import Image

import generate_thesis_graphics as graphics_generator


ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tablas_tesis"
GRAPHICS = ROOT / "outputs" / "graficos_tesis"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def close(left: float, right: float) -> bool:
    return math.isclose(left, right, rel_tol=1e-12, abs_tol=1e-12)


IMPACT_COLUMNS = {
    "Cambio climático": ("impacto_calentamiento_global_kg_co2eq", "kg CO2-eq/año"),
    "Eutrofización terrestre": ("impacto_eutrofizacion_terrestre_mol_neq", "mol N-eq/año"),
    "Eutrofización marina": ("impacto_eutrofizacion_marina_kg_neq", "kg N-eq/año"),
}

STAGE_LABELS = {
    ("A", "1"): "A1: Precomposteo",
    ("A", "2"): "A2: Lombricompostaje",
    ("A", "3"): "A3: Almacenamiento de aguas verdes",
    ("A", "4"): "A4: Aplicación de aguas verdes en campos de pastoreo",
    ("B", "1"): "B1: Almacenamiento de purines",
    ("B", "2"): "B2: Aplicación de purines en campo de pastoreo",
}


def canonical_stage_dominants(
    table_path: Path = TABLES / "tabla_07_impactos_por_etapa.csv",
) -> dict[tuple[str, str], tuple[str, float]]:
    grouped: dict[tuple[str, str, str], float] = {}
    for row in read_rows(table_path):
        key = (row["escenario"], row["categoria_impacto"], row["etapa"])
        grouped[key] = grouped.get(key, 0.0) + float(row["resultado_equivalente"])
    result: dict[tuple[str, str], tuple[str, float]] = {}
    for scenario in ("A", "B"):
        for category in IMPACT_COLUMNS:
            values = {
                stage: value for (current_scenario, current_category, stage), value in grouped.items()
                if current_scenario == scenario and current_category == category
            }
            assert values and sum(values.values()) > 0.0
            maximum = max(values.values())
            winners = [stage for stage, value in values.items() if close(value, maximum)]
            assert len(winners) == 1, f"Dominancia ambigua para {scenario}, {category}: {winners}"
            stage = winners[0]
            result[(scenario, category)] = (
                STAGE_LABELS[(scenario, stage)],
                100.0 * maximum / sum(values.values()),
            )
    return result


def validate_c2_semantics(
    c2_text: str,
    table_path: Path = TABLES / "tabla_07_impactos_por_etapa.csv",
) -> None:
    lower = c2_text.lower()
    assert "eutrofización terrestre" in lower, "C2 omite eutrofización terrestre."
    assert "eutrofización marina" in lower, "C2 omite eutrofización marina."
    assert "nitrógeno potencialmente eutrofizante" not in lower, "C2 conserva la frase histórica."
    assert "para eutrofización," not in lower, "C2 presenta genéricamente una categoría específica."
    markers = {
        "Cambio climático": "En calentamiento global,",
        "Eutrofización terrestre": "En eutrofización terrestre,",
        "Eutrofización marina": "En eutrofización marina,",
    }
    positions = {category: c2_text.find(marker) for category, marker in markers.items()}
    assert all(position >= 0 for position in positions.values()), "C2 no separa las tres categorías."
    ordered = sorted(positions.items(), key=lambda item: item[1])
    segments: dict[str, str] = {}
    for index, (category, start) in enumerate(ordered):
        end = ordered[index + 1][1] if index + 1 < len(ordered) else len(c2_text)
        segments[category] = c2_text[start:end]
    dominants = canonical_stage_dominants(table_path)
    for category, segment in segments.items():
        for scenario in ("A", "B"):
            stage, percentage = dominants[(scenario, category)]
            visible_percentage = f"{percentage:.1f}".replace(".", ",").rstrip("0").rstrip(",")
            expected = f"{stage} aportó {visible_percentage} % del total del Escenario {scenario}"
            assert expected in segment, f"Dominancia incorrecta en C2 para {scenario}, {category}: {expected}"


HISTORICAL_GRAPH_STEMS = {
    "fig_11_impactos_calentamiento_global_etapa",
    "fig_12_impactos_eutrofizacion_etapa",
    "fig_13_comparacion_total_calentamiento_global",
    "fig_14_comparacion_total_eutrofizacion",
    "fig_15_comparacion_diferencia_porcentual",
}


def graph_files(directory: Path) -> set[str]:
    return {
        path.name for pattern in ("fig_*.png", "fig_*.svg")
        for path in directory.glob(pattern)
    }


def compare_graphics_snapshot(actual_dir: Path, expected_dir: Path) -> None:
    actual = graph_files(actual_dir)
    expected = graph_files(expected_dir)
    historical = {
        name for name in actual
        if Path(name).stem in HISTORICAL_GRAPH_STEMS
    }
    assert not historical, f"Persisten gráficos históricos prohibidos: {sorted(historical)}"
    assert actual == expected, (
        f"Conjunto gráfico distinto del generado; faltan={sorted(expected - actual)}, "
        f"sobran={sorted(actual - expected)}"
    )
    for name in sorted(expected):
        actual_path = actual_dir / name
        expected_path = expected_dir / name
        if actual_path.suffix.lower() == ".png":
            with Image.open(actual_path) as actual_image, Image.open(expected_path) as expected_image:
                assert actual_image.size == expected_image.size, f"Dimensiones PNG distintas: {name}"
                assert actual_image.mode == expected_image.mode, f"Modo de color PNG distinto: {name}"
                assert actual_image.tobytes() == expected_image.tobytes(), f"Píxeles PNG distintos: {name}"
        else:
            assert actual_path.read_bytes() == expected_path.read_bytes(), f"SVG distinto: {name}"
    assert (actual_dir / "README_GRAFICOS.md").read_bytes() == (
        expected_dir / "README_GRAFICOS.md"
    ).read_bytes(), "El manifiesto gráfico no corresponde a la regeneración canónica."


def validate_graph_sources_and_freshness(graphics_dir: Path = GRAPHICS) -> None:
    source = (ROOT / "scripts" / "generate_thesis_graphics.py").read_text(encoding="utf-8")
    assert 'TABLE_DIR = BASE_DIR / "outputs" / "tablas_tesis"' in source
    assert "processed/" not in source and "CIA_samples" not in source
    with tempfile.TemporaryDirectory(prefix="tfg_graphics_validation_") as folder:
        regenerated = Path(folder)
        graphics_generator.main(output_dir=regenerated, table_dir=TABLES)
        compare_graphics_snapshot(graphics_dir, regenerated)
    graphics = sorted(graphics_dir.glob("fig_*.png")) + sorted(graphics_dir.glob("fig_*.svg"))
    assert len(graphics) == 34
    manifest = (graphics_dir / "README_GRAFICOS.md").read_text(encoding="utf-8")
    assert all(path.name in manifest for path in graphics)
    for table in ("tabla_07_impactos_por_etapa.csv", "tabla_08_impactos_totales_por_escenario.csv", "tabla_09_comparacion_escenarios.csv"):
        assert table in manifest

    samples = graphics_generator.read_table("muestras")
    for variables in (["Humedad", "Materia seca"], ["Solidos volatiles", "Cenizas"]):
        series = graphics_generator.characterization_series(samples, variables)
        assert set(series["variable"]) == set(variables)
        assert series["valor"].notna().all() and not series.empty
