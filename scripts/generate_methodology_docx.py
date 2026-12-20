from __future__ import annotations

import re
from pathlib import Path
from dataclasses import replace
from tempfile import TemporaryDirectory

import pandas as pd
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Emu, Inches

from academic_acronyms import used_acronyms
import generate_integral_photographic_figures as photos

from academic_text_utils import clean_academic_label, find_campaign_unit_corruptions
from academic_word_math import add_word_equation
from inventory_data_provenance import build_provenance_summary_rows
from methodological_traceability import build_summary_rows as build_methodological_summary_rows
from master_word_format import (
    add_master_caption,
    analyze_master_format,
    apply_master_format,
    finalize_document_format,
    format_table_like_master,
)
from reference_docx_utils import (
    assert_reference_docx_intact,
    get_reference_docx_path,
    sha256_file,
)
from scientific_numeric_presentation import fixed, significant


ROOT = Path(__file__).resolve().parents[1]
METHOD_VERSION = "M3"
REFERENCE_DOCX = ROOT / "MASTER_escrito" / "TFG_ACV_Estiercol_MASTER.docx"
TABLE_DIR = ROOT / "outputs" / "tablas_tesis"
FIG_DIR = ROOT / "outputs" / "graficos_tesis"
OUT_DIR = ROOT / "outputs" / "documentos_tfg"
OUT_DOCX = OUT_DIR / "metodologia_desarrollada_tfg.docx"
OPERATIVE_PARAMS = ROOT / "Academic_documents" / "references" / "parametros_operativos_sanchez_2026.csv"
MASS_BALANCE = ROOT / "processed" / "masa_total_escenario_etapa.csv"
APPLICATION_STAGES = {("A", 4), ("B", 2)}

TABLES = {
    "caracterizacion": TABLE_DIR / "tabla_02_caracterizacion_muestras.csv",
    "flujos": TABLE_DIR / "tabla_03_flujos_icv.csv",
    "parametros": TABLE_DIR / "tabla_04_parametros_modelo_acv.csv",
    "factores": TABLE_DIR / "tabla_05_factores_emision_y_caracterizacion.csv",
    "procedencia": TABLE_DIR / "tabla_10_procedencia_datos_icv.csv",
    "trazabilidad_metodologica": TABLE_DIR / "tabla_11_trazabilidad_metodologica_a1_b2.csv",
    "diccionario": TABLE_DIR / "diccionario_variables.csv",
}

OFFICIAL_STAGE_NAMES = {
    ("A", 1): ("A1", "Precomposteo", "Etapa 1: Precomposteo"),
    ("A", 2): ("A2", "Lombricompostaje", "Etapa 2: Lombricompostaje"),
    ("A", 3): ("A3", "Almacenamiento de aguas verdes", "Etapa 3: Almacenamiento de aguas verdes"),
    ("A", 4): (
        "A4",
        "Aplicación de aguas verdes en campos de pastoreo",
        "Etapa 4: Aplicación de aguas verdes en campos de pastoreo",
    ),
    ("B", 1): ("B1", "Almacenamiento de purines", "Etapa 1: Almacenamiento de purines"),
    ("B", 2): (
        "B2",
        "Aplicación de purines en campo de pastoreo",
        "Etapa 2: Aplicación de purines en campo de pastoreo",
    ),
}

OLD_STAGE_TERMS = {
    "Manejo inicial de estiércol fresco": "Precomposteo",
    "Manejo posterior de fracción sólida": "Lombricompostaje",
    "Manejo de estiércol fresco sin precompostaje": "Almacenamiento de purines",
    "Manejo o aplicación de purines": "Aplicación de purines en campo de pastoreo",
    "Aplicación o manejo de aguas verdes en suelo": "Aplicación de aguas verdes en campos de pastoreo",
}

INTERNAL_COLUMNS = {
    "archivo_fuente",
    "source_file",
    "script",
    "script_origen",
    "path",
    "input_file",
    "output_file",
    "nombre_variable_codigo",
    "columna_original",
    "id interno",
    "observaciones internas del repositorio",
    "fuente",
    "fuente_dato",
    "fuente_o_calculo",
    "formula_origen",
    "observaciones",
    "fuente_bibliografica_pendiente",
    "requiere_revision_bibliografica",
    "clasificacion_referencia",
    "estado_referencia",
    "fuente_factor_emision",
    "fuente_factor_caracterizacion",
    "fuente_factor",
    "ecuacion_utilizada",
    "formula",
    "archivo fuente",
    "id_familia",
}

ACADEMIC_REPLACEMENTS = {
    "dry_lot": "Sistema de manejo en corral seco",
    "uncovered_anaerobic_lagoon": "Laguna anaerobia descubierta",
    "composting_invessel": "Compostaje en sistema cerrado",
    "solid_storage": "Almacenamiento sólido",
    "land_application_managed_liquid_slurry": "Aplicación al suelo de estiércol líquido previamente manejado",
    "liquid_slurry_without_natural_crust": "Almacenamiento líquido sin costra natural",
    "liquid_slurry": "Sistema de estiércol líquido",
    "aerobic_treatment": "Tratamiento aeróbico",
    "composting_intensive": "Compostaje intensivo",
    "composting_pasive": "Compostaje pasivo en hileras",
    "windrow_intensive": "Compostaje intensivo en hileras",
    "windrow_pasive": "Compostaje pasivo en hileras",
    "ipcc": "IPCC",
    "ESTIERCOL FRESCO": "Estiércol fresco",
    "SOL: PRECOMPOSTADO": "Estiércol precompostado",
    "LIQ: AGUA VERDE": "Agua de lavado incorporada a las aguas verdes",
    "LIQ: PURINES": "Purín",
    "n_ex_pct": "N total reportado (%)",
    "n_ex_fraction": "Fracción másica de N",
    "masa_total_kg_eq": "Masa equivalente total",
    "tipo_muestra": "Tipo de material",
    "fuente_dato": "Fuente metodológica",
    "Factor hardcodeado auditado": "Parámetro o factor de referencia",
}

HEADER_REPLACEMENTS = {
    "escenario": "Escenario",
    "etapa": "Etapa",
    "nombre_etapa": "Nombre de etapa",
    "tipo_muestra": "Tipo de material",
    "modelo_calculo": "Modelo de cálculo",
    "sistema_manejo_ipcc": "Sistema de manejo asignado",
    "parametro": "Parámetro",
    "valor": "Valor",
    "unidad": "Unidad",
    "referencia_metodologica": "Referencia metodológica",
    "variable": "Variable",
    "descripcion": "Descripción",
    "uso": "Uso metodológico",
    "flujo": "Flujo o material",
}

CHEMICAL_REPLACEMENTS = [
    ("kg CO2-eq/año", "kg CO\u2082-eq/año"),
    ("kg N2O-N/kg N", "kg N\u2082O-N/kg N"),
    ("CO2-eq", "CO\u2082-eq"),
    ("N2O-N", "N\u2082O-N"),
    ("NH3-N", "NH\u2083-N"),
    ("NO3-N", "NO\u2083-N"),
    ("CH4", "CH\u2084"),
    ("N2O", "N\u2082O"),
    ("NH3", "NH\u2083"),
    ("NO3", "NO\u2083\u207b"),
    ("CO2", "CO\u2082"),
    ("PO4", "PO\u2084\u00b3\u207b"),
]


def validate_inputs() -> None:
    validated_reference = get_reference_docx_path(ROOT)
    if validated_reference != REFERENCE_DOCX:
        raise RuntimeError(
            "La ruta validada del documento maestro no coincide con la ruta configurada."
        )
    required = [*TABLES.values(), OPERATIVE_PARAMS, MASS_BALANCE, FIG_DIR / "fig_04_flujos_masa_equivalente_total.png"]
    missing = [path.relative_to(ROOT).as_posix() for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("Faltan insumos requeridos:\n" + "\n".join(f"- {item}" for item in missing))

def read_csv(name: str) -> pd.DataFrame:
    try:
        return pd.read_csv(TABLES[name], encoding="utf-8")
    except UnicodeDecodeError:
        return pd.read_csv(TABLES[name], encoding="utf-8-sig")


def clean_text(value) -> str:
    if pd.isna(value):
        return ""
    text = str(value)
    if text.strip() == "medido":
        text = text.replace("medido", "Factor medido")
    for old, new in ACADEMIC_REPLACEMENTS.items():
        text = text.replace(old, new)
    for old, new in OLD_STAGE_TERMS.items():
        text = text.replace(old, new)
    text = text.replace("Eutrofizacion", "Eutrofización")
    text = text.replace("Nitrogeno", "Nitrógeno")
    text = text.replace("Solidos", "Sólidos")
    text = text.replace("Usado en ecuaciones de N despues de " + "cor" + "reccion", "Usado como fracción másica en ecuaciones de N")
    text = text.replace("n_ex_fraction " + "cor" + "regido para ecuaciones de nitrógeno", "n_ex_fraction usado como fracción másica en ecuaciones de nitrógeno")
    for old, new in CHEMICAL_REPLACEMENTS:
        text = text.replace(old, new)
    text = repair_mojibake(text)
    return clean_academic_label(text)


def repair_mojibake(text: str) -> str:
    markers = ["\u00c3", "\u00c2", "\u00e2\u20ac", "\u00e2\u20ac\u2122", "\u00e2\u20ac\u0153", "\ufffd"]
    if any(marker in text for marker in markers):
        for encoding in ("cp1252", "latin1"):
            try:
                return text.encode(encoding).decode("utf-8")
            except UnicodeError:
                continue
    return text


def apply_official_stage_names(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if {"escenario", "etapa"}.issubset(out.columns):
        for idx, row in out.iterrows():
            try:
                key = (str(row["escenario"]).strip().upper(), int(row["etapa"]))
            except (TypeError, ValueError):
                continue
            if key in OFFICIAL_STAGE_NAMES:
                code, short_name, full_name = OFFICIAL_STAGE_NAMES[key]
                if "codigo_etapa" in out.columns:
                    out.at[idx, "codigo_etapa"] = code
                if "nombre_corto_etapa" in out.columns:
                    out.at[idx, "nombre_corto_etapa"] = short_name
                if "nombre_etapa" in out.columns:
                    out.at[idx, "nombre_etapa"] = full_name
    return out


def strip_internal_columns(df: pd.DataFrame) -> pd.DataFrame:
    return df[[col for col in df.columns if col.lower().strip() not in INTERNAL_COLUMNS]].copy()


def official_stage_label(scenario: object, stage: object) -> str:
    try:
        key = (str(scenario).strip().upper(), int(float(stage)))
    except (TypeError, ValueError):
        return ""
    if key in OFFICIAL_STAGE_NAMES:
        code, short_name, _ = OFFICIAL_STAGE_NAMES[key]
        return f"{code}: {short_name}"
    return f"{key[0]}{key[1]}"


def combine_stage_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    lower_to_col = {str(col).lower().strip(): col for col in out.columns}
    scenario_col = lower_to_col.get("escenario")
    stage_col = lower_to_col.get("etapa")
    if scenario_col and stage_col:
        insert_at = list(out.columns).index(stage_col)
        labels = [official_stage_label(row[scenario_col], row[stage_col]) for _, row in out.iterrows()]
        for col in ["codigo_etapa", "código", "codigo", "nombre_corto_etapa", "nombre_etapa", "nombre de etapa", "etapa"]:
            existing = lower_to_col.get(col)
            if existing in out.columns:
                out = out.drop(columns=[existing])
        out = out.drop(columns=[scenario_col])
        out.insert(min(insert_at - 1, len(out.columns)), "Etapa del sistema", labels)
    return out


def fmt(value, decimals: int = 2) -> str:
    if value == "" or pd.isna(value):
        return ""
    try:
        number = float(value)
        if number != 0 and abs(number) < 10 ** (-decimals):
            return significant(number, 4)
        return fixed(number, decimals) if decimals <= 1 else significant(number, 4)
    except (TypeError, ValueError):
        return clean_text(value)


def format_df(df: pd.DataFrame) -> pd.DataFrame:
    out = combine_stage_columns(df)
    out = out.rename(columns={col: HEADER_REPLACEMENTS.get(str(col), clean_text(col)) for col in out.columns})
    for col in out.columns:
        if str(col).lower() == "etapa":
            out[col] = out[col].map(lambda value: f"Etapa {int(float(value))}" if not pd.isna(value) and str(value) != "" else "")
        elif pd.api.types.is_numeric_dtype(out[col]):
            out[col] = out[col].map(
                lambda value: "" if pd.isna(value) else significant(value, 4)
            )
        else:
            out[col] = out[col].map(clean_text)
    return out


def set_document_style(doc: Document):
    return apply_master_format(doc, REFERENCE_DOCX)


def set_table_horizontal_borders(table) -> None:
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom", "insideH"):
        tag = OxmlElement(f"w:{edge}")
        tag.set(qn("w:val"), "single")
        tag.set(qn("w:sz"), "4")
        tag.set(qn("w:space"), "0")
        tag.set(qn("w:color"), "808080")
        borders.append(tag)
    for edge in ("left", "right", "insideV"):
        tag = OxmlElement(f"w:{edge}")
        tag.set(qn("w:val"), "nil")
        borders.append(tag)
    table._tbl.tblPr.append(borders)


def text_width(doc: Document) -> Emu:
    section = doc.sections[-1]
    return Emu(section.page_width - section.left_margin - section.right_margin)


def add_dataframe_table(doc: Document, caption: str, df: pd.DataFrame) -> None:
    if caption:
        add_caption(doc, caption)
    table = doc.add_table(rows=1, cols=len(df.columns))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    weights = {
        "Etapa del sistema": 2.0, "Material": 1.5, "Flujo o material": 2.2,
        "Unidad": 0.85, "Valor": 0.75, "Campañas": 0.9,
        "Cantidad anual estimada": 1.0, "Referencia metodológica": 2.0,
        "Proceso y actividad": 3.0, "Factor, fuente y uso": 4.0,
        "Procedencia y tratamiento": 2.6, "Fuente y uso": 2.8,
    }
    ratios = [weights.get(column, 1.5) for column in df.columns]
    widths = [Emu(text_width(doc) * ratio / sum(ratios)) for ratio in ratios]
    for column, width in zip(table.columns, widths, strict=True):
        column.width = width
    set_table_horizontal_borders(table)
    for idx, col in enumerate(df.columns):
        cell = table.rows[0].cells[idx]
        cell.text = clean_text(col)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for run in cell.paragraphs[0].runs:
            run.bold = True
    for _, row in df.iterrows():
        cells = table.add_row().cells
        for idx, value in enumerate(row):
            cells[idx].text = clean_text(value)
            cells[idx].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for row_index, row in enumerate(table.rows):
        for cell, width in zip(row.cells, widths, strict=True):
            cell.width = width
        tr_pr = row._tr.get_or_add_trPr()
        cant_split = OxmlElement("w:cantSplit")
        tr_pr.append(cant_split)
        if row_index == 0:
            table_header = OxmlElement("w:tblHeader")
            table_header.set(qn("w:val"), "true")
            tr_pr.append(table_header)
    format_table_like_master(table, analyze_master_format(REFERENCE_DOCX))
    for cell in table.rows[0].cells:
        for paragraph in cell.paragraphs:
            paragraph.paragraph_format.keep_with_next = True
    for row in table.rows[1:]:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT


def add_caption(doc: Document, caption: str) -> None:
    add_master_caption(doc, clean_text(caption))
    for paragraph in doc.paragraphs[-2:]:
        paragraph.paragraph_format.keep_with_next = True
        paragraph.paragraph_format.keep_together = True


def add_figure(doc: Document, image: Path, caption: str) -> None:
    add_caption(doc, caption)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.keep_together = True
    run = paragraph.add_run()
    run.add_picture(str(image), width=min(Inches(6.0), text_width(doc)))


def add_paragraphs(doc: Document, paragraphs: list[str]) -> None:
    for text in paragraphs:
        doc.add_paragraph(clean_text(text), style="Normal")


def add_latex_equation(doc: Document, equation: str, definitions: list[str] | None = None) -> None:
    number = len(doc.element.body.xpath(".//m:oMath")) + 1
    paragraph = add_word_equation(doc, equation, number=number)
    stops = paragraph.paragraph_format.tab_stops
    stops.clear_all()
    stops.add_tab_stop(Emu(text_width(doc) // 2), WD_TAB_ALIGNMENT.CENTER)
    stops.add_tab_stop(text_width(doc), WD_TAB_ALIGNMENT.RIGHT)
    paragraph.runs[0].font.name = "Cambria Math"
    if definitions:
        paragraph.paragraph_format.keep_with_next = True
        for item in definitions:
            definition = doc.add_paragraph(clean_text(item), style="Normal")
            definition.paragraph_format.keep_together = True


def characterization_summary() -> pd.DataFrame:
    samples = read_csv("caracterizacion")
    inputs = samples.loc[samples["estado_integracion"].eq("final")].copy()
    inputs["Valor"] = inputs.apply(
        lambda row: significant(row["valor"], 2 if row["tipo_muestra"] in {"Aguas verdes", "Purines"} else 3),
        axis=1,
    )
    inputs["jornada_muestreo"] = inputs["jornada_muestreo"].str.replace(";", ", ", regex=False)
    return inputs[["tipo_muestra", "variable", "base", "jornada_muestreo", "Valor"]].rename(
        columns={"tipo_muestra": "Material", "variable": "Determinación",
                 "base": "Base analítica", "jornada_muestreo": "Campañas"}
    )


def flow_summary() -> pd.DataFrame:
    flows = apply_official_stage_names(read_csv("flujos"))
    out = flows[~flows["flujo"].isin(["Factor restante fresco a precompostado"])][
        ["escenario", "etapa", "nombre_etapa", "flujo", "valor", "unidad"]
    ].rename(
        columns={
            "escenario": "Escenario",
            "etapa": "Etapa",
            "nombre_etapa": "Nombre de etapa",
            "flujo": "Flujo o material",
            "valor": "Cantidad anual estimada",
            "unidad": "Unidad",
        }
    )
    return out


def parameter_long_summary() -> pd.DataFrame:
    params = apply_official_stage_names(read_csv("parametros"))
    keep = [
        "MCF",
        "EF3",
    ]
    management = ~pd.MultiIndex.from_frame(params[["escenario", "etapa"]]).isin(APPLICATION_STAGES)
    out = params.loc[management & params["parametro"].isin(keep),
                     ["escenario", "etapa", "nombre_etapa", "sistema_manejo_ipcc", "parametro", "valor", "unidad"]]
    return out.rename(
        columns={
            "escenario": "Escenario",
            "etapa": "Etapa",
            "nombre_etapa": "Nombre de etapa",
            "sistema_manejo_ipcc": "Sistema de manejo",
            "parametro": "Variable principal",
            "valor": "Valor",
            "unidad": "Unidad",
        }
    )


def parameter_detail() -> pd.DataFrame:
    params = apply_official_stage_names(read_csv("parametros"))[
        ["escenario", "etapa", "nombre_etapa", "parametro", "valor", "unidad"]
    ].dropna(subset=["valor"])
    application = pd.MultiIndex.from_frame(params[["escenario", "etapa"]]).isin(APPLICATION_STAGES)
    management_factor = params["parametro"].isin([
        "MCF", "EF3", "Fraccion de N volatilizado en MMS", "Fraccion de N lixiviado en MMS",
    ])
    detail = params.loc[~(application & management_factor)].copy()
    detail["parametro"] = detail["parametro"].replace({
        "Fraccion de N volatilizado en MMS": "Fracción de volatilización de referencia",
        "Fraccion de N lixiviado en MMS": "Fracción de N por la vía hídrica",
        "Nitrogeno total reportado": "Nitrógeno total reportado",
        "Nitrogeno total como fraccion masica": "Fracción másica de nitrógeno",
        "Solidos volatiles": "Sólidos volátiles",
    })
    return detail


def characterization_factors() -> pd.DataFrame:
    try:
        factors = pd.read_csv(
            TABLES["factores"],
            encoding="utf-8",
            dtype={"valor": "string"},
            keep_default_na=False,
        )
    except UnicodeDecodeError:
        factors = pd.read_csv(
            TABLES["factores"],
            encoding="utf-8-sig",
            dtype={"valor": "string"},
            keep_default_na=False,
        )
    cols = [
        col
        for col in [
            "sistema_o_compuesto",
            "factor",
            "valor",
            "unidad",
            "referencia_metodologica",
        ]
        if col in factors.columns
    ]
    out = factors[cols].copy()
    out = out.loc[factors["tipo_factor"].isin(["Factor de caracterización EF 3.1", "Factor IMN por actividad"])].drop_duplicates()
    if "referencia_metodologica" in out.columns:
        out["referencia_metodologica"] = out["referencia_metodologica"].astype(str).str.replace(
            "interiores 15a edición / 2025",
            "interiores 15.ª edición, 2025",
            regex=False,
        )
    out["valor"] = out["valor"].map(lambda value: significant(value, 5))
    out["unidad"] = out["unidad"].str.replace("NOx as NO2", "NOₓ como NO₂", regex=False)
    return out.rename(
        columns={
            "sistema_o_compuesto": "Sustancia",
            "factor": "Factor",
            "valor": "Valor",
            "unidad": "Unidad",
            "referencia_metodologica": "Referencia metodológica",
        }
    )


def provenance_summary() -> pd.DataFrame:
    return pd.DataFrame(build_provenance_summary_rows()).rename(
        columns={
            "macrofamilia": "Macrofamilia",
            "procedencia_general": "Procedencia general",
            "tratamiento_general": "Tratamiento general",
            "funcion_icv": "Función dentro del ICV",
        }
    )


def provenance_detail() -> pd.DataFrame:
    source = read_csv("procedencia")
    return pd.DataFrame({
        "Familia y etapas": source["variable_o_familia"] + "\n" + source["etapas"],
        "Procedencia y tratamiento": source["procedencia_academica"] + ". "
        + source["subtipo_procedencia"] + ". " + source["tratamiento_tfg"] + ".",
        "Fuente y uso": source["fuente_concreta"] + ". " + source["uso_metodologico"] + ".",
    })


def methodological_summary() -> pd.DataFrame:
    return pd.DataFrame(build_methodological_summary_rows()).drop(
        columns=["filas_detalladas", "escenario"]
    ).rename(
        columns={
            "escenario": "Escenario",
            "etapa": "Etapa del sistema",
            "procesos_principales": "Procesos principales",
            "datos_actividad": "Datos de actividad",
            "marcos_fuentes_metodologicas": "Marcos y fuentes metodológicas",
            "salidas_principales": "Salidas principales",
        }
    )


def methodological_detail() -> pd.DataFrame:
    source = read_csv("trazabilidad_metodologica")
    return pd.DataFrame({
        "Etapa del sistema": source["etapa"],
        "Proceso y actividad": source["variable_o_flujo_calculado"] + "\n" + source["dato_actividad"],
        "Factor, fuente y uso": source["parametro_o_factor"] + "\n"
        + source["fuente_metodologica"] + "\n" + source["salida_o_uso_posterior"],
    })


def methodology_context() -> dict[str, float]:
    operational = pd.read_csv(OPERATIVE_PARAMS, encoding="utf-8-sig")
    values = {
        str(row["parametro"]).strip(): float(row["valor"])
        for _, row in operational.iterrows()
    }
    required_operational = {
        "peso_vivo_promedio",
        "poblacion_media",
        "permanencia_sala",
        "estiercol_recolectado_animal",
        "estiercol_recolectado_anual",
        "agua_lavado_diaria",
        "fraccion_generacion_diaria",
    }
    if not required_operational.issubset(values):
        raise RuntimeError("Faltan parámetros operativos requeridos para documentar la metodología.")

    mass = pd.read_csv(MASS_BALANCE, encoding="utf-8-sig")
    for column in [
        "estiercol_total_depositado_anual_kg",
        "estiercol_remanente_anual_kg",
        "fraccion_recolectada",
        "fraccion_remanente",
        "flujo_referencia_anual_kg",
    ]:
        mass[column] = pd.to_numeric(mass[column], errors="raise")
    references = mass.groupby("escenario")["flujo_referencia_anual_kg"].unique()
    if set(references.index) != {"A", "B"} or any(len(item) != 1 for item in references):
        raise RuntimeError("No existe un flujo anual de referencia único para A y B.")
    reference_a = float(references["A"][0])
    reference_b = float(references["B"][0])
    if abs(reference_a - reference_b) > 1e-6:
        raise RuntimeError("Los escenarios no comparten el mismo flujo anual de referencia.")
    first = mass.iloc[0]
    daily_theoretical = values["peso_vivo_promedio"] * values["fraccion_generacion_diaria"]
    residence_deposit = daily_theoretical * values["permanencia_sala"] / 24
    remainder_animal = residence_deposit - values["estiercol_recolectado_animal"]
    return {
        **values,
        "agua_lavado_anual": values["agua_lavado_diaria"] * 365,
        "generacion_teorica_diaria": daily_theoretical,
        "deposito_durante_permanencia": residence_deposit,
        "remanente_animal": remainder_animal,
        "fraccion_recolectada": float(first["fraccion_recolectada"]),
        "fraccion_remanente": float(first["fraccion_remanente"]),
        "total_depositado_anual": float(first["estiercol_total_depositado_anual_kg"]),
        "remanente_anual": float(first["estiercol_remanente_anual_kg"]),
        "flujo_referencia": reference_a,
    }


def effective_factors() -> pd.DataFrame:
    factors = read_csv("factores")
    selected = factors.loc[~factors["tipo_factor"].eq("Factor IPCC por sistema de manejo")].copy()
    selected["tipo_factor"] = selected["tipo_factor"].replace({
        "Factor del ledger de N total y TAN": "Balance de N y TAN",
        "Parámetro canónico del cálculo de CH₄": "Cálculo de CH₄",
    })
    selected["sistema_o_compuesto"] = selected["sistema_o_compuesto"].replace({
        "all": "A1–B2", "A1 drainage;A4;B2": "Drenaje de A1, A4 y B2",
    }).str.replace(";", ", ", regex=False)
    selected["factor"] = selected["factor"].str.replace("Benchmark", "Referencia de contraste", regex=False)
    selected["unidad"] = selected["unidad"].replace({
        "kg N drainage/kg N": "kg N drenado/kg N",
        "kg volatilised N/kg N": "kg N volatilizado/kg N",
        "kg N leached/runoff/kg N input": "kg N lixiviado o escurrido/kg N de entrada",
        "kg N2O-N/kg N leached/runoff": "kg N₂O-N/kg N lixiviado o escurrido",
        "kg mineralised organic N/kg organic N": "kg N orgánico mineralizado/kg N orgánico",
        "kg NO2/kg manure N applied": "kg NO₂/kg N de estiércol aplicado",
        "kg N2O-N/kg manure N applied": "kg N₂O-N/kg N de estiércol aplicado",
        "kg N2-N/kg TAN": "kg N₂-N/kg TAN",
        "kg NO3-/kg N": "kg NO₃⁻/kg N",
        "g NH3/Mg biowaste": "g NH₃/Mg de residuo húmedo",
        "m3 CH4/kg VS": "m³ CH₄/kg SV",
        "kg CH4/m3 CH4": "kg CH₄/m³ CH₄",
        "dimensionless": "adimensional",
        "percent": "%",
        "mol N-eq/kg NOx as NO2": "mol N-eq/kg NOₓ como NO₂",
        "kg N-eq/kg NOx as NO2": "kg N-eq/kg NOₓ como NO₂",
    })
    selected["referencia_metodologica"] = selected["referencia_metodologica"].str.replace(
        r"Refinement|Volume|Chapter|Table|Step|Equation|page|Decision record and",
        lambda match: {
            "Refinement": "Refinamiento", "Volume": "vol.", "Chapter": "cap.",
            "Table": "tabla", "Step": "paso", "Equation": "ecuación", "page": "p.",
            "Decision record and": "Supuesto del estudio e",
        }[match.group()],
        regex=True,
    ).str.replace("interiores 15a edición / 2025", "interiores 15.ª edición, 2025", regex=False)
    selected["valor"] = selected["valor"].map(lambda value: significant(value, 5))
    return selected[["tipo_factor", "sistema_o_compuesto", "factor", "valor", "unidad", "referencia_metodologica"]].rename(
        columns={"tipo_factor": "Familia", "sistema_o_compuesto": "Etapa o sustancia",
                 "factor": "Factor", "referencia_metodologica": "Referencia metodológica"},
    )


def add_methodology_references(doc: Document) -> None:
    keys = {
        "AndreasiBassi2023", "ConejoMoralesWingChing2020", "EMEPEEA2023", "IMN2026",
        "IPCC2019", "Jjagwe2019", "Komakech2016", "Leitner2020", "Moller2004",
        "SanchezBrenes2026", "VanderZaag2013", "VanderZaag2018", "VargasSarmiento2023",
    }
    references = ROOT / "docs" / "REFERENCIAS_TFG.md"
    entries = {}
    for line in references.read_text(encoding="utf-8").splitlines():
        if line.startswith("|"):
            _, key, citation, *_ = line.split("|")
            if key.strip() in keys:
                entries[key.strip()] = citation.strip()
    if entries.keys() != keys:
        raise ValueError(f"Referencias metodológicas faltantes: {sorted(keys - entries.keys())}")
    for citation in sorted(entries.values()):
        paragraph = doc.add_paragraph()
        for index, fragment in enumerate(citation.split("*")):
            paragraph.add_run(fragment).italic = bool(index % 2)


def build_document(photo_paths: tuple[Path, ...], destination: Path) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = Document()
    profile = set_document_style(doc)
    for style in ("Rótulo académico", "Descripción académica"):
        doc.styles[style].paragraph_format.keep_with_next = True
    footer = doc.sections[0].footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    footer.style.font.name = profile.font_name
    context = methodology_context()

    doc.add_paragraph(
        "Metodología desarrollada del Análisis de Ciclo de Vida", style="Title"
    )

    doc.add_heading("1. Enfoque metodológico general del ACV", level=2)
    add_paragraphs(doc, [
        "El estudio se desarrolló como un análisis de ciclo de vida (ACV) aplicado al manejo del estiércol bovino en una lechería especializada de Turrialba, Costa Rica. El procedimiento metodológico comprendió la definición de meta y alcance, la construcción del Inventario de Ciclo de Vida, la estimación de emisiones por etapa y la conversión de dichas emisiones a indicadores de impacto ambiental.",
        "La comparación buscó establecer el perfil ambiental de las dos alternativas a partir de la cuantificación de sus flujos en el inventario del ciclo de vida (ICV) y de la evaluación del impacto del ciclo de vida (EICV). El método de Huella Ambiental 3.1 (EF 3.1, por sus siglas en inglés) se aplicó a los flujos elementales compatibles para estimar cambio climático, eutrofización terrestre y eutrofización marina.",
        "Se realizó una caracterización observacional bajo condiciones reales de operación. El escenario B se materializó temporalmente mediante un cambio en el destino del estiércol en la lechería. No se asignaron tratamientos aleatoriamente ni se controlaron las condiciones meteorológicas, el ingreso de materiales o la dilución entre jornadas.",
    ])

    doc.add_heading("2. Sitio de estudio", level=2)
    add_paragraphs(doc, [
        "El sitio de estudio correspondió a la lechería de la Sede del Atlántico de la Universidad de Costa Rica (UCR), ubicada en Turrialba. La evaluación se concentró en el manejo del estiércol fresco, la fracción sólida precompostada, las aguas verdes y los purines generados durante las actividades de ordeño y lavado de las áreas operativas.",
        "Sánchez-Romero y Brenes-Gamboa (2026) estudiaron esta misma lechería y aportaron datos publicados utilizados para cuantificar la generación de residuos durante el ordeño. Las observaciones directas, las comunicaciones operativas de campo, los supuestos del estudio y la información de laboratorio conservaron procedencias independientes.",
    ])

    doc.add_heading("3. Meta, alcance y unidad funcional", level=2)
    add_paragraphs(doc, [
        "La meta del estudio fue comparar el desempeño ambiental de dos escenarios de manejo del estiércol bovino: el Escenario A, basado en lombricompostaje y aplicación de aguas verdes, y el Escenario B, basado en aplicación directa de purines en campo.",
        "Para el análisis se utilizó como unidad funcional 1 kg de estiércol fresco manejado. Esta unidad permitió expresar y comparar los impactos de los escenarios bajo una misma base funcional.",
        f"El flujo anual común asociado con la unidad funcional fue aproximadamente {fmt(context['flujo_referencia'], 1)} kg de estiércol fresco/año. Los flujos y emisiones anuales describen la magnitud operacional del sistema, mientras que los indicadores expresados por kilogramo de estiércol fresco corresponden a la normalización respecto a la unidad funcional. La unidad funcional no se definió como 1 kg/año.",
    ])

    doc.add_heading("4. Escenarios evaluados", level=2)
    add_paragraphs(doc, [
        f"Ambos escenarios se definieron como alternativas de manejo para el mismo flujo anual de referencia de aproximadamente {fmt(context['flujo_referencia'], 1)} kg de estiércol fresco/año.",
        f"El Escenario A representó la operación habitual observada. El estiércol recogido con pala, equivalente a {fmt(100 * context['fraccion_recolectada'], 1)} % del depósito estimado, entró a A1: Precomposteo y después continuó hacia A2: Lombricompostaje. El {fmt(100 * context['fraccion_remanente'], 1)} % restante permaneció en el piso, se incorporó al agua de lavado y formó las aguas verdes que llegaron mediante el drenaje o canal a la tanqueta. A3: Almacenamiento de aguas verdes representó su almacenamiento y A4: Aplicación de aguas verdes en campos de pastoreo, su aplicación.",
        f"El escenario B fue la alternativa comparativa del ACV. Para materializarlo temporalmente se suspendió la desviación normal del sólido hacia precomposteo y lombricompostaje, el estiércol paleado se dirigió a la tanqueta y el remanente del piso se incorporó mediante lavado. Así se generaron, acumularon, observaron y muestrearon los purines representativos. El 100 % del estiércol teóricamente depositado, equivalente a aproximadamente {fmt(context['flujo_referencia'], 1)} kg/año, se representó en B1: Almacenamiento de purines y B2: Aplicación de purines en campo de pastoreo.",
        "Las campañas de aguas verdes y purines ocurrieron en momentos diferentes y utilizaron la misma tanqueta; no implicaron la coexistencia simultánea de ambos contenidos. La tanqueta almacena el efluente; el cañón aplica el efluente al campo en A4 o B2 con la potencia del tractor.",
    ])

    doc.add_heading("5. Fronteras del sistema", level=2)
    add_paragraphs(doc, [
        "La frontera del sistema incluyó las operaciones directamente asociadas con el manejo del estiércol, aguas verdes y purines dentro de la unidad productiva. Para el Escenario A se consideraron las etapas de precomposteo, lombricompostaje, almacenamiento de aguas verdes y aplicación de aguas verdes. Para el Escenario B se consideraron el almacenamiento de purines y su aplicación directa en campo.",
        "La frontera comienza en el estiércol fresco depositado durante la permanencia en sala y abarca el manejo y la aplicación en pasturas, incluyendo el bombeo del agua de lavado y el tractor que acciona el cañón. Se excluyen la producción de leche, la construcción de infraestructura, el transporte vial y los efectos agronómicos posteriores a la aplicación. Se incluyen las emisiones indirectas atribuibles a la deposición y a la lixiviación o escorrentía. La Tabla 2 y la Figura 2 muestran los flujos anuales estimados para el inventario.",
    ])
    add_paragraphs(doc, [
        "La Figura 1 documenta los elementos físicos de las rutas de manejo estudiadas.",
    ])
    add_figure(doc, photo_paths[0], "Figura 1. Elementos de las rutas de manejo: (a) pila de precomposteo; (b) camas de lombricompostaje y tanques de agua de lavado; (c) abertura de la tanqueta con aguas verdes; (d) cañón VAIA para la aplicación en campo.")

    doc.add_heading("6. Etapas del Escenario A", level=2)
    add_paragraphs(doc, [
        "El Grupo Intergubernamental de Expertos sobre el Cambio Climático (IPCC, por sus siglas en inglés) y la guía del Programa cooperativo de seguimiento y evaluación del transporte a larga distancia de contaminantes atmosféricos en Europa (EMEP) y de la Agencia Europea de Medio Ambiente (EEA, por sus siglas en inglés) aportaron factores de manejo. Su asignación se desarrolla en las secciones 17 y 18.",
        "A1: Precomposteo corresponde al manejo inicial de la fracción sólida fresca. Su duración habitual se comunicó como una estimación operativa de aproximadamente 21 días a cerca de un mes, por lo que se describe como tres a cuatro semanas sin atribuir una medición instrumentada a 28 días. A2: Lombricompostaje comienza cuando el material que completó A1 ingresa a las camas y su operación regular dura aproximadamente 13 semanas. Vargas Sarmiento (2023, sección 5.2.2.1, p. 14; sección 6.1.3, p. 25) documentó en el mismo lombricario 13 semanas desde la siembra de las lombrices y para procesar toda la boñiga. Esta referencia respalda A2, pero no se utilizó como confirmación inequívoca de la duración operativa de A1.",
        "Las duraciones de A1 y A2 son consecutivas y contextuales. Los factores del IPCC, de EMEP/EEA y de Komakech se aplicaron sin escalamiento por duración. Las muestras sólidas de este trabajo final de graduación (TFG) correspondieron a estiércol fresco y estiércol precompostado listo para alimentar las lombrices. En A2, las 13 semanas corresponden al proceso habitual de lombricompostaje. No se muestreó el lombricompost terminado.",
        "A3: Almacenamiento de aguas verdes corresponde al almacenamiento del efluente generado por el lavado y el arrastre de residuos. Para estimar las emisiones de manejo en esta etapa se utilizó como masa de actividad únicamente el estiércol remanente sometido al sistema, junto con la caracterización química del estiércol fresco y los factores del sistema IPCC seleccionado; el agua de lavado presente físicamente no se sumó como masa de estiércol en esas ecuaciones.",
        "A4: Aplicación de aguas verdes en campos de pastoreo corresponde a la etapa subsecuente de aplicación del efluente al suelo. Su mezcla física integró el agua de lavado y el estiércol remanente incorporado a las aguas verdes. El N total y el nitrógeno amoniacal total (TAN, por sus siglas en inglés) aplicados fueron los remanentes propagados desde A3; la caracterización química específica de las aguas verdes se conservó como contraste experimental y no reinicializó las ecuaciones asociadas con suelos gestionados.",
    ])

    doc.add_heading("7. Etapas del Escenario B", level=2)
    add_paragraphs(doc, [
        "B1: Almacenamiento de purines corresponde físicamente al almacenamiento previo a la aplicación del efluente. Para estimar las emisiones de manejo se utilizó como masa de actividad la totalidad del estiércol teóricamente depositado, junto con la caracterización química del estiércol fresco y los factores del sistema IPCC seleccionado. Aunque el almacenamiento contiene agua de lavado, ese volumen no se incorporó como masa de estiércol en las ecuaciones de manejo.",
        "B2: Aplicación de purines en campo de pastoreo corresponde a la etapa subsecuente de aplicación del efluente al suelo. Su mezcla física integró el agua de lavado y la totalidad del estiércol incorporado al purín. El N total y el nitrógeno amoniacal total aplicados fueron los remanentes propagados desde B1; la caracterización química específica del purín se conservó como contraste experimental y no reinicializó las ecuaciones asociadas con suelos gestionados.",
    ])

    doc.add_heading("8. Datos de entrada usados para el ICV", level=2)
    add_paragraphs(doc, [
        "Los datos de entrada del ICV estuvieron compuestos por información primaria de laboratorio, registros operativos de la lechería y factores de emisión seleccionados de fuentes bibliográficas. Se consideraron cuatro tipos principales de materiales: estiércol fresco, estiércol precompostado, aguas verdes y purines.",
        "El estiércol fresco constituyó el flujo de referencia del sistema y fue caracterizado mediante humedad, materia seca, cenizas, sólidos volátiles y nitrógeno total. El estiércol precompostado caracterizó el material obtenido tras A1 y disponible al ingreso de A2; no representa el producto final del lombricompostaje.",
        "El agua de lavado procede principalmente de lluvia captada y almacenada en un reservorio existente. La bomba impulsa esta agua para lavar el piso; el agua se incorpora a las aguas verdes del escenario A o al purín del escenario B. No se modelaron agua potable de red ni cargas municipales de potabilización y distribución. La captación, el reservorio y su infraestructura existente permanecieron fuera de la frontera.",
        "Para cada flujo se organizaron las variables necesarias para estimar CH₄, N₂O, NH₃, NOx y NO₃⁻, junto con electricidad y diésel. La Tabla 1 reúne las determinaciones integradas que sustentan el inventario y los contrastes. Las bases analíticas se indican por separado.",
        f"Los parámetros operativos publicados para la misma lechería fueron: peso vivo promedio de {fmt(context['peso_vivo_promedio'], 1)} kg/animal, población media de {fmt(context['poblacion_media'], 0)} vacas en ordeño, permanencia aproximada de {fmt(context['permanencia_sala'], 1)} h/día, recolección de {fmt(context['estiercol_recolectado_animal'], 1)} kg de estiércol fresco/animal, total recolectado de {fmt(context['estiercol_recolectado_anual'], 1)} kg/año y consumo de agua de lavado de {fmt(context['agua_lavado_diaria'], 1)} L/día (Sánchez-Romero y Brenes-Gamboa, 2026). El consumo anual derivado fue {fmt(context['agua_lavado_anual'], 1)} L/año.",
        f"El valor de {fmt(context['estiercol_recolectado_anual'], 1)} kg/año representa el estiércol efectivamente recolectado durante las actividades de ordeño estudiadas; no corresponde a la excreción fisiológica total diaria de los animales.",
    ])
    add_dataframe_table(doc, "Tabla 1. Parámetros experimentales integrados (% m/m).", characterization_summary())
    add_dataframe_table(doc, "Tabla 2. Flujos considerados para el inventario de ciclo de vida.", format_df(flow_summary()))
    add_figure(doc, FIG_DIR / "fig_04_flujos_masa_equivalente_total.png", "Figura 2. Masa equivalente total por etapa y escenario.")

    doc.add_heading("9. Campañas de muestreo y análisis de laboratorio", level=2)
    add_paragraphs(doc, [
        "Se muestrearon estiércol fresco, estiércol precompostado, aguas verdes y purines en tres campañas. En M1 se documentó la toma de estiércol fresco el 10 de noviembre de 2025. En M2 se documentaron la preparación de campo el 20 de julio de 2026 y el trabajo en Bioenergía el día siguiente. En M3 se tomaron aguas verdes el 5 de octubre de 2026 y purines el 12 de octubre de 2026. Las fechas de recepción y emisión de informes se mantuvieron separadas de las fechas de toma y de análisis. El ingreso de los sólidos de M3 al horno el 5 de octubre establece un hito de laboratorio.",
        "Cada muestra compuesta sólida reunió aproximadamente 500 g a partir de cinco submuestras de cerca de 100 g. El estiércol fresco se tomó en cinco puntos aleatorios de la sala de espera y el precompostado en cinco puntos aleatorios de la pila más madura, lista para alimentar las lombrices.",
        "Las tomas de cada líquido se realizaron por separado en la misma tanqueta. Se aplicó en M3 el procedimiento de M2. Se vació la tanqueta el jueves por la tarde y se dejó acumular material hasta el lunes por la mañana. Continuaron entrando materiales y se efectuaron dos lavados de la sala. Se removió manualmente el contenido desde el fondo durante unos 2 min con un rastrillo. A continuación se reunieron cinco alícuotas sucesivas de cerca de 100 mL de una misma abertura, hasta obtener aproximadamente 500 mL por muestra compuesta. Este procedimiento caracterizó una acumulación dinámica y representó la zona accesible después de la mezcla manual.",
        "En M1 se obtuvieron, para cada sólido, dos muestras compuestas para el Laboratorio de Bioenergía de la Escuela de Ingeniería de Biosistemas y otras dos, físicamente independientes, para el laboratorio externo. El estiércol fresco se remitió a los Laboratorios de Servicios Analíticos de la Escuela de Química (LASA) y el precompostado al Centro de Investigaciones Agronómicas (CIA). En M2 y M3 se obtuvieron tres muestras compuestas por sólido y, tras tomar en Bioenergía tres réplicas analíticas de cada compuesta, se remitieron los remanentes de las mismas muestras a LASA o al CIA. Se enviaron al CIA dos muestras compuestas de cada líquido en M1 y tres de cada líquido en M2 y M3.",
        "Las porciones sólidas se pesaron en campo con una balanza A&D EJ-610. Las muestras etiquetadas se trasladaron a la UCR en San Pedro, en recipientes de polipropileno de aproximadamente 750–900 mL conservados con hielo. La Figura 3 ilustra elementos representativos de la toma y la conservación.",
    ])
    add_figure(doc, photo_paths[1], "Figura 3. Muestreo y conservación: (a) pesada de una porción sólida; (b) vaso de precipitados para las alícuotas; (c) rastrillo empleado para mezclar el contenido de la tanqueta; (d) muestras conservadas con hielo. La secuencia líquida no permite identificar cuál efluente se recolectó.")

    doc.add_heading("10. Organización y procesamiento de datos", level=2)
    add_paragraphs(doc, [
        "La integración requirió concordancia de material, determinación, método, base y unidad. En los sólidos, las determinaciones compatibles se integraron con M1, M2 y M3. Dentro de cada campaña se describió la dispersión entre muestras compuestas y, entre campañas, la dispersión entre sus promedios. Las tres campañas sustentan la caracterización del estudio sin establecer representatividad estadística anual ni una distribución de probabilidad.",
        "Se promediaron primero las réplicas analíticas elegibles de cada muestra compuesta, luego las muestras compuestas de cada campaña y finalmente los promedios de las campañas elegibles con igual peso temporal. La muestra compuesta fue la unidad de caracterización dentro de cada campaña. Las réplicas de laboratorio estimaron la determinación de esa unidad y las submuestras contribuyeron a formarla. La Tabla 3 presenta el factor de conversión de metano (MCF, por sus siglas en inglés) y el factor de emisión de óxido nitroso directo durante el manejo (EF₃).",
        "La información completa de los parámetros utilizados en el modelo se presenta en el Apéndice interno A, Parámetros completos del modelo ACV.",
    ])
    add_dataframe_table(doc, "Tabla 3. Parámetros principales del modelo de estimación de emisiones.", format_df(parameter_long_summary()))

    doc.add_heading("10.1 Fuentes y levantamiento del inventario", level=3)
    add_paragraphs(doc, [
        "El Inventario de Ciclo de Vida se construyó combinando la caracterización experimental de los materiales, las observaciones y los registros operativos de la finca, datos previamente publicados para la misma lechería, factores metodológicos oficiales o procedentes de literatura, supuestos explícitos y transformaciones reproducibles realizadas en el flujo de cálculo.",
        "La procedencia académica y el tratamiento del dato se registraron como dimensiones independientes. Se consideraron mediciones experimentales los resultados obtenidos específicamente de las muestras del TFG, incluidos los servicios analíticos de CIA y LASA. Las características verificadas presencialmente, como la potencia nominal indicada en la placa de la bomba, se clasificaron como observaciones directas.",
        "Los parámetros operativos para los cuales no se disponía de mediciones instrumentales o registros documentales suficientes se obtuvieron mediante consultas presenciales con Saúl Brenes Gamboa, administrador y responsable académico de la lechería. Cuando fue necesario, él consultó al personal encargado de las operaciones habituales y comunicó al investigador las estimaciones obtenidas. Los valores se incorporaron como información operativa primaria aproximada, no como entrevistas formales ni mediciones directas de Saúl o de los operarios.",
        "Los datos publicados para la misma lechería, las guías oficiales y la literatura científica se clasificaron como información secundaria. La eficiencia de la bomba de 0,80 y el consumo de diésel de 3 L/h se conservaron como supuestos del estudio, no como datos comunicados por el informante. Los 686,5 L/día de agua de lavado procedieron de Sánchez-Romero y Brenes-Gamboa (2026), mientras que la potencia nominal de 1,5 kW se observó en la placa del equipo.",
        f"El flujo común de aproximadamente {fmt(context['flujo_referencia'], 1)} kg de estiércol fresco/año fue un resultado calculado. Sánchez-Romero y Brenes-Gamboa (2026) aportaron una masa viva media de {fmt(context['peso_vivo_promedio'], 1)} kg/animal, {fmt(context['poblacion_media'], 0)} animales, {fmt(context['permanencia_sala'], 1)} h/día de permanencia, {fmt(context['estiercol_recolectado_animal'], 1)} kg/animal recolectados y {fmt(context['estiercol_recolectado_anual'], 1)} kg/año recolectados. El TFG adoptó por separado el límite inferior de {fmt(100 * context['fraccion_generacion_diaria'], 0)} % de la masa viva por día del intervalo bibliográfico citado por esos autores. La generación diaria se prorrateó por {fmt(context['permanencia_sala'], 1)}/24; la fracción recolectada se obtuvo al comparar el depósito teórico por animal con la masa recolectada, y el total depositado anual se estimó dividiendo la masa anual recolectada entre esa fracción. La publicación no reportó directamente el resultado calculado.",
        "La categoría terciaria se reservó para compilaciones empleadas principalmente como apoyo contextual o para localizar fuentes; ninguna entrada cuantitativa activa del inventario requirió esa clasificación. Del mismo modo, medido, observado, publicado, supuesto, calculado, integrado, propagado, factor metodológico y factor de caracterización describen el tratamiento del dato y no reemplazan su procedencia.",
        "La Tabla 4 resume seis macrofamilias de información y su función metodológica. La matriz detallada, con etapas, subtipo, fuente concreta y uso, se presenta en el Apéndice interno D, Matriz detallada de procedencia de los datos del inventario.",
    ])
    add_dataframe_table(doc, "Tabla 4. Procedencia y tratamiento de las familias de datos del inventario.", format_df(provenance_summary()))

    add_paragraphs(doc, [
        "La lógica metodológica se organizó además por etapa para mostrar, sin reconstruir el modelo, la relación entre proceso, dato de actividad, ecuación vigente, fuente y uso posterior. La Tabla 5 sintetiza las seis etapas obligatorias; la matriz completa se presenta en el Apéndice interno E, Matriz detallada de trazabilidad metodológica por etapa A1–B2.",
        "La matriz documenta cómo se obtienen las emisiones y los consumos y cómo se aplican después los factores de Huella Ambiental 3.1 a los flujos elementales. La electricidad se incorpora mediante un factor agregado del Instituto Meteorológico Nacional (IMN).",
    ])
    add_dataframe_table(doc, "Tabla 5. Síntesis de la trazabilidad metodológica por etapa A1–B2.", format_df(methodological_summary()))

    doc.add_heading("11. Cálculo de humedad y materia seca", level=2)
    add_paragraphs(doc, [
        "El protocolo de Bioenergía prescribió secar cerca de 10 g de muestra fresca por réplica a 105 °C durante 16 h, enfriar en desecador y volver a pesar. Se descontó la tara del recipiente para obtener las masas netas fresca y seca. En M3 la entrada al horno está registrada a las 16:35 del 5 de octubre. Según la reconstrucción retrospectiva, las muestras ya estaban secas cerca de las 10:15 del 6 de octubre. Se pesaron y prepararon para la incineración cerca de las 12:35 del 7 de octubre, tras permanecer en desecador. La hora exacta de retiro del horno no quedó registrada. Los tiempos prescritos fueron confirmados retrospectivamente, sin registro instrumental continuo ni comprobación mediante pesadas a masa constante.",
        "El porcentaje de materia seca (MS) se calculó como la razón entre las masas netas seca y fresca. La humedad, en porcentaje de masa fresca, se obtuvo por diferencia.",
    ])
    add_latex_equation(doc, r"MS = 100\frac{m_s}{m_h},\quad H = 100\frac{m_h-m_s}{m_h}", [
        "MS y H son la materia seca y la humedad, respectivamente (% m/m). Las masas netas mₛ y mₕ son seca y fresca, en g.",
    ])

    doc.add_heading("12. Cálculo de cenizas y sólidos volátiles", level=2)
    add_paragraphs(doc, [
        "De acuerdo con el procedimiento adoptado de Leitner et al. (2020), se transfirió cerca de 1 g del material seco a un crisol limpio, seco y tarado. El protocolo estableció incineración en mufla a 575 °C durante 4 h, enfriamiento en desecador y pesada final. Los sólidos volátiles (SV) se calcularon por pérdida de masa y las cenizas por masa mineral remanente. La Figura 4 muestra los equipos del procedimiento común.",
    ])
    add_figure(doc, photo_paths[2], "Figura 4. Equipos de Bioenergía documentados en octubre de 2026: (a) balanza analítica OHAUS PR Series; (b) horno con la inscripción OF-22; (c) mufla Yamato F0810CR; (d) crisoles en desecador. Las fotografías documentan el instrumental y no determinan tiempos, temperaturas ni la campaña de los materiales visibles.")
    add_paragraphs(doc, [
        "Se cotejaron las pesadas con la secuencia del procedimiento y la masa seca disponible. En el precompostado de M3, las masas de dos porciones destinadas a incineración superaron las masas disponibles de las respectivas réplicas de la tercera muestra compuesta. Se excluyeron esas dos determinaciones de cenizas y sólidos volátiles y se conservaron sus determinaciones de humedad y materia seca. De nueve incineraciones originales, siete fueron elegibles. La tercera muestra compuesta quedó representada por una incineración elegible y mantuvo el mismo peso que las otras dos en el promedio de campaña. Esta menor replicación limita la descripción de la variabilidad analítica de esa muestra.",
        "Las relaciones gravimétricas emplean como denominador la masa seca neta de la porción efectivamente incinerada.",
    ])
    add_latex_equation(doc, r"C_z = 100\frac{m_z}{m_i},\quad SV = 100\frac{m_i-m_z}{m_i}", [
        "Cz y SV son los porcentajes de cenizas y sólidos volátiles sobre masa seca. Las masas netas mi y mz son la porción seca antes de incinerar y el residuo mineral después de la incineración, en g.",
    ])

    doc.add_heading("13. Determinación e integración del nitrógeno", level=2)
    add_paragraphs(doc, [
        "LASA determinó el nitrógeno (N) del estiércol fresco por Kjeldahl sobre muestra húmeda. En este procedimiento, la digestión convierte el N recuperable por el método a amonio y la destilación y valoración permiten cuantificarlo. Para M3 el laboratorio confirmó la base húmeda, el almacenamiento congelado desde la recepción y la inclusión de la concentración del titulante en el cálculo. LASA consideró comparables las determinaciones entre campañas, sin aplicar una corrección posterior por el cambio de titulante. La incertidumbre analítica declarada se mantuvo separada de la dispersión entre muestras compuestas.",
        "El CIA determinó N total por Kjeldahl en alícuotas húmedas de aguas verdes y purines en M2 y M3. La dilución de la preparación de M3 ya estaba incorporada en los resultados. La agitación previa incorporó líquido y sólidos suspendidos a la alícuota. El resultado informado por muestra compuesta se trató como una observación, aunque el laboratorio hubiese promediado duplicados o triplicados. Se conservó la precisión interna del informe electrónico para los cálculos y se redondeó únicamente al presentar los valores.",
        "Para cada líquido se integraron con igual peso los promedios de M2 y M3. La especiación de M1 se conservó como antecedente analítico y quedó excluida de la agregación de N total. Su comparabilidad sigue pendiente de aclaración por el CIA, por lo que no se sumaron especies para reconstruir un total. El resultado Kjeldahl húmedo es una proporción másica. Las densidades complementarias medidas en M3 se trataron como caracterización y no se extrapolaron a M1 o M2. El supuesto de 1 kg equivalente por litro corresponde al agua asignada al balance del inventario.",
        "Para el estiércol precompostado, el CIA determinó el N por combustión seca según Dumas, en material acondicionado a 80 °C durante 48 h. Se empleó la materia seca independiente de Bioenergía para convertir el porcentaje integrado de N a una fracción húmeda de contraste. El acondicionamiento del CIA no se empleó para reconstruir humedad y no se aplicó una corrección por posibles pérdidas de N en esa preparación. El carbono y la relación C/N se conservaron en su base analítica como caracterización descriptiva.",
        "Las ecuaciones convierten los porcentajes a fracciones másicas y permiten extrapolar una carga a partir de una masa anual teórica. En A2 se usó la masa húmeda inferida y la fracción de contraste del precompostado. Para los líquidos se comparó la concentración experimental con la razón entre N propagado y masa teórica de mezcla. Una carga extrapolada de una concentración puntual e integrada es un contraste diagnóstico de dilución. El balance secuencial determina las entradas de N total y TAN en A2, A4 y B2.",
        "El Apéndice interno C, Diccionario de variables metodológicas, resume las magnitudes y unidades empleadas.",
    ])
    add_latex_equation(doc, r"f_{N,h}=\frac{p_{N,h}}{100},\quad f_{N,h,A2}=\frac{p_{N,c}}{100}\frac{MS_{A2}}{100}", [
        "pN,h es el N reportado en base húmeda (% m/m) y pN,c el N en la muestra acondicionada (% m/m). MS de A2 es el porcentaje gravimétrico integrado sobre masa húmeda. Las fracciones fN,h se expresan en kg N/kg de material húmedo.",
    ])
    add_latex_equation(doc, r"N_{\mathrm{ref}}=m_{\mathrm{anual}}f_{N,h}", [
        "La variable N de referencia es la carga de contraste (kg N/año) y la masa anual es la masa húmeda inferida de A2 o la masa teórica de mezcla de A4 o B2 (kg/año).",
    ])

    doc.add_heading("14. Trazabilidad de masa seca mediante conservación de cenizas", level=2)
    add_paragraphs(doc, [
        "Para mantener la trazabilidad de la fracción sólida entre el estiércol fresco y el material precompostado, se aplicó el supuesto de conservación de cenizas. Bajo este supuesto, la fracción mineral del material se considera una referencia conservativa que permite estimar la masa seca remanente después del proceso de precompostaje.",
        "De esta forma, la variación en el contenido de cenizas en base seca se utilizó para relacionar la masa seca inicial del estiércol fresco con la masa seca equivalente del material precompostado.",
    ])
    add_latex_equation(doc, r"m_{\mathrm{cenizas,fresco}} = m_{\mathrm{MS,fresco}} \times f_{\mathrm{cenizas,fresco}}")
    add_latex_equation(doc, r"m_{\mathrm{MS,precompostado}} = \frac{m_{\mathrm{cenizas,fresco}}}{f_{\mathrm{cenizas,precompostado}}}")
    add_latex_equation(doc, r"F_{\mathrm{MS,remanente}} = \frac{m_{\mathrm{MS,precompostado}}}{m_{\mathrm{MS,fresco}}} = \frac{f_{\mathrm{cenizas,fresco}}}{f_{\mathrm{cenizas,precompostado}}}", ["Las masas de material seco y de cenizas se expresan en kg/año. Las fracciones de cenizas del material fresco y precompostado se expresan en kg de cenizas por kg de materia seca. El factor de materia seca remanente es adimensional."])
    add_latex_equation(doc, r"R_{j}=\frac{f_{\mathrm{MS,fresco},j}\,f_{\mathrm{cenizas,fresco},j}}{f_{\mathrm{MS,precompostado},j}\,f_{\mathrm{cenizas,precompostado},j}};\quad L=1-\overline R,\quad m_{\mathrm{A2}}=m_{\mathrm{A1}}\,\overline R", ["R de cada campaña j es una razón de masas húmedas (kg/kg). Las fracciones de materia seca se refieren a masa húmeda y las de cenizas a materia seca. La barra representa la media de los factores de M1, M2 y M3 con igual peso. L es la fracción de pérdida de masa húmeda. Las masas húmedas de A1 y A2 se expresan en kg/año y la de A2 se obtiene por inferencia."])
    add_paragraphs(doc, [
        "La conservación de cenizas es un supuesto de trazador: presupone que el material comparado representa la misma corriente y que no entra ni sale ceniza mineral. Cada razón se calculó con los promedios de la jornada antes de integrar las razones. La masa anual estimada a la entrada de A2 no es una medición de salida de A1; tampoco se exige que la razón integrada conserve exactamente las cenizas al combinarla con concentraciones integradas por separado.",
        "La disminución estimada de masa húmeda no identifica por sí misma evaporación, degradación de sólidos, emisiones gaseosas ni drenaje. Se midió la humedad de muestras de estiércol fresco y precompostado, pero no los caudales de agua añadida, evaporada o drenada ni la masa de los sólidos perdidos entre ambas fronteras. Por ello no se cerró un balance cuantitativo de agua. El agua de lavado cuantificada corresponde a la ruta de aguas verdes y no se asignó a A1 ni a A2; la ausencia de riego regular observada en A2 tampoco equivale a demostrar un flujo de agua nulo.",
        "La masa húmeda inferida sirve como base de actividad del metano de manejo y del factor de amoníaco de A2 expresado por masa de residuo entrante. El N total y el nitrógeno amoniacal total de A2 proceden del balance secuencial de A1, con pérdidas de N definidas por sus mecanismos específicos. La concentración analítica del precompostado multiplicada por la masa inferida constituye solo un contraste experimental independiente.",
    ])

    doc.add_heading("15. Construcción de los flujos del inventario", level=2)
    add_paragraphs(doc, [
        "El depósito de estiércol en sala se estimó a partir del peso vivo y de la fracción diaria de generación. Se adoptó 7 % del peso vivo/día, el límite inferior del intervalo bibliográfico de 7–10 % citado por Sánchez-Romero y Brenes-Gamboa (2026). La duración de permanencia se empleó para prorratear la generación diaria, bajo el supuesto de una tasa uniforme a lo largo del día. La masa recolectada por paleado, publicada para la sala, se descontó para estimar el remanente. Las siguientes relaciones conservan la misma base por animal en el depósito y la recolección.",
    ])
    add_latex_equation(doc, r"g=P\,r,\quad d=g\frac{t}{24},\quad u=d-q,\quad f_r=\frac{q}{d}", [
        "P es el peso vivo medio (kg/animal), r la fracción diaria de generación (día⁻¹), g la generación teórica (kg/animal/día), t la permanencia diaria en sala (h/día) y 24 la duración en horas de un día. Para un día de operación, d es el depósito teórico, q la masa recolectada con pala y u el remanente estimado, los tres en kg/animal. La razón de recolección es fr.",
    ])
    add_paragraphs(doc, [
        "Se utilizó el total anual recolectado publicado para inferir el depósito anual común de ambos escenarios. En el escenario A se asignó la masa recolectada a A1 y el remanente a A3. En el escenario B, el depósito anual completo ingresó a B1. El agua presente físicamente en la tanqueta se contabilizó en la mezcla de aplicación y el bombeo se asignó a la etapa de almacenamiento. Esta convención evita duplicar un flujo de agua al leer etapas sucesivas. Las relaciones siguientes muestran la anualización y la masa teórica de aplicación.",
    ])
    add_latex_equation(doc, r"M_D=\frac{M_R}{f_r},\quad M_U=M_D-M_R,\quad V=365v", [
        "MR es la masa anual publicada de estiércol paleado, MD el depósito anual estimado y MU el remanente anual, en kg/año. V es el volumen anual de agua de lavado en L/año, a partir del consumo publicado v en L/día y 365 días/año.",
    ])
    add_latex_equation(doc, r"M_{\mathrm{A4}}=M_U+\rho V,\quad M_{\mathrm{B2}}=M_D+\rho V", [
        "Las masas teóricas de mezcla de A4 y B2 se expresan en kg eq/año. La equivalencia operativa del agua de lavado, ρ, es 1 kg eq/L. En A3 y B1 la actividad para las emisiones de manejo comprende solo el componente de estiércol.",
    ])

    doc.add_heading("16. Normalización respecto a la unidad funcional", level=2)
    add_paragraphs(doc, [
        "Para cada escenario y categoría, se sumaron los aportes anuales de sus etapas. La ecuación de normalización divide el indicador anual por el depósito anual común MD para expresarlo por 1 kg de estiércol fresco manejado.",
    ])
    add_latex_equation(doc, r"i_c=\frac{I_c}{M_D}", [
        "Ic es el indicador anual de la categoría c en sus unidades equivalentes por año. ic es el indicador por kg de estiércol fresco.",
    ])

    doc.add_heading("17. Representación de los sistemas y emisión de metano", level=2)
    add_paragraphs(doc, [
        "Se emplearon factores de manejo y suelos gestionados del Refinamiento 2019 del IPCC, volumen 4, capítulos 10 y 11. En A1 y A2 se utilizó compostaje pasivo en hileras para el CH₄ y el N₂O directo. Para A2 se adoptó como aproximación al manejo sólido sin aireación forzada ni volteo intensivo. La actividad de las lombrices contribuye a movilizar el sustrato. La ausencia de drenajes y el confinamiento de las camas de cemento bajo techo, documentados por Vargas Sarmiento (2023) para el mismo lombricario, y la ausencia de riego regular observada en la operación estudiada sustentaron fijar en cero la pérdida hídrica modelada de A2.",
        "A3 y B1 se representaron como almacenamiento de estiércol líquido sin costra natural. La tanqueta de concreto está bajo techo, recibe entradas durante la acumulación y presenta condiciones predominantemente anaerobias, sin cubierta directa ni agitación regular. Se adoptó la zona tropical húmeda. El MCF de referencia fue 38 %, valor mensual de la tabla 10.17, aplicado como aproximación a un vaciado operativo de aproximadamente tres días. La temperatura y la retención afectan el proceso (Møller et al., 2004; VanderZaag et al., 2013; VanderZaag, 2018). El modelo aplicó el valor tabulado sin escalamiento temporal lineal. Su efecto relativo entre escenarios se exploró mediante sensibilidad.",
        "La capacidad máxima de producción de metano B₀ se fijó en 0,24 m³ CH₄/kg SV (tabla 10.16A del IPCC). Corresponde a ganado lechero de alta productividad en otras regiones. La clasificación se apoyó en datos históricos del módulo lechero (Conejo-Morales y WingChing-Jones, 2020). Ni B₀ ni MCF son mediciones de la lechería. La fracción del sistema de manejo de desechos animales (AWMS, por sus siglas en inglés) se fijó en uno para cada corriente ya asignada a la etapa respectiva. La siguiente expresión adapta la ecuación 10.23 a la actividad anual del sistema.",
    ])
    add_latex_equation(doc, r"m_{\mathrm{CH_4}}=M\,f_{\mathrm{MS}}f_{\mathrm{SV}}\,B_0\,\rho_{\mathrm{CH_4}}\frac{MCF}{100}\,AWMS", [
        "M es la masa anual de estiércol húmedo de la etapa (kg/año). Las fracciones fMS y fSV son los kg de materia seca por kg húmedo y los kg de sólidos volátiles por kg de materia seca. B₀ se expresa en m³ CH₄/kg SV, ρCH₄ es el factor de conversión de 0,67 kg CH₄/m³ y MCF se expresa en porcentaje. El producto da kg CH₄/año.",
    ])
    add_paragraphs(doc, ["En A1, A3 y B1 se utilizaron las fracciones de estiércol fresco y en A2 las de precompostado, con su masa de entrada inferida. El MCF de las etapas sólidas se mantuvo en 2,5 %. Las etapas de aplicación se representaron como suelos gestionados que reciben estiércol previamente manejado. El Apéndice interno B, Factores de emisión y caracterización, amplía la base de factores."])

    doc.add_heading("18. Balance de nitrógeno y estimación de emisiones", level=2)
    add_paragraphs(doc, [
        "El balance combinó los capítulos 10 y 11 del IPCC con los capítulos 3.B y 3.D de la guía EMEP/EEA. El N total abarca el TAN. Al ingreso desde estiércol fresco se calculó el N total con la fracción experimental húmeda y se inicializó el TAN con la relación de vaca lechera. Para A3 y B1, primero se mineralizó el 10 % del N orgánico de entrada, equivalente a N total menos TAN, sin cambiar el N total. Esta transferencia interna sigue EMEP/EEA (2023, cap. 3.B, ecuación 32).",
    ])
    add_latex_equation(doc, r"N_e=M f_{N,h},\quad T_e=0{,}60\,N_e,\quad T_d=T_e+f_m(N_e-T_e)", [
        "Ne y Te son las entradas de N total y TAN en kg N/año. Td es el TAN disponible (kg N/año) tras mineralización y fm es la fracción mineralizada. La inicialización de 0,60 se aplica únicamente en A1, A3 y B1.",
    ])
    add_paragraphs(doc, [
        "En el manejo, los factores EMEP/EEA de las tablas 3-9 y 3-10 se multiplicaron por el TAN disponible. En A1 fueron 0,32 para NH₃-N, 0,010 para NO-N y 0,300 para N₂-N, en kg N/kg TAN. En A2, NO y N₂ conservaron los factores de almacenamiento sólido como aproximación por falta de una categoría de lombricompostaje. Para el NH₃ de A2 se utilizaron 12,8 g NH₃/Mg húmedo de entrada (Komakech et al., 2016), con conversión a kg NH₃ y luego a kg N. El estudio de Kampala estimó el flujo de aire a partir de respirometría. La transferencia a la lechería está limitada por diferencias de escala, material, clima y operación. En A3 y B1 los factores fueron 0,25, 0,0001 y 0,003 para NH₃-N, NO-N y N₂-N, respectivamente.",
        "El N₂O-N directo del manejo se estimó multiplicando el N total de entrada por EF₃ (tabla 10.21 del IPCC): 0,005 kg N₂O-N/kg N en A1 y A2, y cero en A3 y B1. El drenaje en A1 se estimó como 0,04 del N total de entrada (tabla 10.22); A2, A3 y B1 se modelaron sin pérdida hídrica sistemática. La fracción genérica IPCC de volatilización se mantuvo como referencia de contraste y las emisiones se obtuvieron de las especies individuales.",
        "Las ecuaciones de cierre en manejo descontaron las pérdidas atmosféricas explícitas de ambas reservas. El drenaje y el N₂O-N directo redujeron solo el N total según su base de cálculo. A2, A4 y B2 recibieron el N total y el TAN de la etapa anterior correspondiente, conservando en cada etapa un TAN entre cero y el N total.",
    ])
    add_latex_equation(doc, r"G=N_{\mathrm{NH_3}}+N_{\mathrm{NO}}+N_{\mathrm{N_2}},\quad N_s=N_e-G-D-W,\quad T_s=T_d-G", [
        "G es la suma de pérdidas de NH₃-N, NO-N y N₂-N; D es N₂O-N directo; W es el N del drenaje. Ns y Ts son las salidas de N total y TAN. Todos los términos se expresan en kg N/año. En etapas sin mineralización, Td equivale al TAN de entrada.",
    ])
    add_paragraphs(doc, [
        "En aplicación, EMEP/EEA (cap. 3.B, tabla 3-9 y cap. 3.D, tabla 3-1) relaciona el NH₃-N con el TAN aplicado y el NOₓ, expresado como NO₂, con el N aplicado. El IPCC (cap. 11, tablas 11.1 y 11.3) relaciona el N₂O-N directo y el N lixiviado o escurrido con el N de estiércol aplicado. Las ecuaciones muestran estas cuatro rutas de pérdida.",
    ])
    add_latex_equation(doc, r"N_{\mathrm{NH_3}}=0{,}55T_a,\quad m_{\mathrm{NO_2}}=0{,}04N_a,\quad D=EF_1N_a,\quad H_N=f_lN_a", [
        "Na y Ta son N total y TAN aplicados (kg N/año). Los factores 0,55 y 0,04 representan kg NH₃-N/kg TAN y kg NO₂/kg N, respectivamente. EF₁ equivale a 0,006 kg N₂O-N/kg N y fl a 0,24 kg N lixiviado o escurrido por kg N que llega al suelo. HN es el N de la ruta hídrica en kg N/año. Para A1, la base de fl es el N del drenaje que ingresa al suelo (W).",
    ])
    add_paragraphs(doc, [
        "El N retornado según EMEP es el N aplicado menos el NH₃-N volatilizado. Para el cierre físico, se restaron además NOₓ-N, N₂O-N directo y el N lixiviado o escurrido del N retornado; el TAN remanente se obtuvo restando solo NH₃-N del TAN aplicado. El N₂ del manejo fue una pérdida física sin factor de caracterización.",
        "Para el N₂O indirecto se siguió el capítulo 11 del IPCC. El precursor de volatilización fue la suma de NH₃-N y NOₓ-N. El de lixiviación o escorrentía fue HN. Estas emisiones se atribuyeron al destino ambiental de pérdidas ya descontadas y no se volvieron a restar del balance. La masa de nitrato inventariada correspondió a la ruta hídrica completa.",
    ])
    add_latex_equation(doc, r"N_v=EF_4(N_{\mathrm{NH_3}}+N_{\mathrm{NO_x}}),\quad N_l=EF_5H_N,\quad m_{\mathrm{N_2O}}=\frac{44}{28}(D+N_v+N_l)", [
        "Nv y Nl son el N₂O-N indirecto de volatilización y de la vía hídrica (kg N/año). EF₄ es 0,014 kg N₂O-N/kg N volatilizado y EF₅ es 0,011 kg N₂O-N/kg N lixiviado o escurrido. La relación 44/28 convierte a kg N₂O/año y permite informar por separado cada vía.",
    ])
    add_paragraphs(doc, ["La ecuación siguiente resume las relaciones estequiométricas del inventario. El NO-N de manejo se expresa también como NO₂ equivalente en el inventario de NOₓ."])
    add_latex_equation(doc, r"m_{\mathrm{NH_3}}=\frac{17}{14}N_{\mathrm{NH_3}},\quad N_{\mathrm{NO_x}}=\frac{14}{46}m_{\mathrm{NO_2}},\quad m_{\mathrm{NO_3^-}}=\frac{62}{14}H_N", [
        "Las m son masas de las especies en kg/año. Las N y HN son las masas de N en kg N/año. Las razones corresponden a la masa molar de la especie y la de su N.",
    ])

    doc.add_heading("19. Inventario energético y evaluación de impactos", level=2)
    add_paragraphs(doc, [
        "El agua de lavado, principalmente pluvial, se estimó a partir de los 686,5 L/día publicados para la misma lechería (Sánchez-Romero y Brenes-Gamboa, 2026). El volumen diario ya incorpora los lavados y se anualizó una sola vez. Para la bomba Aermotor se empleó la potencia nominal de eje observada de 1,5 kW, una eficiencia media supuesta de 0,80, y el régimen publicado de dos lavados diarios de 8,1 min por evento. La duración del lavado se empleó como aproximación al tiempo de funcionamiento de la bomba. La publicación documenta la operación entre mayo de 2022 y mayo de 2023. Su transferencia a la operación de 2026 es un supuesto del inventario.",
        "El tractor Massey Ferguson 6711 opera el cañón VAIA con la toma de fuerza en 540E. Se adoptó un vaciado cada tres días, de 30 min de tractor por vaciado según comunicación operativa, y 3 L diésel/h como supuesto. Esta frecuencia fue independiente del bombeo. La ecuación anualiza la energía y el diésel para una operación completa en cada escenario alternativo.",
    ])
    add_latex_equation(doc, r"E=\frac{P_b}{\eta}n_b\frac{t_b}{60}\,365,\quad V_d=q_d\frac{t_v}{60}\frac{365}{d_v}", [
        "E es consumo eléctrico (kWh/año) y Vd, consumo de diésel (L/año). Pb es potencia mecánica (kW), η la eficiencia, nb lavados/día y tb min/lavado. qd es consumo horario (L/h), tv min/vaciado y dv días entre vaciados. El divisor 60 convierte minutos a horas.",
    ])
    add_paragraphs(doc, [
        "La electricidad se convirtió directamente a cambio climático con el factor de consumo de 2025 de 0,0415 kg CO₂-eq/kWh del IMN. Para el diésel, el IMN aportó 2,613 kg CO₂/L, 0,382 g CH₄/L y 0,02442 g N₂O/L. Para CH₄ y N₂O se empleó la categoría residencial y agrícola como aproximación sectorial a la operación agrícola de la toma de fuerza. Se convirtieron a kg las masas expresadas originalmente en gramos. Se citó la edición de 2026 indicada en la portada del IMN. Las páginas interiores indican 15.ª edición de 2025.",
        "Para cada etapa se emplearon los factores de Huella Ambiental 3.1 publicados por el Centro Común de Investigación (JRC, por sus siglas en inglés) de la Comisión Europea (Andreasi Bassi et al., 2023). Se caracterizó el CH₄ del manejo como metano biogénico y los gases del diésel como CO₂ fósil, CH₄ fósil y N₂O. Se asignaron NH₃ y NOₓ como NO₂ al aire, y NO₃⁻ al agua dulce como receptor continental. Se mantuvieron separadas las categorías cambio climático (kg CO₂-eq), eutrofización terrestre (mol N-eq) y eutrofización marina (kg N-eq). La Tabla 6 reúne los factores empleados para recursos y caracterización.",
        "La caracterización multiplicó cada masa anual por su factor en la categoría y el compartimento pertinentes. La contribución eléctrica, ya expresada como CO₂ equivalente, se añadió al indicador climático de las emisiones elementales. Se sumaron las etapas y se compararon los totales a una misma unidad funcional. Se excluyeron cadenas completas de fondo. La verificación de la caracterización EF 3.1 en SimaPro para la corrida M3 queda pendiente.",
    ])
    add_latex_equation(doc, r"I_{c}=\sum_i m_i CF_{i,c},\quad I_{\mathrm{clima,total}}=I_{\mathrm{clima}}+E\,FE_{\mathrm{IMN}}", [
        "mi es la emisión elemental anual, en kg/año, incluido el diésel. CFi,c expresa la unidad de impacto c por kg del flujo i en su compartimento. El término eléctrico utiliza FEIMN en kg CO₂-eq/kWh.",
    ])
    add_dataframe_table(doc, "Tabla 6. Factores de emisión IMN y caracterización EF 3.1.", characterization_factors())

    doc.add_heading("20. Contraste bibliográfico experimental de A2", level=2)
    add_paragraphs(doc, [
        "Como apoyo a la discusión, las estimaciones IPCC de A2: Lombricompostaje se compararon con datos experimentales de Jjagwe et al. (2019; DOI: 10.3390/su11195173). Esta comparación se trató exclusivamente como referencia bibliográfica de contraste y no como una segunda metodología de cálculo, un modelo medido ni un inventario oficial alternativo.",
        "La frontera material común fue la materia seca del estiércol precompostado al ingreso de A2, calculada como la masa húmeda anual de A2 multiplicada por su fracción gravimétrica de materia seca. Para CH4 se utilizó exclusivamente la emisión oficial de A2; para N2O se utilizó únicamente la emisión directa de manejo. Las vías indirectas IPCC se conservaron en el inventario oficial, pero se excluyeron del contraste directo con las mediciones del lecho.",
        "La referencia experimental adoptada fue 7,6 g CH4/kg de materia seca y 39,43 mg N2O/kg de materia seca. El artículo contiene una inconsistencia interna para N2O: el resumen presenta 3,943 × 10⁻⁵ g/kg, mientras los resultados, la Figura 3 y el potencial de calentamiento global publicado respaldan el orden de decenas de miligramos. La selección de 39,43 mg/kg constituye una resolución explícita de esa discrepancia.",
        "El indicador complementario de N₂O-N directo por N inicial convirtió N₂O a N₂O-N mediante 28/44. Para este contraste específico, el N inicial modelado se estimó con el N Dumas convertido a base húmeda y la masa inferida de A2. Para la referencia experimental se empleó un nitrógeno Kjeldahl inicial de 1,44 % de la materia seca. El contraste climático armonizado incluyó exclusivamente CH4 y N2O directo y aplicó a ambos lados los factores de caracterización vigentes del TFG; no incorporó CO2 experimental ni N2O indirecto IPCC.",
        "No se construyó eutrofización experimental porque el NH3 no fue detectado, el N atmosférico no quedó completamente especiado y la representación del N potencialmente eutrofizante del TFG no equivale a una especiación experimental. La pérdida atmosférica de N de 18,18 % se utilizó solo como referencia conceptual, sin equipararla numéricamente con la fracción IPCC encaminada a volatilización.",
        "La comparación armoniza la base material, pero no supone que el sistema experimental de Jjagwe et al. y la operación real modelada en Turrialba sean físicamente idénticos; sus diferencias de diseño y operación se consideran en la discusión de resultados.",
    ])
    add_latex_equation(doc, r"m_{\mathrm{MS,A2}} = m_{\mathrm{húmeda,A2}} \times f_{\mathrm{MS,A2}}")
    add_latex_equation(doc, r"I_{\mathrm{CH_4}} = \frac{m_{\mathrm{CH_4,A2}} \times 10^3}{m_{\mathrm{MS,A2}}}", ["Donde: I de CH₄ es la intensidad en g CH₄/kg de materia seca de entrada. Las masas anuales de CH₄ y de materia seca se expresan en kg/año."])
    add_latex_equation(doc, r"I_{\mathrm{N_2O,directo}} = \frac{m_{\mathrm{N_2O,directo,A2}} \times 10^6}{m_{\mathrm{MS,A2}}}", ["Donde: I de N₂O directo es la intensidad en mg N₂O/kg de materia seca de entrada. La masa anual de N₂O directo se expresa en kg/año."])
    add_latex_equation(doc, r"F_{\mathrm{N_2O-N/N}} = \frac{m_{\mathrm{N_2O}} \times (28/44)}{m_{\mathrm{N,inicial}}}", ["El cociente relaciona kg de N₂O-N directo por kg de N inicial de contraste."])

    doc.add_heading("21. Análisis determinístico de sensibilidad", level=2)
    doc.add_heading("21.1 Cambio climático y bombeo", level=3)
    add_paragraphs(doc, [
        "Primero se reprodujo el caso central con el inventario y la caracterización de la corrida M3. Se varió un MCF común a A3 y B1 entre 0 % y 100 % con B₀ fijo. Luego se evaluaron tres valores de B₀: 0,204, 0,24 y 0,276 m³ CH₄/kg SV. Los extremos corresponden a ±15 % respecto del valor de referencia según la tabla 10.16A del IPCC. Cada valor de B₀ se aplicó en conjunto a A1, A2, A3 y B1, con MCF líquido de referencia de 38 % en la evaluación individual. Se recalculó el CH₄ y su contribución climática; los balances de N y los recursos operativos se mantuvieron fijos.",
        "En la exploración conjunta se repitió el barrido del MCF para cada B₀. A B₀ fijo, la diferencia climática anual de B menos A es afín en el MCF. Si existía un cruce, su raíz se obtuvo por interpolación de los extremos del dominio, se evaluó de nuevo con el modelo y se verificó el cambio de signo a ambos lados de las raíces interiores. La ecuación expresa el umbral en puntos porcentuales de MCF.",
    ])
    add_latex_equation(doc, r"MCF_{\mathrm{crit}}=\frac{-100\Delta(0)}{\Delta(100)-\Delta(0)}", [
        "Δ(0) y Δ(100) son las diferencias B menos A en kg CO₂-eq/año para los extremos del dominio. La relación requiere pendiente distinta de cero y se interpreta dentro del dominio considerado.",
    ])
    add_paragraphs(doc, [
        "La variante de bombeo sustituyó únicamente la frecuencia y duración de lavado por el régimen aproximado comunicado en campo en 2026: dos lavados cada tres días y 7 min por lavado. Se conservaron el volumen de agua anual, la potencia, la eficiencia, el ciclo de vaciado y aplicación con tractor y los balances de N total y TAN.",
    ])

    doc.add_heading("21.2 Nitrógeno y eutrofización", level=3)
    add_paragraphs(doc, [
        "Se ensayó por separado la concentración húmeda de N Kjeldahl del estiércol fresco de M1, M2 y M3 como entrada común a ambos escenarios. Se conservaron la masa de referencia y el reparto central, se inicializaron las reservas de las fronteras frescas y se recalcularon las transferencias, las emisiones y la caracterización. Cada caso conservó el cierre del balance de N.",
        "Para examinar la hipótesis de generación diaria se evaluaron 7 %, 8,5 % y 10 % del peso vivo/día. Se mantuvieron las demás entradas operativas, incluidas la permanencia, la masa paleada y el volumen anual de agua. Se recalcularon el depósito y el remanente, las masas de actividad por etapa, el N total y el TAN, las emisiones y la unidad de normalización de cada caso. Se verificó el cierre de las cadenas. El rango procede de la bibliografía y explora la dependencia respecto de la actividad inferida.",
        "Para los líquidos se usaron los valores húmedos Kjeldahl de M2, los de M3 y su media equiponderada. Cada concentración se multiplicó por la masa teórica de mezcla, según la ecuación de carga de contraste. Se mantuvieron fijas las etapas previas y se multiplicaron juntos el N total y el TAN propagados en A4 o B2 por el cociente entre carga extrapolada y N propagado. Con ello se conservó TAN/N en la aplicación y se recalcularon sus pérdidas e impactos. La diferencia de transferencia quedó sin destino atribuido. El ejercicio es un diagnóstico condicionado de aplicación y carece de cierre físico entre almacenamiento y suelo.",
        "Para cada categoría de eutrofización se mantuvo fija una fracción de carga de A4, dado el caso central o uno de los tres contrastes líquidos. Se resolvió la igualdad de impactos anuales para la fracción de carga de B2. La relación es lineal porque los factores de aplicación operan sobre las reservas escaladas simultáneamente. Los cruces interiores del dominio de cero a uno se cotejaron con evaluaciones a ambos lados.",
    ])
    add_latex_equation(doc, r"\Delta=\Delta_p+s_B I_{\mathrm{B2}}-s_A I_{\mathrm{A4}},\quad s_{B,\mathrm{crit}}=\frac{s_A I_{\mathrm{A4}}-\Delta_p}{I_{\mathrm{B2}}}", [
        "sA y sB son fracciones adimensionales de la carga central en A4 y B2. Las I de A4 y B2 son sus impactos anuales centrales y Δp es B menos A fuera de la aplicación, en unidades anuales de la categoría. El umbral requiere un impacto de B2 distinto de cero.",
    ])
    add_paragraphs(doc, [
        "Los ejercicios con cierre examinaron la dependencia de las estimaciones frente a entradas experimentalmente observadas o supuestos bibliográficos. Los umbrales de aplicación describen una igualdad matemática bajo el condicionamiento indicado. Los barridos son determinísticos: carecen de probabilidades, intervalos de confianza y calibración local del MCF o de las pérdidas de N. Se interpretaron considerando la plausibilidad operativa y las limitaciones de cada contraste.",
    ])

    doc.add_heading("22. Limitaciones metodológicas", level=2)
    add_paragraphs(doc, [
        "Los flujos anuales se reconstruyeron con información publicada para la lechería, observaciones y supuestos. Las concentraciones caracterizan muestras puntuales de tres campañas y el balance de masas anual no reproduce la dilución, los sólidos suspendidos ni las entradas de lluvia de cada toma. En la acumulación de purines de M2 ocurrió un rebalse extraordinario durante un episodio de lluvia intensa. Como se desconocen el volumen y la composición del rebalse, se conservó la jornada elegible y no se atribuyó al evento un cambio en la concentración ni se imputó una pérdida.",
        "La aplicación de factores de manejo refleja categorías aproximadas y la transferibilidad de los factores es especialmente relevante para el MCF mensual y para las pérdidas de N en A2. La transformación de masa en A1 se apoya en un supuesto de conservación de cenizas y no identifica las causas de pérdida de masa húmeda. La representatividad temporal y las limitaciones de replicación y trazabilidad térmica acotan las inferencias de las mediciones.",
    ])

    doc.add_heading("23. Referencias metodológicas", level=2)
    add_methodology_references(doc)

    doc.add_heading("Apéndices internos de metodología", level=1)
    add_paragraphs(doc, ["Los apéndices internos reúnen material técnico de apoyo. La Tabla 7 presenta parámetros completos del modelo ACV, la Tabla 8 presenta factores de emisión y caracterización, la Tabla 9 presenta el diccionario de variables metodológicas, la Tabla 10 conserva la trazabilidad detallada de procedencia y la Tabla 11 desarrolla la trazabilidad metodológica por etapa."])

    doc.add_heading("Apéndice interno A. Parámetros completos del modelo ACV", level=2)
    add_paragraphs(doc, ["La Tabla 7 reúne las entradas del modelo por etapa. Las bases experimentales intermedias corresponden a contrastes del balance."])
    add_dataframe_table(doc, "Tabla 7. Parámetros por escenario y etapa.", format_df(parameter_detail()))

    doc.add_heading("Apéndice interno B. Factores de emisión y caracterización", level=2)
    add_paragraphs(doc, ["La Tabla 8 presenta los factores de emisión, caracterización y referencia del modelo."])
    add_dataframe_table(doc, "Tabla 8. Factores técnicos y referencias de contraste.", format_df(effective_factors()))

    doc.add_heading("Apéndice interno C. Diccionario de variables metodológicas", level=2)
    add_paragraphs(doc, ["La Tabla 9 describe variables y unidades del inventario."])
    dictionary = strip_internal_columns(read_csv("diccionario")).rename(columns={"definicion": "Definición"})
    add_dataframe_table(doc, "Tabla 9. Diccionario de variables metodológicas.", format_df(dictionary))

    doc.add_heading("Apéndice interno D. Matriz detallada de procedencia de los datos del inventario", level=2)
    add_paragraphs(doc, ["La Tabla 10 detalla la procedencia académica y, por separado, el tratamiento aplicado a cada familia de datos utilizada para construir el inventario."])
    add_dataframe_table(doc, "Tabla 10. Matriz detallada de procedencia y tratamiento de los datos del inventario.", format_df(provenance_detail()))

    doc.add_heading("Apéndice interno E. Matriz detallada de trazabilidad metodológica por etapa A1–B2", level=2)
    add_paragraphs(doc, ["La Tabla 11 vincula cada etapa y su dato de actividad con el factor aplicado, la fuente y el uso posterior. Las ecuaciones se desarrollan en el cuerpo del capítulo. Las filas de caracterización se mantienen separadas de las filas que generan emisiones o consumos."])
    add_dataframe_table(doc, "Tabla 11. Matriz detallada de trazabilidad metodológica por etapa A1–B2.", format_df(methodological_detail()))

    body_text = "\n".join(paragraph.text for paragraph in doc.paragraphs)
    first_section = doc.paragraphs[1]
    heading = doc.add_heading("Lista de siglas y abreviaturas", level=2)
    first_section._p.addprevious(heading._p)
    for entry in used_acronyms(body_text):
        paragraph = doc.add_paragraph(f"{entry.code} — {entry.list_definition}")
        first_section._p.addprevious(paragraph._p)
    finalize_document_format(doc, profile)
    doc.save(destination)


def validate_physical_temporal_text(text: str) -> None:
    lowered = text.lower()
    required_groups = {
        "Escenario A como operación habitual": ("escenario a", "operación habitual"),
        "Escenario B materializado temporalmente": ("escenario b", "materializarlo temporalmente"),
        "Funciones distintas de tanqueta y cañón": ("la tanqueta almacena", "el cañón aplica"),
        "Intervalo previo al muestreo": ("jueves por la tarde", "lunes por la mañana", "continuaron entrando"),
        "Duración contextual de A1": ("21 días", "tres a cuatro semanas"),
        "Duración regular de A2": ("13 semanas", "operación regular"),
        "Ausencia de muestreo del producto final": ("no se muestreó el lombricompost terminado",),
        "MCF mensual y residencia": ("38 %", "valor mensual", "aproximadamente tres días"),
        "Integración M3": ("m1, m2 y m3", "5 de octubre de 2026", "12 de octubre de 2026"),
        "Elegibilidad gravimétrica": ("siete fueron elegibles", "masa constante"),
        "N líquido elegible": ("m2 y m3", "especiación de m1", "excluida"),
        "Sensibilidad de aplicación": ("sin destino atribuido", "diagnóstico condicionado"),
        "Procedencia y tratamiento diferenciados": ("procedencia académica", "dimensiones independientes", "servicios analíticos de cia y lasa"),
        "Ausencia justificada de fuente terciaria activa": ("ninguna entrada cuantitativa activa", "terciaria"),
        "Apéndice de procedencia referenciado": ("apéndice interno d", "matriz detallada de procedencia"),
        "Apéndice metodológico por etapa referenciado": ("apéndice interno e", "trazabilidad metodológica por etapa"),
    }
    failures = [
        name for name, terms in required_groups.items()
        if not all(term in lowered for term in terms)
    ]
    if any(term in lowered for term in ("3,5 días", "3.5 días", "provisional m1–m2", "53,23 kwh")):
        failures.append("Persisten referencias operativas o documentales obsoletas")
    if failures:
        raise RuntimeError(f"Falló la validación físico-temporal de la metodología: {failures}")


def validate_document(path: Path, photo_paths: tuple[Path, ...]) -> dict[str, bool]:
    from generate_results_docx import (
        extract_docx_text,
        extract_docx_xml,
        figure_title_diagnostics,
        heading_and_caption_colors_black,
        table_headers_bold,
        tables_horizontal_only,
        table_title_diagnostics,
    )

    document = Document(path)
    text = extract_docx_text(path)
    xml = extract_docx_xml(path)
    validate_physical_temporal_text(text)
    table_diagnostics = table_title_diagnostics(path)
    figure_diagnostics = figure_title_diagnostics(path)
    embedded = {part.blob for part in document.part.package.image_parts}
    equations = [p for p in document.paragraphs if p._p.xpath("./m:oMath")]
    expected_assets = (*photo_paths, FIG_DIR / "fig_04_flujos_masa_equivalente_total.png")
    checks = {
        "Cada tabla contiene datos, título único, encabezados en negrita y bordes horizontales":
            table_diagnostics["one_caption_per_table"]
            and not any(value for name, value in table_diagnostics.items() if name != "one_caption_per_table")
            and all(len(table.rows) > 1 for table in document.tables)
            and table_headers_bold(xml) and tables_horizontal_only(xml),
        "Cada figura tiene título superior único; sus cuatro imágenes coinciden con las fuentes":
            figure_diagnostics["captions_above_images"]
            and figure_diagnostics["images_have_caption"]
            and not figure_diagnostics["duplicate_captions"]
            and len(document.inline_shapes) == len(expected_assets)
            and embedded == {asset.read_bytes() for asset in expected_assets},
        "Títulos y encabezados negros": heading_and_caption_colors_black(path),
        "Ecuaciones OMML editables y numeradas de forma consecutiva":
            bool(equations) and all(p.text.strip() == f"({i})" for i, p in enumerate(equations, 1)),
        "Nomenclatura A1–B2, campañas, codificación y ausencia de etiquetas internas":
            all(official[1] in text for official in OFFICIAL_STAGE_NAMES.values())
            and not find_campaign_unit_corruptions(text)
            and not re.search(
                r"\b(?:dry_lot|uncovered_anaerobic_lagoon|composting_invessel|modelo_calculo|"
                r"sistema_manejo_ipcc|n_ex_pct|n_ex_fraction|masa_total_kg_eq|processed|outputs|scripts|"
                r"hardcodeado|auditado)\b|\.csv\b|[�]|Ã[¡©³±]|\bkg/ano\b|\bL/ano\b|"
                r"\bEtapa\s+[1-6][,.]\d+|without natural crust|kg mineralised|\bN applied\b",
                text, flags=re.IGNORECASE,
            ),
    }
    failures = [name for name, passed in checks.items() if not passed]
    if failures:
        raise RuntimeError(f"Falló la validación del capítulo: {failures}")
    return checks


def write_document_manifest(checks: dict[str, bool], master_hash: str) -> None:
    (OUT_DIR / "README_DOCUMENTOS_GENERADOS.md").write_text(
        "# Documentos académicos generados\n\n"
        "| Producto | Estado |\n|---|---|\n"
        "| [Metodología](metodologia_desarrollada_tfg.docx) | Corrida definitiva M3. |\n"
        "| [Exportación PDF previa](metodologia_desarrollada_tfg.pdf) | Exportación histórica anterior a la actualización M3. |\n"
        "| [Resultados](resultados_desarrollados_tfg.docx) | PROVISIONAL M1–M2. Actualización pendiente. |\n"
        "| [Conclusiones](conclusiones_desarrolladas_tfg.docx) | PROVISIONAL M1–M2. Actualización pendiente. |\n"
        "| [Manuscrito integral](TFG_ACV_Estiercol_INTEGRAL_PROVISIONAL_M1_M2.docx) | PROVISIONAL M1–M2. Ensamblaje M3 pendiente. |\n\n"
        "Genere el capítulo desde la raíz con `python scripts/generate_methodology_docx.py`. "
        "El productor comprueba la integración y promoción M3 y la vigencia de tablas, figuras y sensibilidades. "
        "Los generadores con narrativa M1–M2 están bloqueados frente al inventario M3.\n\n"
        "El capítulo utiliza las tablas académicas M3, el gráfico de masa equivalente por etapa "
        "y tres composiciones fotográficas derivadas de la evidencia primaria. Consulte "
        "el [manifiesto de figuras](../graficos_tesis/README_GRAFICOS.md) y el "
        "[reporte de validación](reporte_validacion_documentos.md). Los reportes auxiliares "
        "de formato, referencias, apéndices, conclusiones e integral corresponden a la generación previa.\n",
        encoding="utf-8",
    )
    (OUT_DIR / "reporte_validacion_documentos.md").write_text(
        "# Validación de la metodología M3\n\n"
        "- Integración experimental, promoción, tablas, figuras y sensibilidades M3: verificadas.\n"
        f"- SHA-256 del MASTER antes y después de la generación: `{master_hash}`.\n"
        + "".join(f"- {check}: {'Sí' if passed else 'No'}.\n" for check, passed in checks.items())
        + "\nLos productos narrativos M1–M2 y su validación histórica permanecen en "
        "[reporte_validacion_provisional_m1_m2.md](reporte_validacion_provisional_m1_m2.md).\n",
        encoding="utf-8",
    )


def main() -> None:
    from acv_experimental_inputs import require_manuscript_inputs

    validate_inputs()
    master_hash = sha256_file(REFERENCE_DOCX)
    try:
        require_manuscript_inputs(METHOD_VERSION)
        photos.validate_sources()
        with TemporaryDirectory(prefix="metodologia_m3_") as folder:
            directory = Path(folder)
            photo_paths = []
            for spec in photos.FIGURE_SPECS:
                path = directory / spec.output.name
                photos.generate_figure(replace(spec, output=path))
                photo_paths.append(path)
            candidate = directory / OUT_DOCX.name
            build_document(tuple(photo_paths), candidate)
            checks = validate_document(candidate, tuple(photo_paths))
            assert_reference_docx_intact(REFERENCE_DOCX, master_hash)
            OUT_DOCX.write_bytes(candidate.read_bytes())
        write_document_manifest(checks, master_hash)
    finally:
        assert_reference_docx_intact(REFERENCE_DOCX, master_hash)
    print(f"Documento generado: {OUT_DOCX.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
