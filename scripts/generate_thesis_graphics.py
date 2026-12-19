from __future__ import annotations

from pathlib import Path
from textwrap import fill

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

from academic_text_utils import clean_academic_label
from scientific_numeric_presentation import axis_tick


BASE_DIR = Path(__file__).resolve().parents[1]
TABLE_DIR = BASE_DIR / "outputs" / "tablas_tesis"
OUT_DIR = BASE_DIR / "outputs" / "graficos_tesis"

TABLES = {
    "muestras": "tabla_02_caracterizacion_muestras.csv",
    "campanas": "tabla_12_caracterizacion_por_campana.csv",
    "flujos": "tabla_03_flujos_icv.csv",
    "emisiones": "tabla_06_emisiones_por_etapa.csv",
    "impactos_etapa": "tabla_07_impactos_por_etapa.csv",
    "impactos_totales": "tabla_08_impactos_totales_por_escenario.csv",
    "comparacion": "tabla_09_comparacion_escenarios.csv",
}

STYLES = {
    "A": {"color": "#126e64", "hatch": ""},
    "B": {"color": "#d49671", "hatch": "///"},
}

STYLE_SEQUENCE = [
    {"color": "#404040", "hatch": ""},
    {"color": "#bdbdbd", "hatch": "///"},
    {"color": "#f0f0f0", "hatch": "..."},
    {"color": "#808080", "hatch": "\\\\\\"},
    {"color": "#d9d9d9", "hatch": "xxx"},
]

STAGE_FIGURES = (
    "fig_04_flujos_masa_equivalente_total",
    "fig_05_flujos_distribucion_componentes",
    "fig_06_emisiones_ch4",
    "fig_07_emisiones_n2o",
    "fig_08_emisiones_nh3",
    "fig_09_emisiones_no3",
    "fig_10_emisiones_co2",
    "fig_11_impactos_cambio_climatico_etapa",
    "fig_12_impactos_eutrofizacion_terrestre_etapa",
    "fig_13_impactos_eutrofizacion_marina_etapa",
    "fig_18_emisiones_nox",
)


def read_table(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLE_DIR / TABLES[name], float_precision="round_trip")


def style_for(value: object, index: int = 0) -> dict[str, str]:
    return STYLES.get(str(value), STYLE_SEQUENCE[index % len(STYLE_SEQUENCE)])


def clean_label(value: object, width: int = 24) -> str:
    text = clean_academic_label(value)
    wrapped_lines = []
    for line in text.splitlines() or [""]:
        line = line.strip()
        if not line:
            wrapped_lines.append("")
        else:
            wrapped_lines.append(fill(line, width=width, break_long_words=False))
    return "\n".join(wrapped_lines)


def stage_axis_label(row: pd.Series) -> str:
    """Devuelve la clave editorial breve para ejes que representan etapas."""
    return f"{row['escenario']}{int(row['etapa'])}"


def formatted_labels(values, width: int) -> list[str]:
    return [clean_label(value, width=width) for value in values]


def label_line_count(label: str) -> int:
    return max(1, len(str(label).splitlines()))


def figure_size_for_labels(
    labels: list[str],
    base_width: float,
    base_height: float,
    per_label_width: float = 1.45,
) -> tuple[float, float]:
    max_lines = max((label_line_count(label) for label in labels), default=1)
    width = max(base_width, per_label_width * max(len(labels), 1))
    height = base_height + max(0, max_lines - 2) * 0.28
    return width, height


def apply_x_tick_labels(ax: plt.Axes, labels: list[str], rotation: float = 0) -> None:
    max_lines = max((label_line_count(label) for label in labels), default=1)
    fontsize = 8 if max_lines <= 3 else 7
    ax.set_xticklabels(labels, rotation=rotation, ha="center", fontsize=fontsize)
    ax.tick_params(axis="x", pad=6)


def tick_labels_overlap(fig: plt.Figure, ax: plt.Axes) -> bool:
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    labels = [label for label in ax.get_xticklabels() if label.get_visible() and label.get_text()]
    boxes = [label.get_window_extent(renderer=renderer).expanded(1.03, 1.0) for label in labels]
    return any(left.overlaps(right) for left, right in zip(boxes, boxes[1:]))


def resolve_x_tick_overlaps(fig: plt.Figure) -> None:
    for _ in range(3):
        fig.canvas.draw()
        overlapping_axes = [ax for ax in fig.axes if tick_labels_overlap(fig, ax)]
        if not overlapping_axes:
            return
        width, height = fig.get_size_inches()
        fig.set_size_inches(width * 1.12, height + 0.25, forward=True)
        for ax in overlapping_axes:
            for label in ax.get_xticklabels():
                label.set_rotation(25)
                label.set_ha("right")
                label.set_fontsize(7)
    fig.canvas.draw()


def finish_figure(fig: plt.Figure, filename: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for axis in fig.axes:
        axis.yaxis.set_major_formatter(FuncFormatter(lambda value, _position: axis_tick(value)))
    fig.tight_layout()
    resolve_x_tick_overlaps(fig)
    fig.tight_layout()
    png_path = OUT_DIR / f"{filename}.png"
    svg_path = OUT_DIR / f"{filename}.svg"
    fig.savefig(png_path, bbox_inches="tight", dpi=300)
    fig.savefig(svg_path, bbox_inches="tight", dpi=300, metadata={"Date": None})
    svg_text = svg_path.read_text(encoding="utf-8")
    svg_path.write_text(
        "\n".join(line.rstrip() for line in svg_text.splitlines()) + "\n",
        encoding="utf-8",
    )
    plt.close(fig)


def grouped_bar(
    df: pd.DataFrame,
    x_col: str,
    group_col: str,
    value_col: str,
    ylabel: str,
    filename: str,
    x_width: int = 24,
    group_label_prefix: str | None = None,
) -> None:
    pivot = (
        df.pivot_table(index=x_col, columns=group_col, values=value_col, aggfunc="sum")
        .fillna(0)
        .sort_index()
    )
    x_labels = formatted_labels(pivot.index, x_width)
    fig, ax = plt.subplots(figsize=figure_size_for_labels(x_labels, base_width=7, base_height=4.9))
    x = np.arange(len(pivot.index))
    groups = list(pivot.columns)
    width = min(0.8 / max(len(groups), 1), 0.36)
    offsets = (np.arange(len(groups)) - (len(groups) - 1) / 2) * width

    for i, (offset, group) in enumerate(zip(offsets, groups)):
        style = style_for(group, i)
        legend_label = clean_academic_label(
            f"{group_label_prefix} {group}" if group_label_prefix else group
        )
        ax.bar(
            x + offset,
            pivot[group].values,
            width=width,
            label=legend_label,
            color=style["color"],
            edgecolor="black",
            linewidth=0.6,
            hatch=style["hatch"],
        )

    ax.set_ylabel(clean_academic_label(ylabel))
    ax.set_xticks(x)
    apply_x_tick_labels(ax, x_labels)
    ax.legend(frameon=False)
    ax.grid(axis="y", color="#d9d9d9", linewidth=0.7)
    ax.set_axisbelow(True)
    finish_figure(fig, filename)


def simple_bar(
    df: pd.DataFrame,
    x_col: str,
    value_col: str,
    ylabel: str,
    filename: str,
    color_col: str | None = None,
    x_width: int = 24,
    figsize: tuple[float, float] | None = None,
    bottom_margin: float | None = None,
) -> None:
    x_labels = formatted_labels(df[x_col], x_width)
    fig_size = figsize or figure_size_for_labels(x_labels, base_width=6.5, base_height=4.7)
    fig, ax = plt.subplots(figsize=fig_size)
    x = np.arange(len(df))
    if color_col:
        styles = [style_for(v, i) for i, v in enumerate(df[color_col])]
    else:
        styles = [style_for(v, i) for i, v in enumerate(df[x_col])]
    colors = [style["color"] for style in styles]
    hatches = [style["hatch"] for style in styles]

    bars = ax.bar(x, df[value_col], color=colors, edgecolor="black", linewidth=0.6)
    for bar, hatch in zip(bars, hatches):
        bar.set_hatch(hatch)

    ax.set_ylabel(clean_academic_label(ylabel))
    ax.set_xticks(x)
    apply_x_tick_labels(ax, x_labels)
    ax.grid(axis="y", color="#d9d9d9", linewidth=0.7)
    ax.set_axisbelow(True)
    if bottom_margin is not None:
        fig.subplots_adjust(bottom=bottom_margin)
    finish_figure(fig, filename)


def characterization_series(df: pd.DataFrame, variables: list[str]) -> pd.DataFrame:
    """Selecciona y valida los valores numéricos que alimentan una figura de caracterización."""
    subset = df[df["variable"].isin(variables)].copy()
    subset["valor"] = pd.to_numeric(subset["valor"], errors="coerce")
    subset = subset.dropna(subset=["valor"])
    missing = [variable for variable in variables if subset[subset["variable"] == variable].empty]
    if missing:
        raise ValueError(f"Series de caracterización vacías en tabla_02: {missing}")
    if subset.empty:
        raise ValueError("No existen datos numéricos para la figura de caracterización")
    return subset


def plot_sample_characterization(readme: list[dict[str, str]]) -> None:
    df = read_table("muestras")

    specs = [
        (
            ["Humedad", "Materia seca"],
            "Proporción de la masa húmeda (%)",
            "fig_01_caracterizacion_humedad_materia_seca",
            "Compara humedad y materia seca promedio por tipo de muestra.",
        ),
        (
            ["Sólidos volátiles", "Cenizas"],
            "Proporción de la masa seca (%)",
            "fig_02_caracterizacion_solidos_volatiles_cenizas",
            "Compara sólidos volátiles y cenizas por tipo de muestra.",
        ),
    ]

    for variables, ylabel, filename, description in specs:
        subset = characterization_series(df, variables)
        grouped_bar(
            subset,
            x_col="tipo_muestra",
            group_col="variable",
            value_col="valor",
            ylabel=ylabel,
            filename=filename,
            x_width=18,
        )
        readme.append(
            {
                "archivo": filename,
                "tabla": TABLES["muestras"],
                "muestra": description,
                "seccion": "Resultados: caracterización fisicoquímica de muestras",
                "apendice": "Apéndice de caracterización de muestras",
            }
        )

    campaigns = read_table("campanas")
    nitrogen = campaigns[campaigns["Determinación"].eq("Nitrógeno total")]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.35))
    for ax, (material, label) in zip(axes, (
        ("Estiércol fresco", "Estiércol fresco\nN Kjeldahl (% m/m húmeda)"),
        ("Estiércol precompostado", "Estiércol precompostado\nN Dumas (% m/m acondicionada)"),
    ), strict=True):
        values = nitrogen[nitrogen["Material"].eq(material)].sort_values("Campaña")
        mean = df.loc[df["tipo_muestra"].eq(material) & df["variable"].eq("Nitrógeno total"), "valor"].item()
        ax.scatter(values["Campaña"], values["Media de campaña"], color="#252525", label="Media de campaña")
        ax.axhline(mean, linestyle="--", color="#666666", label="Media entre campañas")
        ax.set(xlabel="Campaña", ylabel=label)
        ax.set_ylim(0, 1.15 * values["Media de campaña"].max())
        ax.grid(axis="y", color="#d9d9d9", linewidth=0.7)
        ax.set_axisbelow(True)
    axes[0].legend(frameon=False, loc="upper left")
    filename = "fig_03_caracterizacion_nitrogeno_total"
    finish_figure(fig, filename)
    readme.append({
        "archivo": filename,
        "tabla": (TABLES["muestras"], TABLES["campanas"]),
        "muestra": "N total de sólidos por campaña y media equiponderada. Los paneles tienen bases analíticas y escalas propias. El N de líquidos se presenta en tablas a la precisión de reporte.",
        "seccion": "Resultados: variabilidad experimental de sólidos",
        "apendice": "Caracterización por campaña",
    })


def plot_inventory_flows(readme: list[dict[str, str]]) -> None:
    df = read_table("flujos")
    mass = df[df["flujo"] == "Masa equivalente total"].copy()
    mass["etiqueta_etapa"] = mass.apply(stage_axis_label, axis=1)
    simple_bar(
        mass.sort_values(["escenario", "etapa"]),
        x_col="etiqueta_etapa",
        value_col="valor",
        ylabel="Masa equivalente total (kg eq/año)",
        filename="fig_04_flujos_masa_equivalente_total",
        color_col="escenario",
        x_width=30,
        figsize=(7.2, 3.6),
    )
    readme.append(
        {
            "archivo": "fig_04_flujos_masa_equivalente_total",
            "tabla": TABLES["flujos"],
            "muestra": "Masa equivalente total para cada etapa y escenario.",
            "seccion": "Resultados: inventario de ciclo de vida",
            "apendice": "Apéndice de flujos del inventario",
        }
    )

    fig, axes = plt.subplots(2, 1, figsize=(7.2, 5.4), sharex=True)
    for ax, (unit, label) in zip(axes, (("kg/año", "Componente de estiércol\n(kg/año)"),
                                       ("L/año", "Agua de lavado\n(L/año)")), strict=True):
        subset = df[df["unidad"].eq(unit)].sort_values(["escenario", "etapa"])
        x = np.arange(len(subset))
        for position, row in zip(x, subset.itertuples(), strict=True):
            style = style_for(row.escenario)
            ax.bar(position, row.valor, color=style["color"], hatch=style["hatch"],
                   edgecolor="black", linewidth=0.6)
        ax.set_ylabel(label)
        ax.set_xticks(x)
        apply_x_tick_labels(ax, subset.apply(stage_axis_label, axis=1).tolist())
        ax.grid(axis="y", color="#d9d9d9", linewidth=0.7)
        ax.set_axisbelow(True)
    finish_figure(fig, "fig_05_flujos_distribucion_componentes")
    readme.append(
        {
            "archivo": "fig_05_flujos_distribucion_componentes",
            "tabla": TABLES["flujos"],
            "muestra": "Componentes de estiércol y agua del balance de masa por etapa. Cada panel conserva su unidad.",
            "seccion": "Resultados: inventario de ciclo de vida",
            "apendice": "Apéndice de flujos del inventario",
        }
    )


def plot_emissions(readme: list[dict[str, str]]) -> None:
    df = read_table("emisiones")
    specs = [
        (6, "CH4", "ch4", "kg CH₄/año"), (7, "N2O", "n2o", "kg N₂O/año"),
        (8, "NH3", "nh3", "kg NH₃/año"), (9, "NO3", "no3", "kg NO₃⁻/año"),
        (10, "CO2 fósil (diésel)", "co2", "kg CO₂ fósil/año"),
        (18, "NOx", "nox", "kg NO₂/año"),
    ]
    for index, substance, slug, unit in specs:
        subset = df[df["sustancia"] == substance].copy()
        if subset.empty:
            raise ValueError(f"No hay emisiones para la figura de {substance}")
        grouped = (
            subset.groupby(["escenario", "etapa", "nombre_etapa", "unidad"], as_index=False)["valor"]
            .sum()
            .sort_values(["escenario", "etapa"])
        )
        grouped["etiqueta_etapa"] = grouped.apply(stage_axis_label, axis=1)
        filename = f"fig_{index:02d}_emisiones_{slug}"
        simple_bar(
            grouped,
            x_col="etiqueta_etapa",
            value_col="valor",
            ylabel=unit,
            filename=filename,
            color_col="escenario",
        )
        readme.append(
            {
                "archivo": filename,
                "tabla": TABLES["emisiones"],
                "muestra": (
                    "Emisiones de CO₂ fósil de la combustión de diésel del tractor. La electricidad se contabiliza por separado como aporte climático agregado."
                    if index == 10 else "Emisiones de NOₓ expresadas como NO₂ por etapa."
                    if index == 18 else f"Emisiones del manejo de {substance} por etapa. Las emisiones del diésel se separan en el inventario."
                ),
                "seccion": "Resultados: emisiones por etapa",
                "apendice": "Apéndice de emisiones",
            }
        )


def plot_impacts_by_stage(readme: list[dict[str, str]]) -> None:
    df = read_table("impactos_etapa")
    specs = [
        ("Cambio climático", "fig_11_impactos_cambio_climatico_etapa"),
        ("Eutrofización terrestre", "fig_12_impactos_eutrofizacion_terrestre_etapa"),
        ("Eutrofización marina", "fig_13_impactos_eutrofizacion_marina_etapa"),
    ]
    for category, filename in specs:
        subset = df[df["categoria_impacto"] == category].copy()
        grouped = (
            subset.groupby(["escenario", "etapa", "nombre_etapa", "unidad_equivalente"], as_index=False)[
                "resultado_equivalente"
            ]
            .sum()
            .sort_values(["escenario", "etapa"])
        )
        grouped["etiqueta_etapa"] = grouped.apply(stage_axis_label, axis=1)
        unit = grouped["unidad_equivalente"].iloc[0]
        simple_bar(
            grouped,
            x_col="etiqueta_etapa",
            value_col="resultado_equivalente",
            ylabel=unit,
            filename=filename,
            color_col="escenario",
        )
        readme.append(
            {
                "archivo": filename,
                "tabla": TABLES["impactos_etapa"],
                "muestra": ("Cambio climático total con electricidad IMN agregada y emisiones elementales EF 3.1 por etapa y escenario."
                            if category == "Cambio climático" else f"Impacto de {category.lower()} agregado por etapa y escenario."),
                "seccion": "Resultados: impactos ambientales por etapa",
                "apendice": "Apéndice de impactos ambientales",
            }
        )


def plot_scenario_comparison(readme: list[dict[str, str]]) -> None:
    totals = read_table("impactos_totales")
    comparisons = read_table("comparacion")
    specs = [
        (
            "Cambio climático",
            "fig_14_comparacion_total_cambio_climatico",
            "Resultados: comparación de escenarios",
        ),
        (
            "Eutrofización terrestre",
            "fig_15_comparacion_total_eutrofizacion_terrestre",
            "Resultados: comparación de escenarios",
        ),
        (
            "Eutrofización marina",
            "fig_16_comparacion_total_eutrofizacion_marina",
            "Resultados: comparación de escenarios",
        ),
    ]
    for category, filename, section in specs:
        subset = totals[totals["categoria_impacto"] == category].copy()
        unit = subset["unidad"].iloc[0]
        subset["escenario_label"] = "Escenario " + subset["escenario"].astype(str)
        simple_bar(
            subset.sort_values("escenario"),
            x_col="escenario_label",
            value_col="resultado_total",
            ylabel=unit,
            filename=filename,
            color_col="escenario",
            x_width=16,
        )
        readme.append(
            {
                "archivo": filename,
                "tabla": TABLES["impactos_totales"],
                "muestra": ("Comparación del cambio climático total combinado IMN y EF 3.1 entre A y B."
                            if category == "Cambio climático" else f"Comparación del impacto total de {category.lower()} entre A y B."),
                "seccion": section,
                "apendice": "Apéndice de comparación de escenarios",
            }
        )

    pct = comparisons.copy()
    simple_bar(
        pct,
        x_col="categoria_impacto",
        value_col="diferencia_porcentual_B_vs_A",
        ylabel="Incremento de B respecto a A (%)",
        filename="fig_17_comparacion_diferencia_porcentual",
        x_width=18,
    )
    readme.append(
        {
            "archivo": "fig_17_comparacion_diferencia_porcentual",
            "tabla": TABLES["comparacion"],
            "muestra": "Incremento porcentual de B respecto a A, calculado como 100 × (B − A)/A.",
            "seccion": "Resultados: comparación de escenarios",
            "apendice": "Apéndice de comparación de escenarios",
        }
    )


def write_readme(rows: list[dict[str, str]]) -> None:
    lines = [
        "# Gráficos para tesis de la corrida definitiva M3",
        "",
        "Cada gráfico general se genera desde las tablas de la corrida M3 indicadas en el registro.",
        "Las imágenes no incluyen títulos internos; el título formal se incorpora como caption en los documentos Word.",
        "Los ejes por etapa usan las claves A1–A4 y B1–B2. El color y el tramado distinguen los escenarios.",
        "",
        "| Archivo | Tabla fuente | Qué muestra | Sección recomendada | Apéndice relacionado |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        png = f"{row['archivo']}.png"
        svg = f"{row['archivo']}.svg"
        tables = row["tabla"] if isinstance(row["tabla"], tuple) else (row["tabla"],)
        links = ", ".join(f"[`{name}`](../tablas_tesis/{name})" for name in tables)
        lines.append(
            f"| `{png}` / `{svg}` | {links} | {clean_academic_label(row['muestra'])} | "
            f"{clean_academic_label(row['seccion'])} | {clean_academic_label(row['apendice'])} |"
        )
    lines += [
        "",
        "## Sensibilidades disponibles para inserción",
        "",
        "- [Sensibilidad climática (PNG)](../sensibilidad_acv/figura_sensibilidad_climatica.png) y [SVG](../sensibilidad_acv/figura_sensibilidad_climatica.svg). MCF y B₀, incluidas las inversiones matemáticas.",
        "- [Umbrales de eutrofización (PNG)](../sensibilidad_acv/figura_umbral_eutrofizacion.png). Diagnóstico condicionado de aplicación con transferencia sin destino atribuido.",
        "- [Manifiesto y tablas fuente de las sensibilidades](../sensibilidad_acv/README.md).",
    ]
    (OUT_DIR / "README_GRAFICOS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def validate_stage_labels() -> None:
    long_labels = (
        "Precomposteo",
        "Lombricompostaje",
        "Almacenamiento de aguas verdes",
        "Aplicación de aguas verdes",
        "Almacenamiento de purines",
        "Aplicación de purines",
    )
    failures = []
    for name in STAGE_FIGURES:
        svg = (OUT_DIR / f"{name}.svg").read_text(encoding="utf-8")
        if not any(f">{code}<" in svg for code in ("A1", "A2", "A3", "A4", "B1", "B2")):
            failures.append(f"{name}: no contiene claves breves")
        if any(label in svg for label in long_labels):
            failures.append(f"{name}: conserva nombres largos en el eje")
    if failures:
        raise RuntimeError(f"Falló la validación de etiquetas breves: {failures}")


def main(output_dir: Path | None = None, table_dir: Path | None = None) -> None:
    global OUT_DIR, TABLE_DIR
    original_output_dir = OUT_DIR
    original_table_dir = TABLE_DIR
    if output_dir is not None:
        OUT_DIR = Path(output_dir)
    if table_dir is not None:
        TABLE_DIR = Path(table_dir)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.titlesize": 12,
            "axes.labelsize": 10,
            "xtick.labelsize": 8,
            "ytick.labelsize": 9,
            "legend.fontsize": 9,
            "svg.fonttype": "none",
            "svg.hashsalt": "tfg-acv-m3",
        }
    )

    try:
        readme_rows: list[dict[str, str]] = []
        plot_sample_characterization(readme_rows)
        plot_inventory_flows(readme_rows)
        plot_emissions(readme_rows)
        plot_impacts_by_stage(readme_rows)
        plot_scenario_comparison(readme_rows)
        validate_stage_labels()
        write_readme(readme_rows)
    finally:
        OUT_DIR = original_output_dir
        TABLE_DIR = original_table_dir


if __name__ == "__main__":
    main()
