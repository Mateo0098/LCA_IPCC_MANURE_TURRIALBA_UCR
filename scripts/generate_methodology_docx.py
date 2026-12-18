from __future__ import annotations

from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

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
PROVISIONAL_LABEL = "PROVISIONAL M1–M2"
PROVISIONAL_NOTE = (
    "Esta versión incorpora las jornadas disponibles M1 y M2. Para los sólidos se utiliza la "
    "integración provisional M1–M2; para el N total de aguas verdes y purines se utiliza "
    "exclusivamente M2 mediante Kjeldahl. La caracterización final se actualizará al incorporar M3."
)
REFERENCE_DOCX = ROOT / "MASTER_escrito" / "TFG_ACV_Estiercol_MASTER.docx"
TABLE_DIR = ROOT / "outputs" / "tablas_tesis"
FIG_DIR = ROOT / "outputs" / "graficos_tesis"
OUT_DIR = ROOT / "outputs" / "documentos_tfg"
OUT_DOCX = OUT_DIR / "metodologia_desarrollada_tfg.docx"
OPERATIVE_PARAMS = ROOT / "Academic_documents" / "references" / "parametros_operativos_sanchez_2026.csv"
MASS_BALANCE = ROOT / "processed" / "masa_total_escenario_etapa.csv"

TABLES = {
    "unidad": TABLE_DIR / "tabla_00_unidad_funcional_y_supuestos.csv",
    "etapas": TABLE_DIR / "tabla_01_etapas_escenarios.csv",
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
    "liquid_slurry": "Sistema de estiércol líquido",
    "liquid_slurry_without_natural_crust": "Almacenamiento líquido sin costra natural",
    "land_application_managed_liquid_slurry": "Aplicación al suelo de estiércol líquido previamente manejado",
    "aerobic_treatment": "Tratamiento aeróbico",
    "composting_intensive": "Compostaje intensivo",
    "composting_pasive": "Compostaje pasivo",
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
    "Factor hardcodeado auditado": "Parámetro o factor auditado",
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
    required = [*TABLES.values(), OPERATIVE_PARAMS, MASS_BALANCE]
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


def add_calculation_framework(df: pd.DataFrame) -> pd.DataFrame:
    """Distingue documentalmente el origen previo del marco de cálculo de cada etapa."""
    out = df.copy()
    frameworks = {
        ("A", 1): "Manejo del estiércol",
        ("A", 2): "Manejo del estiércol",
        ("A", 3): "Manejo del estiércol",
        ("A", 4): "Suelos gestionados",
        ("B", 1): "Manejo del estiércol",
        ("B", 2): "Suelos gestionados",
    }
    out["Marco de cálculo de la etapa"] = [
        frameworks.get((str(row["escenario"]).strip().upper(), int(float(row["etapa"]))), "")
        for _, row in out.iterrows()
    ]
    if "sistema_manejo_ipcc" in out.columns:
        out = out.rename(columns={"sistema_manejo_ipcc": "Sistema de manejo u origen previo"})
    return out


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
        out.insert(min(insert_at, len(out.columns)), "Etapa del sistema", labels)
    return out


def fmt(value, decimals: int = 2) -> str:
    if value == "" or pd.isna(value):
        return ""
    try:
        number = float(value)
        if decimals > 4:
            return significant(number, 4)
        if number != 0 and abs(number) < 10 ** (-decimals):
            return significant(number, 4)
        return fixed(number, decimals)
    except (TypeError, ValueError):
        return clean_text(value)


def format_df(df: pd.DataFrame, decimals: int = 2) -> pd.DataFrame:
    out = combine_stage_columns(df)
    out = out.rename(columns={col: HEADER_REPLACEMENTS.get(str(col), clean_text(col)) for col in out.columns})
    for col in out.columns:
        if str(col).lower() == "etapa":
            out[col] = out[col].map(lambda value: f"Etapa {int(float(value))}" if not pd.isna(value) and str(value) != "" else "")
        elif pd.api.types.is_numeric_dtype(out[col]):
            out[col] = out[col].map(lambda value: fmt(value, decimals))
        else:
            out[col] = out[col].map(clean_text)
    return out


def reference_format():
    ref = Document(str(REFERENCE_DOCX))
    normal = ref.styles["Normal"].font
    font_name = normal.name or "Times New Roman"
    font_size = normal.size or Pt(12)
    section = ref.sections[0]
    margins = {
        "top": section.top_margin,
        "bottom": section.bottom_margin,
        "left": section.left_margin,
        "right": section.right_margin,
    }
    return font_name, font_size, margins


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


def add_dataframe_table(doc: Document, caption: str, df: pd.DataFrame) -> None:
    if caption:
        add_master_caption(doc, clean_text(caption))
    table = doc.add_table(rows=1, cols=len(df.columns))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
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
        tr_pr = row._tr.get_or_add_trPr()
        cant_split = OxmlElement("w:cantSplit")
        tr_pr.append(cant_split)
        if row_index == 0:
            table_header = OxmlElement("w:tblHeader")
            table_header.set(qn("w:val"), "true")
            tr_pr.append(table_header)
    format_table_like_master(table, analyze_master_format(REFERENCE_DOCX))


def add_figure(doc: Document, image: Path, caption: str) -> None:
    if not image.exists():
        return
    add_master_caption(doc, clean_text(caption))
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    run.add_picture(str(image), width=Inches(6.2))


def add_paragraphs(doc: Document, paragraphs: list[str]) -> None:
    for text in paragraphs:
        doc.add_paragraph(clean_text(text), style="Normal")


def add_provisional_identification(doc: Document) -> None:
    marker = doc.add_paragraph()
    marker.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = marker.add_run(PROVISIONAL_LABEL)
    run.bold = True
    for section in doc.sections:
        header = section.header.paragraphs[0]
        header.text = PROVISIONAL_LABEL
        header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph(PROVISIONAL_NOTE, style="Normal")


def add_latex_equation(doc: Document, equation: str, definitions: list[str] | None = None) -> None:
    add_word_equation(doc, equation)
    if definitions:
        for item in definitions:
            doc.add_paragraph(clean_text(item), style="Normal")


def stage_summary() -> pd.DataFrame:
    etapas = apply_official_stage_names(read_csv("etapas"))
    out = etapas[
        ["nombre_escenario", "escenario", "etapa", "tipo_muestra_o_flujo", "sistema_ipcc", "modelo_calculo"]
    ].copy()
    out["Etapa del sistema"] = out.apply(
        lambda row: official_stage_label(row["escenario"], row["etapa"]), axis=1
    )
    return out[
        ["nombre_escenario", "Etapa del sistema", "tipo_muestra_o_flujo", "sistema_ipcc", "modelo_calculo"]
    ].rename(
        columns={
            "nombre_escenario": "Escenario",
            "tipo_muestra_o_flujo": "Material o flujo",
            "sistema_ipcc": "Sistema de manejo asignado",
            "modelo_calculo": "Modelo de estimación",
        }
    )


def model_summary() -> pd.DataFrame:
    params = apply_official_stage_names(read_csv("parametros"))
    subset = params[params["parametro"].isin(["Masa equivalente total", "Nitrogeno total reportado", "Nitrogeno total como fraccion masica", "MCF", "EF3"])]
    pivot = subset.pivot_table(
        index=["escenario", "etapa", "nombre_etapa", "modelo_calculo"],
        columns="parametro",
        values="valor",
        aggfunc="first",
    ).reset_index()
    pivot = pivot.rename(
        columns={
            "escenario": "Escenario",
            "etapa": "Etapa",
            "nombre_etapa": "Nombre de etapa",
            "modelo_calculo": "Modelo",
            "Masa equivalente total": "Masa equivalente (kg eq/año)",
            "Nitrogeno total reportado": "N total reportado (%)",
            "Nitrogeno total como fraccion masica": "Fracción másica de N",
        }
    )
    return pivot


def characterization_summary() -> pd.DataFrame:
    t02 = read_csv("caracterizacion")
    rows = []
    labels = {"Fresh manure": "Estiércol fresco", "Precomposted manure": "Estiércol precompostado"}
    for sample, group in t02.groupby("tipo_muestra", sort=False):
        row = {"Tipo de muestra": labels.get(sample, sample)}
        for _, record in group.iterrows():
            variable = record["variable"]
            unit = record["unidad"]
            if variable == "Humedad":
                row["Humedad (%)"] = record["valor"]
            elif variable == "Materia seca":
                row["Materia seca (%)"] = record["valor"]
            elif variable == "Cenizas":
                row["Cenizas (% base seca)"] = record["valor"]
            elif variable == "Solidos volatiles":
                row["Sólidos volátiles (% base seca)"] = record["valor"]
            elif variable == "Nitrogeno total" and unit == "% N total":
                row["N total (%)"] = record["valor"]
        rows.append(row)
    return pd.DataFrame(rows)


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
        "Nitrogeno total reportado",
        "Nitrogeno total como fraccion masica",
        "Solidos volatiles",
        "Masa equivalente total",
        "MCF",
        "EF3",
    ]
    out = params[params["parametro"].isin(keep)][
        ["escenario", "etapa", "nombre_etapa", "sistema_manejo_ipcc", "parametro", "valor", "unidad"]
    ]
    out = add_calculation_framework(out).rename(
        columns={
            "escenario": "Escenario",
            "etapa": "Etapa",
            "nombre_etapa": "Nombre de etapa",
            "parametro": "Variable principal",
            "valor": "Valor",
            "unidad": "Unidad",
        }
    )
    return out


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
    if "valor" in out.columns:
        out["valor"] = out["valor"].astype(str).str.replace(".", ",", regex=False)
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
    return read_csv("procedencia").rename(
        columns={
            "variable_o_familia": "Variable o familia de variables",
            "etapas": "Etapa(s) donde se usa",
            "valor_o_tipo_informacion": "Valor o tipo de información",
            "procedencia_academica": "Procedencia académica",
            "subtipo_procedencia": "Subtipo de procedencia",
            "tratamiento_tfg": "Tratamiento dentro del TFG",
            "fuente_concreta": "Fuente concreta",
            "uso_metodologico": "Uso metodológico",
        }
    )


def methodological_summary() -> pd.DataFrame:
    return pd.DataFrame(build_methodological_summary_rows()).drop(
        columns=["filas_detalladas"]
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
    return read_csv("trazabilidad_metodologica").rename(
        columns={
            "escenario": "Escenario",
            "etapa": "Etapa del sistema",
            "fase_metodologica": "Fase metodológica",
            "proceso_o_fenomeno_modelado": "Proceso o fenómeno modelado",
            "variable_o_flujo_calculado": "Variable o flujo calculado",
            "identificador_ecuacion": "Ecuación",
            "ecuacion_o_relacion_calculo": "Relación de cálculo",
            "dato_actividad": "Dato de actividad",
            "parametro_o_factor": "Parámetro o factor",
            "procedencia_dato_factor": "Procedencia del dato o factor",
            "fuente_metodologica": "Fuente metodológica",
            "salida_o_uso_posterior": "Salida o uso posterior",
        }
    )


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


def build_document() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = Document()
    profile = set_document_style(doc)
    context = methodology_context()

    doc.add_paragraph(
        "Metodología desarrollada del Análisis de Ciclo de Vida", style="Title"
    )
    add_provisional_identification(doc)

    doc.add_heading("1. Enfoque metodológico general del ACV", level=2)
    add_paragraphs(doc, [
        "El estudio se desarrolló como un Análisis de Ciclo de Vida aplicado al manejo del estiércol bovino en una lechería especializada de Turrialba, Costa Rica. El procedimiento metodológico comprendió la definición de meta y alcance, la construcción del Inventario de Ciclo de Vida, la estimación de emisiones por etapa y la conversión de dichas emisiones a indicadores de impacto ambiental.",
        "El enfoque permitió comparar dos alternativas de manejo bajo una misma unidad funcional, manteniendo la trazabilidad entre mediciones, flujos y ecuaciones. Environmental Footprint 3.1 se aplicó a cambio climático, eutrofización terrestre y eutrofización marina de las emisiones directas.",
    ])

    doc.add_heading("2. Sitio de estudio", level=2)
    add_paragraphs(doc, [
        "El sitio de estudio correspondió a la lechería de la Sede del Atlántico de la Universidad de Costa Rica, ubicada en Turrialba. La evaluación se concentró en el manejo del estiércol fresco, la fracción sólida precompostada, las aguas verdes y los purines generados durante las actividades de ordeño y lavado de las áreas operativas.",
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
        f"El Escenario B fue la alternativa comparativa del ACV, pero no una condición puramente hipotética ni la operación habitual permanente. Para materializarlo temporalmente se suspendió la desviación normal del sólido hacia precomposteo y lombricompostaje, el estiércol paleado se dirigió a la tanqueta y el remanente del piso se incorporó mediante lavado. Así se generaron, acumularon, observaron y muestrearon los purines representativos. El 100 % del estiércol teóricamente depositado, equivalente a aproximadamente {fmt(context['flujo_referencia'], 1)} kg/año, se representó en B1: Almacenamiento de purines y B2: Aplicación de purines en campo de pastoreo.",
        "Las campañas de aguas verdes y purines ocurrieron en momentos diferentes y utilizaron la misma tanqueta; no implicaron la coexistencia simultánea de ambos contenidos. La tanqueta cumplió la función de almacenamiento. El cañón VAIA, accionado por el tractor, cumplió la función distinta de aplicar los efluentes al campo en A4 o B2.",
    ])

    doc.add_heading("5. Fronteras del sistema", level=2)
    add_paragraphs(doc, [
        "La frontera del sistema incluyó las operaciones directamente asociadas con el manejo del estiércol, aguas verdes y purines dentro de la unidad productiva. Para el Escenario A se consideraron las etapas de precomposteo, lombricompostaje, almacenamiento de aguas verdes y aplicación de aguas verdes. Para el Escenario B se consideraron el almacenamiento de purines y su aplicación directa en campo.",
        "Las masas y volúmenes anuales estimados se emplearon para describir la magnitud operacional de las etapas evaluadas. Los flujos considerados para la construcción del inventario se presentan en la Tabla 2, y su distribución operacional se muestra en la Figura M1.",
    ])
    doc.add_heading("6. Etapas del Escenario A", level=2)
    add_paragraphs(doc, [
        "A1: Precomposteo corresponde al manejo inicial de la fracción sólida fresca. Su duración habitual se comunicó como una estimación operativa de aproximadamente 21 días a cerca de un mes, por lo que se describe como tres a cuatro semanas sin atribuir una medición instrumentada a 28 días. A2: Lombricompostaje comienza cuando el material que completó A1 ingresa a las camas y su operación regular dura aproximadamente 13 semanas. Vargas Sarmiento (2023, sección 5.2.2.1, p. 14; sección 6.1.3, p. 25) documentó en el mismo lombricario 13 semanas desde la siembra de las lombrices y para procesar toda la boñiga. Esta referencia respalda A2, pero no se utilizó como confirmación inequívoca de la duración operativa de A1.",
        "Las duraciones de A1 y A2 son consecutivas y contextuales; no se sumaron para atribuirlas a una sola etapa ni se utilizaron para escalar factores IPCC, EMEP/EEA o Komakech. Las muestras sólidas del presente TFG correspondieron a estiércol fresco y estiércol precompostado listo para alimentar las lombrices. No se muestreó el lombricompost terminado y las 13 semanas no describen la edad del material precompostado analizado.",
        "A3: Almacenamiento de aguas verdes corresponde al almacenamiento del efluente generado por el lavado y el arrastre de residuos. Para estimar las emisiones de manejo en esta etapa se utilizó como masa de actividad únicamente el estiércol remanente sometido al sistema, junto con la caracterización química del estiércol fresco y los factores del sistema IPCC seleccionado; el agua de lavado presente físicamente no se sumó como masa de estiércol en esas ecuaciones.",
        "A4: Aplicación de aguas verdes en campos de pastoreo corresponde a la etapa subsecuente de aplicación del efluente al suelo. Su mezcla física integró el agua de lavado y el estiércol remanente incorporado a las aguas verdes. El N total y el nitrógeno amoniacal total aplicados fueron los remanentes propagados desde A3; la caracterización química específica de las aguas verdes se conservó como contraste experimental y no reinicializó las ecuaciones asociadas con suelos gestionados.",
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
        "Para cada flujo se organizaron las variables necesarias para estimar CH₄, N₂O, NH₃, NOx y NO₃⁻, junto con electricidad y diésel. Los resultados de la caracterización fisicoquímica se resumen en la Tabla 1.",
        f"Los parámetros operativos publicados para la misma lechería fueron: peso vivo promedio de {fmt(context['peso_vivo_promedio'], 1)} kg/animal, población media de {fmt(context['poblacion_media'], 0)} vacas en ordeño, permanencia aproximada de {fmt(context['permanencia_sala'], 1)} h/día, recolección de {fmt(context['estiercol_recolectado_animal'], 1)} kg de estiércol fresco/animal, total recolectado de {fmt(context['estiercol_recolectado_anual'], 1)} kg/año y consumo de agua de lavado de {fmt(context['agua_lavado_diaria'], 1)} L/día (Sánchez-Romero y Brenes-Gamboa, 2026). El consumo anual derivado fue {fmt(context['agua_lavado_anual'], 1)} L/año.",
        f"El valor de {fmt(context['estiercol_recolectado_anual'], 1)} kg/año representa el estiércol efectivamente recolectado durante las actividades de ordeño estudiadas; no corresponde a la excreción fisiológica total diaria de los animales.",
    ])
    add_dataframe_table(doc, "Tabla 1. Caracterización fisicoquímica de los materiales analizados.", format_df(characterization_summary(), decimals=3))
    add_dataframe_table(doc, "Tabla 2. Flujos considerados para el inventario de ciclo de vida.", format_df(flow_summary(), decimals=3))
    add_figure(doc, FIG_DIR / "fig_04_flujos_masa_equivalente_total.png", "Figura M1. Masa equivalente total por etapa y escenario.")

    doc.add_heading("9. Muestreo y análisis de laboratorio", level=2)
    add_paragraphs(doc, [
        "De acuerdo con el diseño previsto en el documento maestro, el muestreo se orientó a caracterizar los materiales que intervienen en las etapas del sistema evaluado mediante jornadas distribuidas durante el periodo de estudio. Para la fracción sólida se consideraron muestras de estiércol fresco y material precompostado, mientras que para la fracción líquida se consideraron aguas verdes y purines.",
        "Las determinaciones gravimétricas se realizaron en el Laboratorio de Bioenergía de la Escuela de Ingeniería de Biosistemas de la Universidad de Costa Rica. En M1 se obtuvieron, para cada material sólido, dos muestras compuestas analizadas por el Laboratorio de Bioenergía y otras dos muestras compuestas independientes destinadas al laboratorio externo: LASA para el estiércol fresco y CIA para el precompostado. En M2 se obtuvieron tres muestras compuestas por material sólido; el Laboratorio de Bioenergía efectuó tres réplicas gravimétricas de cada muestra y el remanente de esas mismas muestras se remitió a LASA o CIA. Por tanto, los conjuntos físicos de M1 fueron disjuntos entre laboratorios, mientras que en M2 la identidad de las muestras fue compartida.",
        "En M1, el muestreo de estiércol fresco se realizó el 10 de noviembre de 2025; LASA recibió las muestras el 11 de noviembre, efectuó el análisis del 13 al 14 de noviembre y emitió el informe el 19 de noviembre. Las fotografías documentan trabajo en el Laboratorio de Bioenergía entre el 10 y el 11 de noviembre. En M2, las fotografías registran preparación de campo el 20 de julio de 2026 y trabajo en el Laboratorio de Bioenergía el 21 de julio; LASA recibió el estiércol fresco el 23 de julio, efectuó el análisis entre el 24 de julio y el 4 de agosto y emitió el informe el 5 de agosto. Las fechas de recepción y emisión de los informes CIA se conservaron como fechas administrativas y no se utilizaron para inferir fechas de muestreo o análisis.",
        "La jerarquía estadística fue réplica analítica, muestra compuesta, promedio de jornada e integración entre jornadas. Las réplicas no se trataron como observaciones temporales independientes y M1 y M2 recibieron igual peso temporal.",
        "Esta versión metodológica corresponde a la integración provisional de M1 y M2. La jornada M3 permanece pendiente y su incorporación actualizará la caracterización final.",
        "Antes de cada campaña de muestreo líquido, la tanqueta se vació el jueves por la tarde y se dejó acumular material hasta el lunes por la mañana. Durante ese intervalo de acumulación previo al muestreo continuaron entrando materiales y ocurrieron dos lavados; por tanto, no se trató de una carga cerrada ni de un ensayo de almacenamiento estático. Las campañas de aguas verdes y purines se realizaron por separado.",
        "Las muestras sólidas permitieron determinar contenido de agua, materia seca, cenizas, sólidos volátiles y nitrógeno total; las muestras líquidas se utilizaron principalmente para representar el contenido de nitrógeno total y los flujos asociados al almacenamiento y aplicación en campo. Los resultados resumidos de caracterización se presentan en la Tabla 1 y los flujos utilizados para el inventario en la Tabla 2.",
        "La materia seca y los sólidos volátiles se emplearon para representar la fracción orgánica disponible en las estimaciones de CH4. El nitrógeno total se utilizó en la estimación de N2O, NH3 y NO3, según la alternativa de manejo correspondiente. Los parámetros principales utilizados para la estimación de emisiones se muestran en la Tabla 3.",
    ])

    doc.add_heading("10. Organización y procesamiento de datos", level=2)
    add_paragraphs(doc, [
        "Los datos obtenidos fueron organizados de acuerdo con el escenario de manejo, la etapa del sistema, el tipo de material y la variable medida. Esta organización permitió mantener la trazabilidad entre las mediciones de laboratorio, los flujos del inventario y las ecuaciones de estimación de emisiones.",
        "Posteriormente, las variables de laboratorio fueron transformadas en fracciones o masas equivalentes según la unidad requerida por cada ecuación. Los parámetros principales empleados en este proceso se presentan en la Tabla 3.",
        "La información completa de los parámetros utilizados en el modelo se presenta en el Apéndice interno A, Parámetros completos del modelo ACV.",
    ])
    add_dataframe_table(doc, "Tabla 3. Parámetros principales del modelo de estimación de emisiones.", format_df(parameter_long_summary(), decimals=4))

    doc.add_heading("10.1 Fuentes y levantamiento del inventario", level=3)
    add_paragraphs(doc, [
        "El Inventario de Ciclo de Vida se construyó combinando la caracterización experimental de los materiales, las observaciones y los registros operativos de la finca, datos previamente publicados para la misma lechería, factores metodológicos oficiales o procedentes de literatura, supuestos explícitos y transformaciones reproducibles realizadas en el flujo de cálculo.",
        "La procedencia académica y el tratamiento del dato se registraron como dimensiones independientes. Se consideraron mediciones experimentales los resultados obtenidos específicamente de las muestras del TFG, incluidos los servicios analíticos de CIA y LASA. Las características verificadas presencialmente, como la potencia nominal indicada en la placa de la bomba, se clasificaron como observaciones directas.",
        "Los parámetros operativos para los cuales no se disponía de mediciones instrumentales o registros documentales suficientes se obtuvieron mediante consultas presenciales con Saúl Brenes Gamboa, administrador y responsable académico de la lechería. Cuando fue necesario, él consultó al personal encargado de las operaciones habituales y comunicó al investigador las estimaciones obtenidas. Los valores se incorporaron como información operativa primaria aproximada, no como entrevistas formales ni mediciones directas de Saúl o de los operarios.",
        "Los datos publicados para la misma lechería, las guías oficiales y la literatura científica se clasificaron como información secundaria. La eficiencia de la bomba de 0,80 y el consumo de diésel de 3 L/h se conservaron como supuestos del estudio, no como datos comunicados por el informante. Los 686,5 L/día de agua de lavado procedieron de Sánchez-Romero y Brenes-Gamboa (2026), mientras que la potencia nominal de 1,5 kW se observó en la placa del equipo.",
        f"El flujo común de aproximadamente {fmt(context['flujo_referencia'], 1)} kg de estiércol fresco/año fue un resultado calculado. Sánchez-Romero y Brenes-Gamboa (2026) aportaron una masa viva media de {fmt(context['peso_vivo_promedio'], 1)} kg/animal, {fmt(context['poblacion_media'], 0)} animales, {fmt(context['permanencia_sala'], 1)} h/día de permanencia, {fmt(context['estiercol_recolectado_animal'], 1)} kg/animal recolectados y {fmt(context['estiercol_recolectado_anual'], 1)} kg/año recolectados. El TFG adoptó por separado el límite inferior de {fmt(100 * context['fraccion_generacion_diaria'], 0)} % de la masa viva por día del intervalo bibliográfico citado por esos autores. La generación diaria se prorrateó por {fmt(context['permanencia_sala'], 1)}/24; la fracción recolectada se obtuvo al comparar el depósito teórico por animal con la masa recolectada, y el total depositado anual se estimó dividiendo la masa anual recolectada entre esa fracción. La publicación no reportó directamente el resultado calculado.",
        "La categoría terciaria se reservó para compilaciones empleadas principalmente como apoyo contextual o para localizar fuentes; ninguna entrada cuantitativa activa del inventario requirió esa clasificación. Del mismo modo, medido, observado, publicado, supuesto, calculado, integrado, propagado, factor metodológico y factor de caracterización describen el tratamiento del dato y no reemplazan su procedencia.",
        "La Tabla 4 resume seis macrofamilias de información y su función metodológica. La matriz completa de 15 familias, con etapas, subtipo, fuente concreta y uso, se presenta en el Apéndice interno D, Matriz detallada de procedencia de los datos del inventario.",
    ])
    add_dataframe_table(doc, "Tabla 4. Procedencia y tratamiento de las familias de datos del inventario.", format_df(provenance_summary()))

    add_paragraphs(doc, [
        "La lógica metodológica se organizó además por etapa para mostrar, sin reconstruir el modelo, la relación entre proceso, dato de actividad, ecuación vigente, fuente y uso posterior. La Tabla 5 sintetiza las seis etapas obligatorias; la matriz completa se presenta en el Apéndice interno E, Matriz detallada de trazabilidad metodológica por etapa A1–B2.",
        "La matriz distingue la generación del inventario de su caracterización: primero se obtienen emisiones o consumos y, únicamente después, los flujos elementales compatibles se multiplican por factores de Environmental Footprint 3.1 para producir indicadores. El factor agregado del Instituto Meteorológico Nacional para electricidad conserva su tratamiento separado.",
    ])
    add_dataframe_table(doc, "Tabla 5. Síntesis de la trazabilidad metodológica por etapa A1–B2.", format_df(methodological_summary()))

    doc.add_heading("11. Cálculo de humedad y materia seca", level=2)
    add_paragraphs(doc, ["Para cada réplica se registró la masa de un recipiente limpio, seco y vacío y se añadieron aproximadamente 10 g de muestra fresca. Después del secado a 105 °C durante 16 h, el recipiente se enfrió en desecador y se pesó nuevamente. La materia seca se calculó a partir de la masa remanente por diferencia y la humedad como la fracción de agua removida. Estas determinaciones gravimétricas del Laboratorio de Bioenergía son independientes del acondicionamiento aplicado por el CIA para el análisis elemental."])
    add_latex_equation(doc, r"MS(\%) = \frac{m_{\mathrm{seca}}}{m_{\mathrm{fresca}}} \times 100", ["Donde: MS = materia seca, %; m_seca = masa posterior al secado, g; m_fresca = masa fresca inicial, g."])
    add_latex_equation(doc, r"Humedad(\%) = \frac{m_{\mathrm{fresca}} - m_{\mathrm{seca}}}{m_{\mathrm{fresca}}} \times 100")

    doc.add_heading("12. Cálculo de cenizas y sólidos volátiles", level=2)
    add_paragraphs(doc, ["Se transfirió aproximadamente 1 g del material seco a un crisol limpio, seco y previamente pesado. Después de registrar la masa del crisol con la porción seca, la muestra se incineró en mufla a 575 °C durante 4 h, se enfrió en desecador y se efectuó la pesada final. Las cenizas se determinaron como la fracción mineral remanente y los sólidos volátiles como la fracción de la materia seca perdida durante la incineración."])
    add_latex_equation(doc, r"Cenizas(\%) = \frac{m_{\mathrm{cenizas}}}{m_{\mathrm{seca}}} \times 100", ["Donde: m_cenizas = masa remanente después de calcinación, g."])
    add_latex_equation(doc, r"SV(\%) = \frac{m_{\mathrm{seca}} - m_{\mathrm{cenizas}}}{m_{\mathrm{seca}}} \times 100", ["Donde: SV = sólidos volátiles, %."])

    doc.add_heading("13. Procesamiento de nitrógeno total", level=2)
    add_paragraphs(doc, [
        "El nitrógeno total reportado en porcentaje se convirtió a fracción másica según la función metodológica de cada frontera. Para el estiércol fresco analizado por LASA mediante Kjeldahl, así como para aguas verdes y purines, se conservó el tratamiento directo sobre la muestra o alícuota analizada, sin multiplicar por materia seca.",
        "En el precompostado, el CIA determinó N por Dumas sobre muestra seca o acondicionada a 80 °C durante 48 h. Este procedimiento fue distinto de la gravimetría del Laboratorio de Bioenergía a 105 °C durante 16 h. El porcentaje integrado de N se convirtió a base húmeda con la materia seca gravimétrica exclusivamente para construir la referencia experimental de A2. El acondicionamiento CIA no se utilizó para reconstruir humedad ni se corrigieron posibles pérdidas de N durante esa preparación.",
        "La referencia experimental del precompostado no reinicializó el balance productivo de A2. El N total y el nitrógeno amoniacal total de entrada a A2 fueron los remanentes propagados desde A1. El carbono y la relación C/N se conservaron únicamente como caracterización descriptiva, sin conversión a base húmeda ni participación en el ACV.",
        "La definición académica de las variables empleadas en esta sección y en las demás ecuaciones se reúne en el Apéndice interno C, Diccionario de variables metodológicas.",
    ])
    add_latex_equation(doc, r"n_{\mathrm{ex,fraction}} = \frac{n_{\mathrm{ex,pct}}}{100}", ["Donde: n_ex,pct = nitrógeno total reportado en porcentaje, %; n_ex,fraction = fracción másica de nitrógeno, kg N/kg muestra."])
    add_latex_equation(doc, r"N_{\mathrm{fraction,wet,A2}} = \frac{n_{\mathrm{ex,pct,A2}}}{100} \times \frac{MS_{\mathrm{A2}}}{100}", ["Donde: N_fraction,wet,A2 = fracción de N de la referencia experimental, kg N/kg de precompostado húmedo; n_ex,pct,A2 = concentración analítica integrada de N del material preparado/seco, %; MS_A2 = materia seca gravimétrica integrada del TFG, % de la masa húmeda."])
    add_latex_equation(doc, r"N_{\mathrm{total}} = m_{\mathrm{flujo}} \times n_{\mathrm{ex,fraction}}", ["Donde: N_total = masa de nitrógeno en el flujo, kg N; m_flujo = masa del flujo correspondiente, kg."])

    doc.add_heading("14. Trazabilidad de masa seca mediante conservación de cenizas", level=2)
    add_paragraphs(doc, [
        "Para mantener la trazabilidad de la fracción sólida entre el estiércol fresco y el material precompostado, se aplicó el supuesto de conservación de cenizas. Bajo este supuesto, la fracción mineral del material se considera una referencia conservativa que permite estimar la masa seca remanente después del proceso de precompostaje.",
        "De esta forma, la variación en el contenido de cenizas en base seca se utilizó para relacionar la masa seca inicial del estiércol fresco con la masa seca equivalente del material precompostado.",
    ])
    add_latex_equation(doc, r"m_{\mathrm{cenizas,fresco}} = m_{\mathrm{MS,fresco}} \times f_{\mathrm{cenizas,fresco}}")
    add_latex_equation(doc, r"m_{\mathrm{MS,precompostado}} = \frac{m_{\mathrm{cenizas,fresco}}}{f_{\mathrm{cenizas,precompostado}}}")
    add_latex_equation(doc, r"F_{\mathrm{MS,remanente}} = \frac{m_{\mathrm{MS,precompostado}}}{m_{\mathrm{MS,fresco}}} = \frac{f_{\mathrm{cenizas,fresco}}}{f_{\mathrm{cenizas,precompostado}}}", ["Donde: m_MS,fresco = masa seca inicial del estiércol fresco; m_MS,precompostado = masa seca equivalente del material precompostado; f_cenizas,fresco = fracción de cenizas del estiércol fresco en base seca; f_cenizas,precompostado = fracción de cenizas del material precompostado en base seca; F_MS,remanente = factor de masa seca remanente."])
    add_latex_equation(doc, r"R_{j}=\frac{f_{\mathrm{MS,fresco},j}\,f_{\mathrm{cenizas,fresco},j}}{f_{\mathrm{MS,precompostado},j}\,f_{\mathrm{cenizas,precompostado},j}};\quad \widehat m_{\mathrm{húmeda,A2}}=m_{\mathrm{húmeda,A1}}\,\overline R", ["Donde: R_j = razón estimada de masas húmedas en la jornada j, kg/kg; las fracciones de materia seca se refieren a masa húmeda y las de cenizas a materia seca; la barra representa la media de los factores de las jornadas elegibles con igual peso temporal. El sombrero identifica una masa inferida, no pesada a la salida de A1."])
    add_paragraphs(doc, [
        "La conservación de cenizas es un supuesto de trazador: presupone que el material comparado representa la misma corriente y que no entra ni sale ceniza mineral. Cada razón se calculó con los promedios de la jornada antes de integrar las razones. La masa anual estimada a la entrada de A2 no es una medición de salida de A1; tampoco se exige que la razón integrada conserve exactamente las cenizas al combinarla con concentraciones integradas por separado.",
        "La disminución estimada de masa húmeda no identifica por sí misma evaporación, degradación de sólidos, emisiones gaseosas ni drenaje. Se midió la humedad de muestras de estiércol fresco y precompostado, pero no los caudales de agua añadida, evaporada o drenada ni la masa de los sólidos perdidos entre ambas fronteras. Por ello no se cerró un balance cuantitativo de agua. El agua de lavado cuantificada corresponde a la ruta de aguas verdes y no se asignó a A1 ni a A2; la ausencia de riego regular observada en A2 tampoco equivale a demostrar un flujo de agua nulo.",
        "La masa húmeda inferida sirve como base de actividad del metano de manejo y del factor de amoníaco de A2 expresado por masa de residuo entrante. El N total y el nitrógeno amoniacal total de A2 proceden del balance secuencial de A1, con pérdidas de N definidas por sus mecanismos específicos. La concentración analítica del precompostado multiplicada por la masa inferida constituye solo un contraste experimental independiente.",
    ])

    doc.add_heading("15. Construcción de flujos del inventario", level=2)
    add_paragraphs(doc, [
        "Los flujos del inventario se construyeron a partir de los parámetros operativos publicados para la lechería, el supuesto conservador adoptado para estimar el estiércol depositado durante la permanencia en sala y las masas o volúmenes asociados a cada etapa.",
        "Sánchez-Romero y Brenes-Gamboa (2026) citan un intervalo bibliográfico según el cual una vaca lechera puede producir diariamente estiércol equivalente a 7–10 % de su peso vivo. El presente TFG adoptó deliberadamente el límite inferior de 7 % como supuesto conservador, con el fin de evitar sobreestimar una fracción que no fue medida directamente. Por tanto, el 7 % no se atribuyó a una medición realizada por esos autores.",
        f"La generación teórica diaria se estimó como {fmt(context['peso_vivo_promedio'], 1)} × 0,07 = {fmt(context['generacion_teorica_diaria'], 3)} kg/animal/día. Para una permanencia de {fmt(context['permanencia_sala'], 1)} h/día, el depósito teórico fue {fmt(context['generacion_teorica_diaria'], 3)} × ({fmt(context['permanencia_sala'], 1)}/24) = {fmt(context['deposito_durante_permanencia'], 6)} kg/animal. Al descontar los {fmt(context['estiercol_recolectado_animal'], 1)} kg/animal recolectados, el remanente estimado fue {fmt(context['remanente_animal'], 6)} kg/animal.",
        f"La fracción remanente se calculó como {fmt(context['remanente_animal'], 6)}/{fmt(context['deposito_durante_permanencia'], 6)} = {fmt(context['fraccion_remanente'], 12)}, equivalente a {fmt(100 * context['fraccion_remanente'], 1)} %. La fracción recolectada fue {fmt(100 * context['fraccion_recolectada'], 1)} %. El {fmt(100 * context['fraccion_remanente'], 1)} % constituye una estimación derivada mediante balance y no una medición directa.",
        f"A partir del total recolectado publicado y de la fracción recolectada se obtuvo un total teóricamente depositado de {fmt(context['total_depositado_anual'], 6)} kg/año y un remanente de {fmt(context['remanente_anual'], 6)} kg/año. En el Escenario A, el total se dividió entre la ruta sólida y las aguas verdes; en el Escenario B, el total ingresó al sistema de purines.",
        "La equivalencia operativa de 1 L de agua igual a 1 kg equivalente se utilizó para integrar flujos líquidos y sólidos en una base común de inventario. Los flujos anuales estimados se reportan como magnitud operacional y no sustituyen la unidad funcional del ACV.",
        "La masa equivalente total de las etapas de aplicación no corresponde únicamente al volumen del componente líquido expresado como kg equivalente. En estas etapas se integran también las fracciones de estiércol asociadas al flujo aplicado. Por ello, aun cuando se empleó la equivalencia 1 L de agua = 1 kg para el componente líquido, la masa equivalente total representa la suma del componente líquido y la fracción de estiércol correspondiente a la etapa. En A4, esta fracción corresponde al estiércol remanente derivado del balance entre la masa teóricamente depositada en sala y la masa recolectada; en B2, corresponde al total anual de estiércol teóricamente depositado e integrado al purín aplicado en campo.",
    ])

    doc.add_heading("16. Normalización respecto a la unidad funcional", level=2)
    add_paragraphs(doc, [
        "La normalización consistió en expresar los impactos respecto a la unidad funcional del estudio: 1 kg de estiércol fresco manejado. Esta referencia permitió comparar los escenarios A y B bajo una base común.",
        f"Los resultados anualizados describen la magnitud operacional asociada al flujo común de aproximadamente {fmt(context['flujo_referencia'], 1)} kg/año, pero no constituyen la unidad funcional. El indicador normalizado se obtuvo al dividir cada impacto anual entre dicho flujo de referencia.",
    ])

    doc.add_heading("17. Aplicación de ecuaciones IPCC", level=2)
    add_paragraphs(doc, [
        "Las ecuaciones IPCC se aplicaron por etapa según el sistema de manejo asignado. Las vías consideradas incluyeron emisiones de CH4 por manejo de estiércol, N2O directo, pérdidas por volatilización y lixiviación, N2O indirecto y emisiones asociadas con suelos gestionados.",
        "Para representar A2: Lombricompostaje se seleccionó la categoría Composting – Passive Windrow de las Directrices del IPCC, por constituir la aproximación disponible más cercana a las condiciones operativas del sistema estudiado. El proceso se desarrolla con material sólido y no corresponde a un reactor cerrado; tampoco utiliza aireación forzada ni volteo mecánico intensivo diario. La actividad y el desplazamiento de las lombrices, sin embargo, contribuyen a la movilización y aireación no intensiva del sustrato.",
        "En A2 se adoptó una fracción de pérdida de N por lixiviación igual a cero como parámetro específico del sistema, sin alterar el valor genérico de la categoría Composting – Passive Windrow. Vargas Sarmiento (2023), en un ensayo efectuado en el mismo lombricario de la UCR Sede del Atlántico, documentó infraestructura bajo techo y camas construidas completamente con piso y paredes de cemento, sin drenajes; indicó además que la ausencia de drenajes dificultaba el escurrimiento del exceso de agua aplicado durante el riego experimental destinado a mantener la humedad objetivo.",
        "De manera separada, las observaciones directas efectuadas durante las giras de campo del presente TFG confirmaron que las camas se encontraban bajo techo, sin exposición directa a la precipitación, y que la adición regular de agua no constituía una práctica operacional habitual. Con base en la exclusión de lluvia directa, la impermeabilización de las camas, la ausencia de drenaje y la ausencia observada de riego operacional regular, no se modeló una pérdida de N hacia el ambiente por lixiviación durante A2. Este supuesto representa la ausencia de una salida significativa de N por esa vía y no niega que pueda ocurrir movimiento de agua dentro del sustrato.",
        "A3: Almacenamiento de aguas verdes y B1: Almacenamiento de purines se representaron como almacenamiento de estiércol líquido sin costra natural. La operación habitual se caracterizó por un vaciado de la tanqueta aproximadamente cada tres días. Esta frecuencia operativa sustenta la anualización de los consumos y no se reemplazó por el intervalo jueves–lunes empleado para preparar las muestras líquidas.",
        "Para ambas etapas se utilizó un MCF de 38 % como aproximación conservadora del IPCC para clima tropical húmedo. El valor procede de la categoría tabulada de un mes y no corresponde a una medición específica del MCF para tres días ni se transformó como 38 % × 3/30. EF3 permaneció en cero y no se representó lixiviación sistemática. La mineralización previa del 10 % del N orgánico se mantuvo como aproximación EMEP por defecto y tampoco se escaló linealmente por la residencia. El tiempo físico de operación, el intervalo de acumulación previo al muestreo y la duración tabulada de la aproximación son conceptos distintos.",
        "La capacidad máxima de producción de metano se fijó en B₀ = 0,24 m³ CH₄/kg SV, valor por defecto del IPCC 2019 para ganado lechero de sistemas de alta productividad en otras regiones y no medición local. La evidencia histórica publicada del mismo Módulo Lechero por Conejo-Morales y WingChing-Jones (2020) respalda esa clasificación frente a la alternativa de baja productividad, sin atribuir al hato de 2026 los rendimientos históricos ni interpretar el artículo como una medición de B₀. El factor 0,67 kg CH₄/m³ procede de la ecuación 10.23 del IPCC. AWMS = 1 se aplica a la corriente ya asignada a cada etapa y no al estiércol total de la finca.",
        "A4: Aplicación de aguas verdes en campos de pastoreo recibió exactamente el N total y el TAN remanentes de A3; B2: Aplicación de purines en campo de pastoreo recibió las reservas correspondientes de B1. Ambas etapas representan aplicación al suelo de estiércol líquido previamente manejado y no deposición directa por animales durante pastoreo. Las mediciones intermedias se conservaron como referencias experimentales, sin reinicializar el balance secuencial.",
        "Para la trazabilidad de la aplicación, el N retornado según EMEP se definió como el N aplicado menos el NH3-N volatilizado durante la aplicación. Esta variable no descuenta NOx-N, N2O-N directo ni lixiviación o escorrentía. De forma separada, el balance secuencial calculó el N residual del suelo después de descontar NH3-N, NOx-N, N2O-N directo y N lixiviado o escurrido; esta última es una variable contable de cierre y no una definición oficial EMEP o IPCC.",
        "A2: Lombricompostaje utilizó una arquitectura híbrida explícita y trazable. La categoría IPCC Composting – Passive Windrow se adoptó como aproximación metodológica para estimar CH₄ y N₂O directo. La fracción de lixiviación se estableció en cero como parámetro específico de las condiciones operativas modeladas, sin afirmar imposibilidad física universal. La fracción IPCC de volatilización se conservó únicamente como referencia de orden de magnitud y no generó una emisión adicional. Esta arquitectura constituye una decisión metodológica vigente y no la aplicación íntegra de una sola guía.",
        "La especiación del N de A2 combinó fuentes metodológicas. El NH₃ se estimó con el factor de 12,8 g NH₃ por Mg de residuo orgánico de entrada de Komakech et al. (2016), aplicado una sola vez a la masa húmeda inferida que ingresa a A2. El artículo obtuvo ese factor para reactores pequeños en Kampala, con residuo predominantemente ganadero, a partir de concentraciones gaseosas medidas y un flujo de aire estimado mediante el índice respirométrico dinámico; su transferencia al sistema de Turrialba se clasificó como aproximación experimental aprobada y extrapolación con limitaciones. El denominador se interpretó como masa húmeda de entrada porque el estudio formuló su unidad funcional y balance por tonelada de residuo o estiércol húmedo, aunque la expresión puntual del factor utiliza solamente el término residuo biológico. NO-N y N₂-N conservaron factores EMEP/EEA de almacenamiento sólido como aproximaciones metodológicas aprobadas provisionalmente ante la ausencia de una categoría específica de lombricompostaje. El factor de N₂-N de 0,300 kg/kg TAN se mantuvo como fuente importante de incertidumbre de representatividad, sin tratarlo como error ni sustituirlo por una relación IPCC N₂:N₂O.",
        "Los factores de emisión y caracterización empleados en estas estimaciones se detallan en el Apéndice interno B, Factores de emisión y caracterización.",
    ])

    doc.add_heading("18. Estimación de emisiones", level=2)
    add_paragraphs(doc, [
        "Las emisiones se estimaron por escenario, etapa y sustancia mediante un balance secuencial en kg N/año. El N total constituye la reserva física principal y el nitrógeno amoniacal total (TAN) una subreserva, sujeta en todo momento a 0 ≤ TAN ≤ N total. En las fronteras de estiércol fresco se utilizó TAN/N = 0,60 para vaca lechera (EMEP/EEA, 2023).",
        "Las pérdidas de NH₃-N, NOx-N y N₂-N definidas por EMEP redujeron TAN y N total. El N₂O-N directo y las pérdidas hídricas definidas por IPCC redujeron N total una sola vez, sin reducir automáticamente TAN. El N₂ se mantuvo como término físico de cierre y no se caracterizó en la evaluación de impactos.",
        "En A1 se aplicaron los factores EMEP de almacenamiento sólido sobre TAN. El drenaje de A1 redujo el N total y llegó primero al suelo; solamente la fracción posteriormente lixiviada o escurrida desde el suelo originó NO₃⁻. En A2, el NH₃ se calculó con la aproximación experimental de 12,8 g NH₃ por Mg de residuo orgánico húmedo de entrada (Komakech et al., 2016), mientras NO y N₂ utilizaron los factores EMEP sólidos como aproximación ante la ausencia de una categoría explícita de lombricompostaje.",
        "El uso consecutivo de factores en A1 y A2 no duplicó el mismo N: A2 recibió el N total y la reserva residual de TAN a la salida de A1. Las duraciones específicas de ambas etapas introducen incertidumbre de representatividad temporal y de transferencia de las aproximaciones, pero no justifican un escalado lineal ni demuestran doble conteo.",
        "En A3 y B1, la mineralización EMEP aumentó el TAN disponible antes de calcular NH₃-N, NO-N y N₂-N. En A4 y B2, NH₃-N se calculó como 0,55 kg NH₃-N por kg TAN aplicado; el NOx se reportó como NO₂ con 0,04 kg NO₂ por kg N aplicado y se convirtió a NOx-N mediante 14/46 para el balance.",
        "El N₂O indirecto por volatilización se calculó exclusivamente con las especies explícitas NH₃-N y NOx-N. FracGasMS se conservó solo como referencia de orden de magnitud y no generó una segunda masa física. El nitrato se originó exclusivamente en rutas hídricas justificadas y el N₂O indirecto asociado no se descontó de la masa de NO₃⁻ inventariada.",
        "Los factores de caracterización empleados para convertir emisiones en indicadores de impacto se presentan en la Tabla 6.",
    ])

    add_latex_equation(doc, r"TAN_{fresco} = 0{,}60 \times N_{total,fresco}", ["Donde: TAN_fresco = nitrógeno amoniacal total en la frontera fresca, kg N/año; N_total,fresco = nitrógeno total del estiércol fresco, kg N/año."])
    add_latex_equation(doc, r"N_{precursor,vol} = N_{NH_3} + N_{NO_x}")
    add_latex_equation(doc, r"N_{N_2O,ind,vol} = N_{precursor,vol} \times EF_4")
    add_latex_equation(doc, r"N_{lix,esc} = N_{aplicado} \times FracLEACH")
    add_latex_equation(doc, r"m_{NO_3^-} = N_{lix,esc} \times \frac{62}{14}")
    add_latex_equation(doc, r"N_{N_2O,ind,lix} = N_{lix,esc} \times EF_5")
    add_latex_equation(doc, r"m_{NH_3} = N_{NH_3} \times \frac{17}{14}")
    add_latex_equation(doc, r"N_{NO_x} = m_{NO_2} \times \frac{14}{46}")

    doc.add_heading("19. Evaluación de impacto de ciclo de vida", level=2)
    add_paragraphs(doc, [
        "La evaluación de impacto aplicó Environmental Footprint 3.1 a las emisiones directas. El cambio climático se expresó en kg CO₂-eq, la eutrofización terrestre en mol N-eq y la eutrofización marina en kg N-eq; estas categorías no se sumaron entre sí.",
        "El CH₄ del manejo se representó como metano biogénico y el inventario de N₂O se confirmó en kg N₂O, no N₂O-N. NH₃ y NOx como NO₂ se asignaron al aire; NO₃⁻ se asignó a agua dulce como receptor continental final. Los factores proceden de la tabla oficial EF 3.1 de la Comisión Europea y el JRC.",
        "Los impactos se calcularon primero por etapa y posteriormente se agregaron por escenario. La comparación entre escenarios se realizó con diferencias absolutas y porcentuales entre el Escenario A y el Escenario B.",
        "La bomba Aermotor de 1,5 kW mecánicos se modeló con eficiencia media supuesta de 80 %, 7 min por lavado y dos lavados cada tres días, resultando 53,23 kWh/año en A3 y B1. Para el tractor Massey Ferguson 6711 que acciona el cañón VAIA, operado en 540E, los operarios comunicaron una duración aproximada de 30 min por vaciado, no medida instrumentalmente; el consumo de 3 L diésel/h fue un supuesto del estudio. El resultado fue 182,5 L/año en A4 y B2. La tanqueta almacena y el cañón aplica; los escenarios son alternativos y estos consumos no se dividieron entre ellos.",
        "El patrón operativo observado el 25 de agosto de 2026 se anualizó a 365 días; no constituye una medición instrumental anual continua. Para electricidad se utilizó el factor IMN de consumo de 2025, 0,0415 kg CO₂-eq/kWh, como aproximación temporal del último año disponible; no se utilizó el factor de generación de 2024. La electricidad permanece agregada en CO₂-eq, sin desagregación física ni armonización artificial de potenciales de calentamiento global.",
        "El diésel empleó 2,613 kg CO₂/L, 0,382 g CH₄/L y 0,02442 g N₂O/L del IMN. Para CH₄ y N₂O se adoptó Residencial y agrícola/Diésel como factor sustitutivo sectorial de la operación agrícola con toma de fuerza 540E, no como categoría literal de tractor. Se descartó transporte terrestre sin catalizador porque el transporte vial está fuera de la frontera y no se acreditó esa condición del motor. Las masas se convirtieron a kg y se caracterizaron con EF 3.1: CO₂ fósil = 1, CH₄ fósil = 29,8 y N₂O = 273; el CH₄ biogénico del manejo conserva 27. No se usaron los GWP IMN 1/28/265 para el diésel.",
        "El cambio climático total suma manejo del estiércol, electricidad y combustión de diésel, con factores IMN para recursos energéticos y caracterización EF 3.1 de emisiones elementales. La electricidad atribuye emisiones de generación externa al consumo; no se modelan cadenas completas de producción, refinación, infraestructura y suministro mediante ecoinvent. SimaPro es únicamente una herramienta opcional de verificación independiente de las emisiones elementales EF 3.1. El cañón no recibe energía adicional ni el agua pluvial tratamiento municipal.",
        "La fuente IMN presenta 16.ª edición, 2026 en portada y 15a edición / 2025 en páginas interiores; se conserva esta discrepancia editorial (IMN, pp. 3–4).",
    ])
    add_latex_equation(doc, r"CC_{total}=CC_{manejo}+CC_{electricidad}+CC_{diesel}")
    add_latex_equation(doc, r"CC_{electricidad}=E_{kWh} \times FE_{IMN,consumo,2025}")
    add_latex_equation(doc, r"CC_{diesel}=m_{CO_2,fosil} \times 1 + m_{CH_4,fosil} \times 29{,}8 + m_{N_2O,combustion} \times 273")
    add_dataframe_table(doc, "Tabla 6. Factores de emisión IMN y caracterización EF 3.1.", format_df(characterization_factors(), decimals=4))

    doc.add_heading("20. Contraste bibliográfico experimental de A2", level=2)
    add_paragraphs(doc, [
        "Como apoyo a la discusión, las estimaciones IPCC de A2: Lombricompostaje se compararon con datos experimentales de Jjagwe et al. (2019; DOI: 10.3390/su11195173). Esta comparación se trató exclusivamente como referencia bibliográfica de contraste y no como una segunda metodología de cálculo, un modelo medido ni un inventario oficial alternativo.",
        "La frontera material común fue la materia seca del estiércol precompostado al ingreso de A2, calculada como la masa húmeda anual de A2 multiplicada por su fracción gravimétrica de materia seca. Para CH4 se utilizó exclusivamente la emisión oficial de A2; para N2O se utilizó únicamente la emisión directa de manejo. Las vías indirectas IPCC se conservaron en el inventario oficial, pero se excluyeron del contraste directo con las mediciones del lecho.",
        "La referencia experimental adoptada fue 7,6 g CH4/kg de materia seca y 39,43 mg N2O/kg de materia seca. El artículo contiene una inconsistencia interna para N2O: el resumen presenta 3,943 × 10⁻⁵ g/kg, mientras los resultados, la Figura 3 y el potencial de calentamiento global publicado respaldan el orden de decenas de miligramos. La selección de 39,43 mg/kg constituye una resolución explícita de esa discrepancia.",
        "El indicador complementario de N2O-N directo por N inicial convirtió N2O a N2O-N mediante 28/44. Para la referencia experimental se empleó un TKN inicial de 1,44 % de la materia seca. El contraste climático armonizado incluyó exclusivamente CH4 y N2O directo y aplicó a ambos lados los factores de caracterización vigentes del TFG; no incorporó CO2 experimental ni N2O indirecto IPCC.",
        "No se construyó eutrofización experimental porque el NH3 no fue detectado, el N atmosférico no quedó completamente especiado y la representación del N potencialmente eutrofizante del TFG no equivale a una especiación experimental. La pérdida atmosférica de N de 18,18 % se utilizó solo como referencia conceptual, sin equipararla numéricamente con la fracción IPCC encaminada a volatilización.",
        "La comparación armoniza la base material, pero no supone que el sistema experimental de Jjagwe et al. y la operación real modelada en Turrialba sean físicamente idénticos; sus diferencias de diseño y operación se consideran en la discusión de resultados.",
    ])
    add_latex_equation(doc, r"m_{\mathrm{MS,A2}} = m_{\mathrm{húmeda,A2}} \times f_{\mathrm{MS,A2}}")
    add_latex_equation(doc, r"I_{\mathrm{CH_4}} = \frac{m_{\mathrm{CH_4,A2}} \times 10^3}{m_{\mathrm{MS,A2}}}", ["Donde: I_CH4 = intensidad de metano, g CH4/kg de materia seca de entrada."])
    add_latex_equation(doc, r"I_{\mathrm{N_2O,directo}} = \frac{m_{\mathrm{N_2O,directo,A2}} \times 10^6}{m_{\mathrm{MS,A2}}}", ["Donde: I_N2O,directo = intensidad de óxido nitroso directo, mg N2O/kg de materia seca de entrada."])
    add_latex_equation(doc, r"F_{\mathrm{N_2O-N/N}} = \frac{m_{\mathrm{N_2O}} \times (28/44)}{m_{\mathrm{N,inicial}}}")

    doc.add_heading("21. Supuestos metodológicos", level=2)
    add_paragraphs(doc, [
        "Los supuestos principales fueron la equivalencia 1 L de agua = 1 kg equivalente, la extrapolación anual de flujos operativos, la adopción conservadora de 7 % del peso vivo/día para estimar el depósito teórico durante la permanencia en sala, la conservación de cenizas para estimar cambios de masa seca durante el precomposteo, la asignación de sistemas de manejo por etapa y el uso de factores de caracterización para las categorías de impacto evaluadas.",
        "Para el inventario de N reactivo se emplearon especies explícitas y rutas físicas diferenciadas. No se aplicó una distribución artificial por partes iguales entre NH₃ y NO₃⁻.",
        "Estos supuestos permiten mantener coherencia entre la caracterización de materiales, los flujos del inventario y las vías de emisión empleadas en el ACV.",
    ])

    doc.add_heading("22. Limitaciones metodológicas", level=2)
    add_paragraphs(doc, [
        "La estimación depende de la representatividad temporal de las jornadas y de las muestras de laboratorio. El intervalo de acumulación previo al muestreo líquido describe la condición concreta de las muestras y no se interpreta como residencia canónica. Las conversiones de N₂O-N a N₂O, de N a NH₃ y de N a NO₃⁻ se documentaron como cálculos estequiométricos derivados de relaciones de masa.",
        "La presentación de flujos anuales y masas equivalentes describe la escala operacional del sistema, pero la comparación metodológica entre escenarios se mantiene referida a 1 kg de estiércol fresco.",
    ])

    doc.add_heading("23. Referencias metodológicas incorporadas", level=2)
    add_paragraphs(doc, ["Instituto Meteorológico Nacional. (2026, según portada). Factores de emisión de gases de efecto invernadero. 16.ª edición; las páginas interiores indican 15a edición / 2025. San José, Costa Rica. Secciones de energía, pp. 3–4."])
    add_paragraphs(doc, [
        "Conejo-Morales, J. F., & WingChing-Jones, R. (2020). Condiciones climáticas y la producción láctea del ganado Jersey en dos pisos altitudinales. Agronomía Mesoamericana, 31(1), 157–175. https://doi.org/10.15517/am.v31i1.34739",
        "Sánchez-Romero, C. A., & Brenes-Gamboa, S. (2026). Cuantificación y caracterización de residuos generados durante el ordeño de ganado Jersey. Agronomía Mesoamericana, 37, artículo 6135ky76. https://doi.org/10.15517/6135ky76",
        "Vargas Sarmiento, F. (2023). Caracterización del abono orgánico resultante de dos metodologías de vermicompostaje a partir de excretas de ganado vacuno mediante el uso de la lombriz roja californiana (Eisenia foetida) y su efecto sobre plantas de banano cv. Gros Michel (Musa AAA) en invernadero [Tesis de Licenciatura en Agronomía, Universidad de Costa Rica].",
        "Komakech, A. J., Zurbrügg, C., Miito, G. J., Wanyama, J., & Vinnerås, B. (2016). Environmental impact from vermicomposting of organic waste in Kampala, Uganda. Journal of Environmental Management, 181, 395–402. https://doi.org/10.1016/j.jenvman.2016.06.028",
        "Jjagwe, J., Komakech, A. J., Karungi, J., Amann, A., Wanyama, J., & Lederer, J. (2019). Assessment of a Cattle Manure Vermicomposting System Using Material Flow Analysis: A Case Study from Uganda. Sustainability, 11, 5173. https://doi.org/10.3390/su11195173",
        "European Environment Agency. (2023). EMEP/EEA air pollutant emission inventory guidebook 2023: Chapter 3.B, Manure management, y Chapter 3.D, Crop production and agricultural soils. Publications Office of the European Union.",
        "Intergovernmental Panel on Climate Change. (2019). 2019 Refinement to the 2006 IPCC Guidelines for National Greenhouse Gas Inventories, Volume 4, Chapters 10–11. IPCC.",
        "Møller, H. B., Sommer, S. G., & Ahring, B. K. (2004). Methane productivity of manure, straw and solid fractions of manure. Biomass and Bioenergy, 26, 485–495.",
        "VanderZaag, A. C., MacDonald, J. D., Evans, L., Vergé, X. P. C., & Desjardins, R. L. (2013). Towards an inventory of methane emissions from manure management that is responsive to changes on Canadian farms. Environmental Research Letters, 8, 035008.",
        "VanderZaag, A. C. (2018). On the systematic underestimation of methane conversion factors in IPCC guidance. Waste Management. https://doi.org/10.1016/j.wasman.2018.01.037",
    ])

    doc.add_heading("Apéndices internos de metodología", level=1)
    add_paragraphs(doc, ["Los apéndices internos reúnen material técnico de apoyo. La Tabla M1 presenta parámetros completos del modelo ACV, la Tabla M2 presenta factores de emisión y caracterización, la Tabla M3 presenta el diccionario de variables metodológicas, la Tabla M4 conserva la trazabilidad detallada de procedencia y la Tabla M5 desarrolla la trazabilidad metodológica por etapa."])

    doc.add_heading("Apéndice interno A. Parámetros completos del modelo ACV", level=2)
    params = add_calculation_framework(strip_internal_columns(apply_official_stage_names(read_csv("parametros"))))
    add_dataframe_table(doc, "Tabla M1. Parámetros completos usados por escenario y etapa.", format_df(params, decimals=4))

    doc.add_heading("Apéndice interno B. Factores de emisión y caracterización", level=2)
    factors = strip_internal_columns(read_csv("factores"))
    add_dataframe_table(doc, "Tabla M2. Factores técnicos usados en el modelo.", format_df(factors, decimals=4))

    doc.add_heading("Apéndice interno C. Diccionario de variables metodológicas", level=2)
    dictionary = strip_internal_columns(read_csv("diccionario"))
    add_dataframe_table(doc, "Tabla M3. Diccionario de variables metodológicas.", format_df(dictionary))

    doc.add_heading("Apéndice interno D. Matriz detallada de procedencia de los datos del inventario", level=2)
    add_paragraphs(doc, ["La Tabla M4 detalla la procedencia académica y, por separado, el tratamiento aplicado a cada familia de datos utilizada para construir el inventario."])
    add_dataframe_table(doc, "Tabla M4. Matriz detallada de procedencia y tratamiento de los datos del inventario.", format_df(provenance_detail()))

    doc.add_heading("Apéndice interno E. Matriz detallada de trazabilidad metodológica por etapa A1–B2", level=2)
    add_paragraphs(doc, ["La Tabla M5 permite seguir cada etapa desde el fenómeno y el dato de actividad hasta la relación de cálculo, la fuente metodológica y el uso posterior. Las filas de caracterización se mantienen separadas de las filas que generan emisiones o consumos."])
    add_dataframe_table(doc, "Tabla M5. Matriz detallada de trazabilidad metodológica por etapa A1–B2.", format_df(methodological_detail()))

    finalize_document_format(doc, profile)
    doc.save(OUT_DOCX)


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
        "MCF como aproximación no medida": ("mcf de 38 %", "aproximación conservadora del ipcc", "no corresponde a una medición específica"),
        "Carácter provisional": (PROVISIONAL_LABEL.lower(), "m3"),
        "Procedencia y tratamiento diferenciados": ("procedencia académica", "dimensiones independientes", "servicios analíticos de cia y lasa"),
        "Ausencia justificada de fuente terciaria activa": ("ninguna entrada cuantitativa activa", "terciaria"),
        "Apéndice de procedencia referenciado": ("apéndice interno d", "matriz detallada de procedencia"),
        "Apéndice metodológico por etapa referenciado": ("apéndice interno e", "trazabilidad metodológica por etapa"),
    }
    failures = [
        name for name, terms in required_groups.items()
        if not all(term in lowered for term in terms)
    ]
    if "3,5 días" in lowered or "3.5 días" in lowered:
        failures.append("No usa 3,5 días como parámetro canónico")
    if failures:
        raise RuntimeError(f"Falló la validación físico-temporal de la metodología: {failures}")


def main() -> None:
    from acv_experimental_inputs import require_manuscript_inputs

    require_manuscript_inputs(PROVISIONAL_LABEL)
    validate_inputs()
    master_hash_before = sha256_file(REFERENCE_DOCX)
    build_document()
    visible = "\n".join(paragraph.text for paragraph in Document(OUT_DOCX).paragraphs)
    if PROVISIONAL_LABEL not in visible or "M3" not in visible:
        raise RuntimeError("La metodología no quedó identificada como PROVISIONAL M1–M2 pendiente de M3.")
    corruptions = find_campaign_unit_corruptions(visible)
    if corruptions:
        raise RuntimeError(
            "La metodología confunde campañas M2/M3 con unidades físicas: "
            + ", ".join(corruptions)
        )
    validate_physical_temporal_text(visible)
    assert_reference_docx_intact(REFERENCE_DOCX, master_hash_before)
    print(f"Documento generado: {OUT_DOCX.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
