from __future__ import annotations

from pathlib import Path

import pandas as pd

from academic_text_utils import clean_academic_label, clean_annual_units
from inventory_data_provenance import academic_columns, build_provenance_rows
from methodological_traceability import (
    academic_columns as methodological_columns,
    build_detailed_rows as build_methodological_rows,
)
from acv_experimental_inputs import require_acv_promotion_ready
from compute_acv_impact_equivalents import load_functional_reference
from sampling_integration_rules import INTEGRATION_FILENAME
from scientific_numeric_presentation import estimate_with_uncertainty, fixed, significant


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED = PROJECT_ROOT / "processed"
OUTPUTS = PROJECT_ROOT / "outputs" / "tablas_tesis"


STAGE_NAMES = {
    ("A", 1): "A1: Precomposteo",
    ("A", 2): "A2: Lombricompostaje",
    ("A", 3): "A3: Almacenamiento de aguas verdes",
    ("A", 4): "A4: Aplicación de aguas verdes en campos de pastoreo",
    ("B", 1): "B1: Almacenamiento de purines",
    ("B", 2): "B2: Aplicación de purines en campo de pastoreo",
}

SCIENTIFIC_CATEGORIES = {
    "Cambio climático": ("impacto_calentamiento_global_kg_co2eq", "kg CO₂-eq"),
    "Eutrofización terrestre": ("impacto_eutrofizacion_terrestre_mol_neq", "mol N-eq"),
    "Eutrofización marina": ("impacto_eutrofizacion_marina_kg_neq", "kg N-eq"),
}

MATERIAL_LABELS = {
    "estiércol fresco": "Estiércol fresco",
    "estiércol precompostado": "Estiércol precompostado",
    "aguas verdes": "Aguas verdes",
    "purines": "Purines",
}

VARIABLE_LABELS = {
    "humedad": "Humedad",
    "materia seca": "Materia seca",
    "cenizas": "Cenizas",
    "sólidos volátiles": "Sólidos volátiles",
    "N total": "Nitrógeno total",
    "densidad": "Densidad",
    "carbono": "Carbono",
    "relación C/N": "Relación C/N",
}

ELEMENTARY_FLOW_LABELS = {'Methane biogenic': 'Metano biogénico del manejo', 'Nitrous oxide': 'Óxido nitroso', 'Ammonia': 'Amoniaco', 'Nitrogen oxides': 'Óxidos de nitrógeno como NO2', 'Nitrate': 'Nitrato', 'Carbon dioxide (fossil)': 'Dióxido de carbono fósil', 'Methane (fossil)': 'Metano fósil'}

SCENARIO_NAMES = {
    "A": "Lombricompostaje y aplicación de aguas verdes",
    "B": "Aplicación directa de purines en campo",
}

EMISSION_META = {
    "CH4_ec1": ("CH4", "Metano", "kg CH4/ano", "Ecuacion 1 IPCC", "processed/ipcc_sistemas_manejo_estiercol_factores.csv"),
    "N2O_ec14": ("N2O", "N2O directo por entradas de N en suelos", "kg N2O/ano", "Ecuacion 14", "IPCC, ecuación 14"),
    "N2O_ec2": ("N2O", "N2O directo por gestion de estiercol", "kg N2O/ano", "Ecuacion 2 IPCC", "processed/ipcc_sistemas_manejo_estiercol_factores.csv"),
    "N2O_ec5": ("N2O", "N2O indirecto por volatilizacion", "kg N2O/ano", "Ecuacion 5", "IPCC, ecuación 5"),
    "N2O_ec6": ("N2O", "N2O indirecto por lixiviacion", "kg N2O/ano", "Ecuacion 6", "IPCC, ecuación 6"),
    "N2O_ec16": ("N2O", "N2O indirecto por deposicion atmosferica en suelos", "kg N2O/ano", "Ecuacion 16", "IPCC, ecuación 16"),
    "N2O_ec18": ("N2O", "N2O indirecto por lixiviacion en suelos", "kg N2O/ano", "Ecuacion 18", "IPCC, ecuación 18"),
    "NH3_ec12": ("NH3", "Amoniaco desde manejo de estiercol", "kg NH3/ano", "Ledger N/TAN", "EMEP/EEA 2023 capítulo 3.B; Komakech et al. (2016) para A2"),
    "NH3_ec20": ("NH3", "Amoniaco durante aplicacion al suelo", "kg NH3/ano", "Ledger N/TAN", "EMEP/EEA 2023 capítulo 3.B, factor sobre TAN aplicado"),
    "NOx_as_NO2": ("NOx", "Oxidos de nitrogeno reportados como NO2", "kg NO2/ano", "Ledger N/TAN", "EMEP/EEA 2023 capítulo 3.D, factor sobre N aplicado"),
    "NO3_ec13": ("NO3", "Nitrato por ruta hidrica de manejo y suelo", "kg NO3/ano", "Ledger N/TAN", "IPCC 2019 capítulo 11 y conversion 62/14"),
    "NO3_ec21": ("NO3", "Nitrato por lixiviacion o escorrentia desde suelo", "kg NO3/ano", "Ledger N/TAN", "IPCC 2019 capítulo 11 y conversion 62/14"),
}

EF31_REFERENCE = "Comisión Europea, JRC (2023), Environmental Footprint 3.1"
STOICHIOMETRIC_REFERENCE = "Cálculo estequiométrico"
STOICHIOMETRIC_FACTOR_LABELS = {
    "FACTOR_N_A_N2O": "Conversión estequiométrica de N₂O-N a N₂O",
    "FACTOR_N_A_NH3": "Conversión estequiométrica de N a NH₃",
    "FACTOR_N_A_NO3": "Conversión estequiométrica de N a NO₃⁻",
}

LEDGER_FACTOR_LABELS = {
    "fresh_manure_tan_fraction": "Proporción TAN/N del estiércol fresco",
    "emep_solid_nh3_n_fraction_tan": "Factor de NH₃-N del manejo sólido",
    "emep_solid_no_n_fraction_tan": "Factor de NO-N del manejo sólido",
    "emep_solid_n2_n_fraction_tan": "Factor de N₂-N del manejo sólido",
    "emep_slurry_nh3_n_fraction_tan": "Factor de NH₃-N del almacenamiento líquido",
    "emep_slurry_no_n_fraction_tan": "Factor de NO-N del almacenamiento líquido",
    "emep_slurry_n2_n_fraction_tan": "Factor de N₂-N del almacenamiento líquido",
    "emep_slurry_mineralisation_fraction": "Fracción de mineralización del N orgánico",
    "emep_application_nh3_n_fraction_tan": "Factor de NH₃-N durante la aplicación",
    "emep_soil_no2_fraction_n_applied": "Factor de NOx reportado como NO₂ durante la aplicación",
    "a1_ef3": "EF3 de A1: Precomposteo",
    "a2_ef3": "EF3 de A2: Lombricompostaje",
    "slurry_ef3": "EF3 del almacenamiento líquido sin costra natural",
    "a1_mcf_pct": "MCF de A1: Precomposteo",
    "slurry_mcf_pct": "MCF del almacenamiento líquido (tabla general IPCC)",
    "a1_frac_leach_ms": "Fracción de drenaje de A1: Precomposteo",
    "storage_frac_leach_ms": "Fracción de lixiviación del almacenamiento",
    "a1_frac_gas_ms_benchmark": "Benchmark FracGasMS de A1",
    "a2_frac_gas_ms_benchmark": "Benchmark FracGasMS de A2",
    "slurry_frac_gas_ms_benchmark": "Benchmark FracGasMS del almacenamiento líquido",
    "ef4_ipcc": "EF4 de deposición atmosférica",
    "ef5_ipcc": "EF5 de lixiviación y escorrentía",
    "soil_frac_leach": "Fracción de lixiviación y escorrentía desde suelo",
    "soil_ef1": "EF1 de N orgánico aplicado al suelo",
    "komakech_nh3_factor": "Factor de NH₃ de A2: Lombricompostaje",
    "dairy_b0_m3_ch4_per_kg_vs": "Capacidad máxima de producción de CH₄ del estiércol lechero (B₀)",
    "ch4_density_kg_per_m3": "Conversión de volumen a masa de CH₄",
    "awms_assigned_stream_fraction": "Fracción de la corriente asignada manejada por el sistema (AWMS)",
}

AUDITED_FACTOR_REFERENCES = {
    "B0_T": ("IPCC, ecuación de estimación de CH₄", "IPCC", "Resuelto"),
    "AWMS": (
        "Supuesto del modelo con estructura IPCC",
        "Supuesto del modelo",
        "Resuelto",
    ),
    "N": (
        "Supuesto de unidad equivalente del modelo",
        "Supuesto del modelo",
        "Resuelto",
    ),
    "N_cdg": (
        "Supuesto de ausencia de codigestión",
        "Supuesto del modelo",
        "Resuelto",
    ),
    "EF1": ("IPCC, ecuación 14", "IPCC", "Resuelto"),
    "EF4": ("IPCC, ecuaciones 5 y 16", "IPCC", "Resuelto"),
    "EF5": ("IPCC, ecuaciones 6 y 18", "IPCC", "Resuelto"),
    "frac_leach_h": ("IPCC, ecuación 18", "IPCC", "Resuelto"),
    "R_N2_N2O": ("IPCC, ecuación 24", "IPCC", "Resuelto"),
    "FACTOR_N_A_N2O": (
        STOICHIOMETRIC_REFERENCE,
        "Conversión estequiométrica",
        "Resuelto",
    ),
    "FACTOR_N_A_NH3": (
        STOICHIOMETRIC_REFERENCE,
        "Conversión estequiométrica",
        "Resuelto",
    ),
    "FACTOR_N_A_NO3": (
        STOICHIOMETRIC_REFERENCE,
        "Conversión estequiométrica",
        "Resuelto",
    ),
}


def _read_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name, float_precision="round_trip")


def _stage_name(escenario: object, etapa: object) -> str:
    try:
        key = (str(escenario).strip().upper(), int(etapa))
    except (TypeError, ValueError):
        return ""
    return STAGE_NAMES.get(key, "")


def _stage_short_name(escenario: object, etapa: object) -> str:
    return _stage_name(escenario, etapa).partition(": ")[2]


def _functional_reference() -> float:
    return load_functional_reference(PROCESSED / "masa_total_escenario_etapa.csv")


def _experimental_basis(material: str, variable: str) -> tuple[str, str]:
    if variable in {"cenizas", "sólidos volátiles"}:
        return "Masa seca gravimétrica", "% m/m"
    if material == "estiércol precompostado" and variable in {"N total", "carbono", "relación C/N"}:
        return "Muestra acondicionada por el CIA", "adimensional" if variable == "relación C/N" else "% m/m"
    if variable == "densidad":
        return "Muestra líquida", "g/mL"
    return "Masa húmeda", "% m/m"


def _write(df: pd.DataFrame, name: str, output_dir: Path = OUTPUTS) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / name
    cleaned = df.copy()
    for column in cleaned.columns:
        if pd.api.types.is_numeric_dtype(cleaned[column]):
            continue
        cleaned[column] = cleaned[column].map(
            lambda value: clean_annual_units(value) if pd.notna(value) else value
        )
    cleaned.to_csv(path, index=False, encoding="utf-8-sig")
    return path


def tabla_00_unidad_funcional_y_supuestos() -> Path:
    ledger_parameters = _read_csv("reactive_n_ledger_parameters.csv").set_index("parameter")
    awms = ledger_parameters.loc["awms_assigned_stream_fraction", "value"]
    rows = [
        {"tipo": "unidad_funcional", "nombre": "Unidad funcional", "valor": "1", "unidad": "kg de estiércol fresco", "descripcion": "Un kilogramo de estiércol fresco manejado; el flujo anual común solo define la escala operacional.", "fuente": "Propuesta de TFG", "observaciones": "Base funcional para la comparación de los escenarios A y B."},
        {"tipo": "supuesto", "nombre": "Equivalencia agua-masa", "valor": "1", "unidad": "kg/L", "descripcion": "El modelo trata 1 L de agua como 1 kg equivalente para construir masa_total_kg_eq.", "fuente": "scripts/compute_masa_etapas_escenarios.py; processed/masa_total_escenario_etapa.csv", "observaciones": "Supuesto necesario para combinar agua_l y boniga_kg."},
        {"tipo": "supuesto", "nombre": "Razón de masa A1→A2 mediante cenizas", "valor": "aplicado", "unidad": "adimensional", "descripcion": "La razón de masa húmeda entre el estiércol fresco que entra en A1 y el material precompostado que ingresa a A2 se infiere mediante materia seca y cenizas bajo el supuesto de conservación de cenizas.", "fuente": "Integración M1–M3 de materia seca y cenizas", "observaciones": "La masa de A2 es inferida y el complemento respecto a A1 no constituye una pérdida física medida ni un balance cerrado de agua o sólidos."},
        {"tipo": "supuesto", "nombre": "Asignacion de sistemas IPCC por etapa", "valor": "aplicado", "unidad": "adimensional", "descripcion": "Cada escenario/etapa se asigna a un sistema de manejo de estiercol IPCC.", "fuente": "processed/ipcc_sistema_manejo_por_etapa.csv", "observaciones": "Debe justificarse por etapa."},
        {"tipo": "supuesto", "nombre": "Fracción de la corriente asignada al sistema de manejo (AWMS)", "valor": awms, "unidad": "adimensional", "descripcion": "AWMS se fija en 1 para la corriente de masa específica que ya fue asignada a cada etapa y a su sistema de manejo.", "fuente": "processed/reactive_n_ledger_parameters.csv; IPCC 2019, ecuación 10.23", "observaciones": "AWMS = 1 se aplica a la corriente de masa ya asignada a cada etapa; no significa que el 100 % del estiércol total de la finca ingrese a esa etapa."},
        {"tipo": "supuesto", "nombre": "Arquitectura híbrida de A2", "valor": "IPCC–EMEP–Komakech", "unidad": "modelo", "descripcion": "IPCC estima CH₄ y N₂O directo; Komakech aporta el proxy experimental aprobado de NH₃; EMEP/EEA aporta los proxies metodológicos aprobados provisionalmente de NO y N₂.", "fuente": "Decisión metodológica del TFG; IPCC 2019; EMEP/EEA 2023; Komakech et al. (2016)", "observaciones": "FracLeachMS efectivo es cero bajo las condiciones operativas modeladas; FracGasMS permanece como benchmark."},
        {"tipo": "supuesto", "nombre": "Fracción de lixiviación específica de A2", "valor": "0", "unidad": "adimensional", "descripcion": "No se modeló una pérdida de N hacia el ambiente por lixiviación durante A2.", "fuente": "processed/ipcc_factores_manejo_overrides_etapa.csv; Vargas Sarmiento (2023); observación directa del investigador", "observaciones": "No modifica el valor genérico de Composting – Passive Windrow."},
        {"tipo": "advertencia", "nombre": "Unidad de n_ex_pct", "valor": "% N total", "unidad": "porcentaje", "descripcion": "n_ex_pct representa el nitrógeno total integrado en porcentaje, no una masa de N.", "fuente": f"processed/{INTEGRATION_FILENAME}; processed/acv_parametros_escenario_etapa.csv", "observaciones": "En A2 se conserva como benchmark experimental y no reinicializa el balance productivo."},
        {"tipo": "metodo", "nombre": "Caracterización de emisiones y recursos energéticos", "valor": "EF 3.1 e IMN", "unidad": "método de EICV", "descripcion": "Emisiones elementales del manejo y de combustión caracterizadas con EF 3.1; electricidad agregada IMN.", "fuente": "processed/acv_factores_equivalencia.csv; DECISIONES_METODOLOGICAS_TFG.md", "observaciones": "Total climático combinado; sin cadenas de fondo ecoinvent. SimaPro es verificación independiente opcional."},
        {"tipo": "supuesto", "nombre": "Período operativo representativo", "valor": "365", "unidad": "días/año", "descripcion": "El lavado representa el régimen publicado de mayo de 2022 a mayo de 2023. El vaciado y la aplicación se calculan con la frecuencia y duración comunicadas en 2026.", "fuente": "Sánchez-Romero y Brenes-Gamboa (2026) y nota de campo del 25-08-2026", "observaciones": "El tiempo de lavado aproxima el funcionamiento de la bomba. La frecuencia diaria de lavado es independiente del vaciado."},
        {"tipo": "supuesto", "nombre": "Proxy temporal eléctrico", "valor": "2025", "unidad": "año de factor de consumo", "descripcion": "Último factor de consumo disponible en IMN; no representa actividad ocurrida en 2025.", "fuente": "IMN, portada 16.ª edición 2026; interiores 15a edición / 2025, p. 4", "observaciones": "0,0415 kg CO2-eq/kWh; no usar generación 2024 ni desagregar gases."},
        {"tipo": "supuesto", "nombre": "Proxy sectorial del tractor", "valor": "Residencial y agrícola/Diésel", "unidad": "categoría IMN", "descripcion": "Operación agrícola con toma de fuerza 540E; transporte vial excluido.", "fuente": "IMN, pp. 3–4; decisión metodológica del TFG", "observaciones": "No existe categoría literal tractor; emisiones físicas caracterizadas con EF 3.1."},
    ]
    return _write(pd.DataFrame(rows), "tabla_00_unidad_funcional_y_supuestos.csv")


def tabla_01_etapas_escenarios() -> Path:
    mass = _read_csv("masa_total_escenario_etapa.csv")
    params = _read_csv("acv_parametros_escenario_etapa.csv")
    selection = _read_csv("ipcc_sistema_manejo_por_etapa.csv")
    models = _read_csv("modelo_etapa_overrides.csv")

    df = mass.merge(params[["escenario", "etapa", "tratamiento"]], on=["escenario", "etapa"], how="left")
    df = df.merge(selection[["escenario", "etapa", "sistema_manejo"]], on=["escenario", "etapa"], how="left")
    df = df.merge(models, on=["escenario", "etapa"], how="left")

    rows = []
    for _, row in df.iterrows():
        escenario = str(row["escenario"]).strip().upper()
        etapa = int(row["etapa"])
        rows.append(
            {
                "escenario": escenario,
                "nombre_escenario": SCENARIO_NAMES.get(escenario, ""),
                "etapa": etapa,
                "codigo_etapa": f"{escenario}{etapa}",
                "nombre_corto_etapa": _stage_short_name(escenario, etapa),
                "nombre_etapa": _stage_name(escenario, etapa),
                "tipo_muestra_o_flujo": row.get("tratamiento", ""),
                "sistema_ipcc": row.get("sistema_manejo", ""),
                "modelo_calculo": row.get("modelo", ""),
                "masa_total_kg_eq": row.get("masa_total_kg_eq", ""),
                "unidad_masa_total": "kg eq/ano",
                "fuente_masa": row.get("fuente_agua_boniga", ""),
                "fuente_parametros": "processed/acv_parametros_escenario_etapa.csv",
                "observaciones": "Nomenclatura metodológica oficial según frontera del sistema.",
            }
        )
    return _write(pd.DataFrame(rows), "tabla_01_etapas_escenarios.csv")


def tabla_02_caracterizacion_muestras() -> Path:
    require_acv_promotion_ready()
    integration = _read_csv(INTEGRATION_FILENAME)
    rows: list[dict[str, object]] = []
    for _, row in integration.iterrows():
        value = row.get("valor_integrado", "")
        if pd.isna(value) or str(value).strip() == "":
            continue
        material = str(row["material"]).strip()
        variable = str(row["variable"]).strip()
        basis, unit = _experimental_basis(material, variable)
        rows.append({
            "tipo_muestra": MATERIAL_LABELS[material],
            "tratamiento_laboratorio": MATERIAL_LABELS[material],
            "jornada_muestreo": row.get("jornadas_elegibles", ""),
            "numero_jornadas": row["numero_jornadas_elegibles"],
            "variable": VARIABLE_LABELS[variable],
            "valor": value,
            "unidad": unit,
            "base": basis,
            "metodo": row["metodo_o_compatibilidad"],
            "desviacion_estandar": row.get("desviacion_estandar_entre_jornadas", ""),
            "minimo": row["minimo_entre_jornadas"],
            "maximo": row["maximo_entre_jornadas"],
            "estado_integracion": row.get("estado_integracion", ""),
            "observaciones": row.get("observacion_metodologica", ""),
            "fuente_dato": f"processed/{INTEGRATION_FILENAME}",
        })

    return _write(pd.DataFrame(rows), "tabla_02_caracterizacion_muestras.csv")


def tabla_03_flujos_icv(*, output_dir: Path = OUTPUTS) -> Path:
    mass = _read_csv("masa_total_escenario_etapa.csv")
    rows = []
    flow_defs = [
        ("boniga_kg", "Componente de estiércol", "kg/año", "fuente_agua_boniga"),
        ("agua_l", "Agua de lavado", "L/año", "fuente_agua_boniga"),
        ("masa_total_kg_eq", "Masa equivalente total", "kg eq/ano", "fuente_agua_boniga"),
        ("factor_restante_a2", "Factor restante fresco a precompostado", "kg/kg", "fuente_factor_a2"),
    ]

    def flow_label(escenario: str, etapa: int, column: str, default: str) -> str:
        esc = str(escenario).strip().upper()
        if esc == "A" and etapa == 1 and column == "boniga_kg":
            return "Estiércol fresco"
        if esc == "A" and etapa == 2 and column == "boniga_kg":
            return "Fracción sólida precompostada"
        if esc == "A" and etapa == 3 and column == "boniga_kg":
            return "Fracción de boñiga asociada a aguas verdes"
        if esc == "A" and etapa == 4 and column == "boniga_kg":
            return "Fracción de boñiga incorporada a las aguas verdes"
        if esc == "A" and etapa == 4 and column == "agua_l":
            return "Agua de lavado incorporada a las aguas verdes"
        if esc == "B" and etapa == 1 and column == "boniga_kg":
            return "Boñiga incorporada al purín"
        if esc == "B" and etapa == 1 and column == "agua_l":
            return "Agua de lavado incorporada al purín"
        if esc == "B" and etapa == 2 and column == "agua_l":
            return "Agua de lavado incorporada al purín"
        if esc == "B" and etapa == 2 and column == "boniga_kg":
            return "Boñiga incorporada al purín"
        return default

    for _, row in mass.iterrows():
        escenario = str(row["escenario"]).strip().upper()
        etapa = int(row["etapa"])
        for col, flow_name, unit, source_col in flow_defs:
            rows.append({
                "escenario": escenario,
                "etapa": etapa,
                "nombre_etapa": _stage_name(escenario, etapa),
                "flujo": flow_label(escenario, etapa, col, flow_name),
                "valor": row[col],
                "unidad": unit,
                "fuente": row.get(source_col, ""),
                "formula_origen": row.get("formula", ""),
                "observaciones": f"Overrides: boniga={row.get('factor_boniga_override')}; agua={row.get('factor_agua_override')}; masa={row.get('factor_masa_total_override')}",
            })
    return _write(pd.DataFrame(rows), "tabla_03_flujos_icv.csv", output_dir)


def tabla_04_parametros_modelo_acv(*, output_dir: Path = OUTPUTS) -> Path:
    params = _read_csv("acv_parametros_escenario_etapa.csv")
    mass = _read_csv("masa_total_escenario_etapa.csv")
    selection = _read_csv("ipcc_sistema_manejo_por_etapa.csv")
    factors = _read_csv("ipcc_sistemas_manejo_estiercol_factores.csv")
    models = _read_csv("modelo_etapa_overrides.csv")
    overrides = _read_csv("ipcc_factores_manejo_overrides_etapa.csv")

    df = params.merge(mass[["escenario", "etapa", "masa_total_kg_eq"]], on=["escenario", "etapa"], how="left")
    df = df.merge(selection[["escenario", "etapa", "sistema_manejo"]], on=["escenario", "etapa"], how="left")
    df = df.merge(models, on=["escenario", "etapa"], how="left")
    df = df.merge(factors, on="sistema_manejo", how="left")
    override_columns = ["mcf_pct", "ef3", "frac_gas_ms", "frac_leach_ms"]
    df = df.merge(
        overrides[["escenario", "etapa", *override_columns]],
        on=["escenario", "etapa"], how="left", suffixes=("", "_override")
    )
    for column in override_columns:
        df[column] = df[f"{column}_override"].combine_first(df[column])
    df["nombre_etapa"] = df.apply(lambda r: _stage_name(r["escenario"], r["etapa"]), axis=1)
    df["n_ex_fraction"] = pd.to_numeric(df["n_ex_pct"], errors="coerce") / 100.0
    prepared_n = df["transformacion_n_acv"].eq(
        "multiplicar_por_fraccion_materia_seca_gravimetrica_TFG_105C"
    )
    df.loc[prepared_n, "n_ex_fraction"] *= (
        pd.to_numeric(df.loc[prepared_n, "materia_seca_pct"], errors="coerce") / 100.0
    )

    rows = []
    param_defs = [
        ("n_ex_pct", "Nitrogeno total reportado", "% N total", "fuente_integracion", "Valor de caracterizacion; no usar directamente en ecuaciones de N"),
        ("n_ex_fraction", "Nitrogeno total como fraccion masica", "kg N/kg masa húmeda", "fuente_integracion", "Fracción analítica o experimental; su función depende de la frontera de cada etapa"),
        ("vs_t_pct", "Solidos volatiles", "% base seca", "fuente_integracion", "Parámetro para estimar CH4 a partir de la masa de estiércol"),
        ("materia_seca_pct", "Materia seca", "% masa húmeda", "fuente_integracion", "Fracción usada para convertir los sólidos volátiles a base húmeda"),
        ("masa_total_kg_eq", "Masa equivalente total", "kg eq/ano", "", "Base de escalamiento por etapa"),
        ("mcf_pct", "MCF", "%", "", "Factor IPCC por sistema de manejo"),
        ("ef3", "EF3", "kg N2O-N/kg N", "", "Factor IPCC por sistema de manejo"),
        ("frac_gas_ms", "Fraccion de N volatilizado en MMS", "adimensional", "", "Factor IPCC por sistema de manejo"),
        ("frac_leach_ms", "Fraccion de N lixiviado en MMS", "adimensional", "", "Factor efectivo; A2 aplica un valor específico del sistema estudiado"),
    ]
    for _, row in df.iterrows():
        for col, name, unit, source_col, obs in param_defs:
            row_observation = obs
            if col == "n_ex_fraction" and row["escenario"] == "A" and int(row["etapa"]) == 2:
                row_observation = (
                    "Benchmark experimental de A2 en base húmeda; no reinicializa el ledger "
                    "productivo, que recibe N total y TAN propagados desde A1"
                )
            rows.append({
                "escenario": row["escenario"],
                "etapa": int(row["etapa"]),
                "nombre_etapa": row["nombre_etapa"],
                "tipo_muestra": row["tratamiento"],
                "modelo_calculo": row.get("modelo", ""),
                "sistema_manejo_ipcc": row.get("sistema_manejo", ""),
                "parametro": name,
                "valor": row.get(col, ""),
                "unidad": unit,
                "fuente_dato": row.get(source_col, "") if source_col else "processed/ipcc_sistemas_manejo_estiercol_factores.csv; processed/ipcc_factores_manejo_overrides_etapa.csv; processed/masa_total_escenario_etapa.csv",
                "observaciones": row_observation,
            })
    return _write(pd.DataFrame(rows), "tabla_04_parametros_modelo_acv.csv", output_dir)


def tabla_05_factores_emision_y_caracterizacion(*, output_dir: Path = OUTPUTS) -> Path:
    rows = []
    ipcc = _read_csv("ipcc_sistemas_manejo_estiercol_factores.csv")
    for _, row in ipcc.iterrows():
        for col, name, unit in [
            ("mcf_pct", "MCF", "%"),
            ("ef3", "EF3", "kg N2O-N/kg N"),
            ("frac_gas_ms", "Fraccion volatilizada MMS", "adimensional"),
            ("frac_leach_ms", "Fraccion lixiviada MMS", "adimensional"),
        ]:
            rows.append({
                "tipo_factor": "Factor IPCC por sistema de manejo",
                "sistema_o_compuesto": row["sistema_manejo"],
                "factor": name,
                "valor": row[col],
                "unidad": unit,
                "fuente_dato": "processed/ipcc_sistemas_manejo_estiercol_factores.csv",
                "referencia_metodologica": "IPCC",
                "clasificacion_referencia": "IPCC",
                "estado_referencia": "Resuelto",
                "requiere_revision_bibliografica": "No",
                "observaciones": row.get("comentario", ""),
            })

    overrides = _read_csv("ipcc_factores_manejo_overrides_etapa.csv")
    for _, row in overrides.iterrows():
        if pd.notna(row.get("frac_leach_ms")):
            rows.append({
                "tipo_factor": "Parámetro específico del sistema estudiado",
                "sistema_o_compuesto": f"{row['escenario']}{int(row['etapa'])}: Lombricompostaje",
                "factor": "Fracción lixiviada efectiva",
                "valor": row["frac_leach_ms"],
                "unidad": "adimensional",
                "fuente_dato": "processed/ipcc_factores_manejo_overrides_etapa.csv",
                "referencia_metodologica": "Vargas Sarmiento (2023) y observación directa del investigador",
                "clasificacion_referencia": "Supuesto del modelo",
                "estado_referencia": "Resuelto",
                "requiere_revision_bibliografica": "No",
                "observaciones": row.get("justificacion", ""),
            })

    ledger_parameters = _read_csv("reactive_n_ledger_parameters.csv")
    ch4_parameters = {
        "dairy_b0_m3_ch4_per_kg_vs",
        "ch4_density_kg_per_m3",
        "awms_assigned_stream_fraction",
    }
    for _, row in ledger_parameters.iterrows():
        if row["parameter"] not in LEDGER_FACTOR_LABELS:
            continue
        source = str(row["source_location"])
        if source.startswith("EMEP/EEA"):
            classification = "EMEP/EEA (2023)"
        elif source.startswith("IPCC"):
            classification = "IPCC"
        elif source.startswith("Komakech"):
            classification = "Komakech et al. (2016)"
        else:
            classification = "Fuente operativa o supuesto documentado"
        is_ch4_parameter = row["parameter"] in ch4_parameters
        rows.append({
            "tipo_factor": (
                "Parámetro canónico del cálculo de CH₄"
                if is_ch4_parameter
                else "Factor del ledger de N total y TAN"
            ),
            "sistema_o_compuesto": row["scope"],
            "factor": LEDGER_FACTOR_LABELS[row["parameter"]],
            "valor": row["value"],
            "unidad": row["unit"],
            "fuente_dato": (
                "Parámetros canónicos del cálculo de CH₄"
                if is_ch4_parameter
                else "Parámetros canónicos del ledger de N total y TAN"
            ),
            "referencia_metodologica": source,
            "clasificacion_referencia": classification,
            "estado_referencia": "Resuelto",
            "requiere_revision_bibliografica": "No",
            "observaciones": row["notes"],
        })

    eq = _read_csv("acv_factores_equivalencia.csv")
    for _, row in eq.iterrows():
        rows.append({"tipo_factor": "Factor de caracterización EF 3.1",
                     "sistema_o_compuesto": ELEMENTARY_FLOW_LABELS[row["flujo_elemental"]],
                     "factor": row["categoria_impacto"], "valor": row["factor"],
                     "unidad": row["unidad_factor"], "fuente_dato": "Tabla canónica EF 3.1",
                     "referencia_metodologica": EF31_REFERENCE,
                     "clasificacion_referencia": "Environmental Footprint 3.1",
                     "estado_referencia": "Resuelto", "requiere_revision_bibliografica": "No",
                     "observaciones": row["observaciones"]})

    imn = pd.read_csv(PROCESSED / "acv_factores_imn_recursos_operativos.csv", keep_default_na=False)
    for _, row in imn.iterrows():
        rows.append({"tipo_factor": "Factor IMN por actividad", "sistema_o_compuesto": row["recurso"] + ": " + row["especie_indicador"],
                     "factor": row["categoria_imn"], "valor": row["valor"], "unidad": row["unidad_original"],
                     "fuente_dato": row["ruta_fuente"],
                     "referencia_metodologica": f"IMN, portada {row['edicion_portada']}; interiores {row['edicion_interior']}, p. {row['pagina']}, {row['seccion']}",
                     "clasificacion_referencia": "Instituto Meteorológico Nacional", "estado_referencia": "Resuelto",
                     "requiere_revision_bibliografica": "No", "observaciones": row["observaciones"]})

    for raw_factor, value, unit in [
        ("FACTOR_N_A_N2O", 44 / 28, "kg N2O/kg N2O-N"),
        ("FACTOR_N_A_NH3", 17 / 14, "kg NH3/kg NH3-N"),
        ("FACTOR_N_A_NO3", 62 / 14, "kg NO3-/kg N"),
    ]:
        reference, classification, status = AUDITED_FACTOR_REFERENCES[raw_factor]
        rows.append({
            "tipo_factor": "Conversión estequiométrica",
            "sistema_o_compuesto": "",
            "factor": STOICHIOMETRIC_FACTOR_LABELS[raw_factor],
            "valor": value,
            "unidad": unit,
            "fuente_dato": "Módulo canónico del ledger de N total y TAN",
            "referencia_metodologica": reference,
            "clasificacion_referencia": classification,
            "estado_referencia": status,
            "requiere_revision_bibliografica": "No",
            "observaciones": "Relación exacta entre masas molares.",
        })

    return _write(pd.DataFrame(rows), "tabla_05_factores_emision_y_caracterizacion.csv", output_dir)


def tabla_06_emisiones_por_etapa() -> Path:
    emissions = _read_csv("ACV_resumen_emisiones.csv")
    reference = _functional_reference()
    rows = []
    for _, row in emissions.iterrows():
        for col, meta in EMISSION_META.items():
            value = pd.to_numeric(row.get(col), errors="coerce")
            if pd.isna(value):
                continue
            substance, name, unit, equation, source = meta
            if col == "NOx_as_NO2" and int(row["Etapa"]) in ({4} if row["Escenario"] == "A" else {2}):
                source = "EMEP/EEA 2023 capítulo 3.D, factor sobre N aplicado"
            elif col == "NOx_as_NO2":
                source = "EMEP/EEA 2023 capítulo 3.B, factor de manejo sobre TAN"
            rows.append({
                "escenario": row["Escenario"],
                "etapa": int(row["Etapa"]),
                "nombre_etapa": _stage_name(row["Escenario"], row["Etapa"]),
                "sustancia": substance,
                "emision": name,
                "valor": value,
                "unidad": unit,
                "tipo_emision": "Indirecta" if col in {"N2O_ec5", "N2O_ec6", "N2O_ec16", "N2O_ec18"} else "Directa",
                "ecuacion_utilizada": equation,
                "fuente_factor_emision": source,
                "masa_total_kg_eq": row.get("masa_total_kg_eq", ""),
                "observaciones": "Fracción másica efectiva usada en ecuaciones de nitrógeno" if substance in {"N2O", "NH3", "NO3"} else "",
            })
    resources = _read_csv("acv_inventario_recursos_operativos.csv")
    for row in resources[resources["flujo"].eq("Diésel")].itertuples():
        for column, species in [("co2_fosil_diesel_kg", "CO2 fósil (diésel)"), ("ch4_fosil_diesel_kg", "CH4 fósil (diésel)"), ("n2o_combustion_diesel_kg", "N2O (diésel)")]:
            rows.append({"escenario": row.escenario, "etapa": int(row.etapa), "nombre_etapa": _stage_name(row.escenario, row.etapa),
                         "sustancia": species, "emision": "Combustión de diésel del tractor", "valor": getattr(row, column),
                         "unidad": "kg/año", "tipo_emision": "Directa operativa",
                         "ecuacion_utilizada": "Consumo anual por factor físico IMN; conversión explícita de g a kg",
                         "fuente_factor_emision": "IMN, pp. 3–4", "masa_total_kg_eq": "",
                         "observaciones": "Emisión operativa separada del manejo del estiércol; N2O molecular"})
    emissions_table = pd.DataFrame(rows)
    emissions_table["valor_por_kg_estiercol_fresco"] = emissions_table["valor"] / reference
    return _write(emissions_table, "tabla_06_emisiones_por_etapa.csv")


def tabla_07_impactos_por_etapa() -> Path:
    impacts = _read_csv("acv_impacto_por_etapa_escenario.csv")
    factors = _read_csv("acv_factores_equivalencia.csv")
    rows = []
    impact_defs = [
        ("ch4_total_kg", "CH4", "Cambio climático", "kg CO2-eq"),
        ("n2o_total_kg", "N2O", "Cambio climático", "kg CO2-eq"),
        ("nh3_total_kg", "NH3", "Eutrofización terrestre", "mol N-eq"),
        ("nox_total_kg_as_no2", "NOx as NO2", "Eutrofización terrestre", "mol N-eq"),
        ("nh3_total_kg", "NH3", "Eutrofización marina", "kg N-eq"),
        ("nox_total_kg_as_no2", "NOx as NO2", "Eutrofización marina", "kg N-eq"),
        ("no3_total_kg", "NO3", "Eutrofización marina", "kg N-eq"),
    ]
    for _, row in impacts.iterrows():
        for emission_col, substance, category, eq_unit in impact_defs:
            emission = pd.to_numeric(row.get(emission_col), errors="coerce")
            flow = {"CH4": "Methane biogenic", "N2O": "Nitrous oxide", "NH3": "Ammonia", "NOx as NO2": "Nitrogen oxides", "NO3": "Nitrate"}[substance]
            match = factors[(factors["flujo_elemental"] == flow) & (factors["categoria_impacto"] == category)]
            factor = pd.to_numeric(match.iloc[0]["factor"], errors="coerce") if len(match) == 1 else pd.NA
            if pd.isna(emission) or pd.isna(factor):
                continue
            rows.append({
                "escenario": row["Escenario"],
                "etapa": int(row["Etapa"]),
                "nombre_etapa": _stage_name(row["Escenario"], row["Etapa"]),
                "categoria_impacto": category,
                "sustancia": substance,
                "emision": emission,
                "unidad_emision": "kg NO₂/año" if substance == "NOx as NO2" else f"kg {substance}/año",
                "factor_caracterizacion": factor,
                "unidad_factor": match.iloc[0]["unidad_factor"],
                "resultado_equivalente": emission * factor,
                "unidad_equivalente": eq_unit + "/ano",
                "fuente_factor": "Environmental Footprint 3.1, JRC",
                "observaciones": "",
            })
    for _, row in impacts.iterrows():
        for column, substance, flow in [("co2_fosil_diesel_kg", "CO2 fósil (diésel)", "Carbon dioxide (fossil)"),
                                         ("ch4_fosil_diesel_kg", "CH4 fósil (diésel)", "Methane (fossil)"),
                                         ("n2o_combustion_diesel_kg", "N2O (diésel)", "Nitrous oxide")]:
            cf = factors[(factors["flujo_elemental"] == flow) & factors["categoria_impacto"].eq("Cambio climático")].iloc[0]
            rows.append({"escenario": row["Escenario"], "etapa": int(row["Etapa"]), "nombre_etapa": _stage_name(row["Escenario"], row["Etapa"]),
                         "categoria_impacto": "Cambio climático", "sustancia": substance, "emision": row[column], "unidad_emision": "kg/año",
                         "factor_caracterizacion": cf["factor"], "unidad_factor": cf["unidad_factor"],
                         "resultado_equivalente": row[column] * cf["factor"], "unidad_equivalente": "kg CO2-eq/año",
                         "fuente_factor": "Emisión física IMN; caracterización EF 3.1", "observaciones": "Combustión de diésel"})
        rows.append({"escenario": row["Escenario"], "etapa": int(row["Etapa"]), "nombre_etapa": _stage_name(row["Escenario"], row["Etapa"]),
                     "categoria_impacto": "Cambio climático", "sustancia": "Electricidad operativa (IMN)", "emision": "", "unidad_emision": "no aplica",
                     "factor_caracterizacion": "", "unidad_factor": "no aplica", "resultado_equivalente": row["clima_electricidad_imn_kg_co2eq"],
                     "unidad_equivalente": "kg CO2-eq/año", "fuente_factor": "IMN: consumo 2025", "observaciones": "Resultado agregado; no emisión elemental"})
    table = pd.DataFrame(rows)
    table["resultado_por_kg_estiercol_fresco"] = table["resultado_equivalente"] / _functional_reference()
    return _write(table, "tabla_07_impactos_por_etapa.csv")


def tabla_08_impactos_totales_por_escenario() -> Path:
    totals = _read_csv("acv_impacto_total_por_escenario.csv")
    rows = []
    for _, row in totals.iterrows():
        for category, (column, unit) in SCIENTIFIC_CATEGORIES.items():
            climate = category == "Cambio climático"
            rows.append({
                "escenario": row["Escenario"],
                "categoria_impacto": category,
                "resultado_total": row[column],
                "unidad": f"{unit}/año",
                "resultado_por_kg_estiercol_fresco": row[f"{column}_por_kg_estiercol_fresco"],
                "unidad_funcional": f"{unit}/kg de estiércol fresco",
                "referencia_anual_kg": row["referencia_funcional_estiercol_fresco_kg"],
                "fuente": "processed/acv_impacto_total_por_escenario.csv",
                "observaciones": "Suma por etapa; clima combinado IMN y EF 3.1" if climate else "Suma de impactos EF 3.1 por etapa",
                **({c: row[c] for c in (
                    "clima_manejo_ef31_kg_co2eq", "clima_electricidad_imn_kg_co2eq",
                    "clima_diesel_ef31_kg_co2eq", "clima_recursos_operativos_kg_co2eq",
                )} if climate else {}),
            })
    return _write(pd.DataFrame(rows), "tabla_08_impactos_totales_por_escenario.csv")


def tabla_09_comparacion_escenarios() -> Path:
    totals = _read_csv("acv_impacto_total_por_escenario.csv").set_index("Escenario")
    rows = []
    for category, (col, unit) in SCIENTIFIC_CATEGORIES.items():
        a = float(totals.loc["A", col])
        b = float(totals.loc["B", col])
        diff = b - a
        a_functional, b_functional = totals.loc[["A", "B"], f"{col}_por_kg_estiercol_fresco"]
        rows.append({
            "categoria_impacto": category,
            "escenario_A": a,
            "escenario_B": b,
            "unidad": f"{unit}/año",
            "diferencia_absoluta_B_menos_A": diff,
            "diferencia_porcentual_B_vs_A": 100 * diff / a if a else pd.NA,
            "reduccion_porcentual_A_vs_B": 100 * diff / b if b else pd.NA,
            "A_por_kg_estiercol_fresco": a_functional,
            "B_por_kg_estiercol_fresco": b_functional,
            "diferencia_B_menos_A_por_kg_estiercol_fresco": b_functional - a_functional,
            "unidad_funcional": f"{unit}/kg de estiércol fresco",
            "escenario_con_mayor_impacto": "A" if a > b else "B" if b > a else "Iguales",
            "fuente": "processed/acv_impacto_total_por_escenario.csv",
            "observaciones": "Comparación de los resultados del ledger productivo de N total y TAN propagado entre etapas",
        })
    return _write(pd.DataFrame(rows), "tabla_09_comparacion_escenarios.csv")


def tabla_10_procedencia_datos_icv(*, output_dir: Path = OUTPUTS) -> Path:
    """Genera la matriz académica de procedencia sin recalcular el inventario."""

    rows = build_provenance_rows()
    return _write(pd.DataFrame(rows)[academic_columns()], "tabla_10_procedencia_datos_icv.csv", output_dir)


def tabla_11_trazabilidad_metodologica_a1_b2(*, output_dir: Path = OUTPUTS) -> Path:
    """Genera la vista académica detallada sin recalcular el modelo científico."""

    rows = build_methodological_rows()
    return _write(
        pd.DataFrame(rows)[methodological_columns()],
        "tabla_11_trazabilidad_metodologica_a1_b2.csv",
        output_dir,
    )


def tabla_12_caracterizacion_por_campana() -> Path:
    summary = _read_csv("muestreos_resumen_intrajornada.csv")
    integrated = _read_csv(INTEGRATION_FILENAME)
    eligible = integrated[["material", "variable", "jornadas_elegibles"]].copy()
    eligible["jornada"] = eligible.pop("jornadas_elegibles").str.split(";")
    summary = summary.merge(eligible.explode("jornada"), on=["jornada", "material", "variable"],
                            validate="one_to_one")
    # Los recuentos pertenecen a cada determinación y no son aditivos entre variables.
    fields = {
        "jornada": "Campaña", "material": "Material", "variable": "Determinación",
        "metodo": "Método", "unidad": "Unidad", "base": "Base",
        "numero_muestras_compuestas": "Muestras compuestas",
        "numero_replicas_analiticas": "Réplicas analíticas elegibles",
        "numero_datos_validos": "Determinaciones elegibles",
        "numero_observaciones_excluidas": "Determinaciones excluidas",
        "promedio_jornada": "Media de campaña",
        "desviacion_estandar_entre_muestras": "DE entre muestras compuestas",
        "desviacion_analitica_intramuestra_media": "Media de las DE analíticas intramuestra",
        "minimo_entre_muestras": "Mínimo entre muestras compuestas",
        "maximo_entre_muestras": "Máximo entre muestras compuestas",
    }
    summary[["base", "unidad"]] = [
        _experimental_basis(row.material, row.variable) for row in summary.itertuples()
    ]
    summary["material"] = summary["material"].map(MATERIAL_LABELS)
    summary["variable"] = summary["variable"].map(VARIABLE_LABELS)
    return _write(summary[list(fields)].rename(columns=fields), "tabla_12_caracterizacion_por_campana.csv")


def tabla_13_transformacion_masa() -> Path:
    mass = _read_csv("muestreos_transformacion_masa_interjornada.csv")
    fields = {
        "jornada": "Campaña o integración",
        "materia_seca_fresco": "Materia seca del estiércol fresco (% m/m húmeda)",
        "materia_seca_precompostado": "Materia seca del precompostado (% m/m húmeda)",
        "cenizas_fresco": "Cenizas del estiércol fresco (% m/m seca)",
        "cenizas_precompostado": "Cenizas del precompostado (% m/m seca)",
        "mass_ratio_precomp_over_fresh": "Factor de retención de masa húmeda (kg/kg)",
        "mass_loss_pct": "Disminución inferida de masa húmeda (%)",
    }
    mass["jornada"] = mass["jornada"].fillna("Media M1–M3")
    mass["mass_ratio_precomp_over_fresh"] = mass["mass_ratio_precomp_over_fresh"].fillna(mass["mass_ratio_integrado"])
    mass["mass_loss_pct"] = mass["mass_loss_pct"].fillna(mass["mass_loss_pct_integrado"])
    return _write(mass[list(fields)].rename(columns=fields), "tabla_13_transformacion_masa.csv")


def tabla_14_balance_n_tan() -> Path:
    ledger = _read_csv("reactive_n_ledger.csv")
    fields = {
        "chain": "Secuencia", "stage": "Etapa del sistema",
        "n_total_in_kg": "N total de entrada", "tan_in_kg": "TAN de entrada",
        "nh3_n_kg": "NH₃-N directo",
        "nox_n_kg": "NOₓ-N directo", "n2_n_kg": "N₂-N directo", "n2o_n_direct_kg": "N₂O-N directo",
        "n_water_loss_kg": "Pérdida hídrica primaria del manejo",
        "n_leach_runoff_kg": "N atribuido a lixiviación y escorrentía en suelo",
        "n2o_n_indirect_vol_kg": "N₂O-N indirecto por volatilización",
        "n2o_n_indirect_leach_kg": "N₂O-N indirecto por lixiviación",
        "n_total_out_kg": "N total remanente del manejo",
        "n_returned_emep_kg": "N retornado según EMEP",
        "soil_n_remaining_after_direct_losses_kg": "N residual contable en suelo",
        "tan_out_kg": "TAN remanente", "mass_balance_residual_kg": "Residuo del cierre",
    }
    fields = {key: f"{label} (kg N/año)" if key.endswith("_kg") else label
              for key, label in fields.items()}
    return _write(ledger[list(fields)].rename(columns=fields), "tabla_14_balance_n_tan.csv")


def tabla_15_recursos_operativos() -> Path:
    resources = _read_csv("acv_inventario_recursos_operativos.csv")
    resources["nombre_etapa"] = [_stage_name(row.escenario, row.etapa) for row in resources.itertuples()]
    fields = {
        "nombre_etapa": "Etapa del sistema", "flujo": "Recurso",
        "cantidad_anual": "Cantidad anual", "unidad": "Unidad anual",
        "cantidad_por_unidad_funcional": "Cantidad por unidad funcional",
        "unidad_por_unidad_funcional": "Unidad funcional",
        "procedencia": "Uso", "periodo_representativo": "Período representado",
        "estado_lcia_actual": "Tratamiento en la evaluación de impactos",
    }
    return _write(resources[list(fields)].rename(columns=fields), "tabla_15_recursos_operativos.csv")


def diccionario_variables(*, output_dir: Path = OUTPUTS) -> Path:
    rows = [
        ("escenario", "Identificador del escenario de manejo", "A o B", "Tablas de escenarios y resultados"),
        ("etapa", "Numero de etapa dentro del escenario", "adimensional", "Scripts ACV_Escenario*.py"),
        ("nombre_etapa", "Nombre metodologico oficial de la etapa", "texto", "outputs/tablas_tesis/tabla_01_etapas_escenarios.csv"),
        ("tipo_muestra", "Tratamiento o material representado", "texto", "processed/acv_parametros_escenario_etapa.csv"),
        ("n_ex_pct", "Nitrogeno total reportado en laboratorio", "% N total", "processed/acv_parametros_escenario_etapa.csv"),
        ("n_ex_fraction", "Nitrógeno total como fracción másica", "kg N/kg masa húmeda", "En A2 representa un benchmark experimental húmedo y no reinicializa el ledger productivo"),
        ("masa_total_kg_eq", "Masa equivalente anual asociada al flujo representado en cada etapa; su composición y significado físico dependen de la etapa. En A4 y B2 incorpora estiércol y agua de lavado para representar la mezcla y el contraste de dilución. No constituye por sí sola una base general para escalar emisiones", "kg eq/ano", "processed/masa_total_escenario_etapa.csv"),
        ("valor", "Valor numerico de la variable reportada", "depende de unidad", "Tablas finales"),
        ("unidad", "Unidad explicita del valor reportado", "texto", "Tablas finales"),
        ("fuente_dato", "Archivo o fuente de origen del valor", "texto", "Tablas finales"),
        ("observaciones", "Notas metodologicas o advertencias de uso", "texto", "Tablas finales"),
        ("factor_caracterizacion", "Factor para convertir emisiones a equivalentes", "kg equivalente/kg sustancia", "processed/acv_factores_equivalencia.csv"),
        ("resultado_equivalente", "Resultado de impacto ambiental por sustancia", "kg CO2-eq/año, mol N-eq/año o kg N-eq/año", "tabla_07_impactos_por_etapa.csv"),
    ]
    df = pd.DataFrame(rows, columns=["variable", "definicion", "unidad", "fuente_o_calculo"])
    return _write(df, "diccionario_variables.csv", output_dir)


def _markdown_table(columns: list[str], rows) -> str:
    def line(cells) -> str:
        return "| " + " | ".join(str(cell).replace("|", r"\|") for cell in cells) + " |"

    return "\n".join([line(columns), line(["---"] * len(columns)), *(line(row) for row in rows)])


def _experimental_display(value: float, spread: float, material: str, variable: str) -> str:
    if variable == "Nitrógeno total" and material in {"Aguas verdes", "Purines"}:
        return fixed(value, 2, strip_trailing_zeros=False)
    if pd.notna(spread) and spread > 0:
        return estimate_with_uncertainty(value, spread)
    return significant(value, 3)


def resumen_resultados_para_redaccion() -> Path:
    from thesis_sensitivity_presentation import sensitivity_sections

    samples = pd.read_csv(OUTPUTS / "tabla_02_caracterizacion_muestras.csv", float_precision="round_trip")
    mass = _read_csv("masa_total_escenario_etapa.csv")
    ledger = _read_csv("reactive_n_ledger.csv")
    resources = _read_csv("acv_inventario_recursos_operativos.csv")
    emissions = pd.read_csv(OUTPUTS / "tabla_06_emisiones_por_etapa.csv", float_precision="round_trip")
    impacts = _read_csv("acv_impacto_por_etapa_escenario.csv")
    comparison = pd.read_csv(OUTPUTS / "tabla_09_comparacion_escenarios.csv", float_precision="round_trip")
    transformation = _read_csv("muestreos_transformacion_masa_interjornada.csv")
    integrated = transformation.loc[transformation["tipo_fila"].eq("integracion")].iloc[0]
    reference = _functional_reference()
    emissions_totals = (
        emissions.groupby(["escenario", "sustancia", "tipo_emision"], as_index=False)["valor"].sum()
    )
    benchmark = _read_csv("a2_ipcc_jjagwe_benchmark.csv")
    a2 = ledger[ledger["stage"].eq(STAGE_NAMES[("A", 2)])].iloc[0]
    a2_mass = mass.loc[mass["escenario"].eq("A") & mass["etapa"].eq(2), "boniga_kg"].item()
    a2_param = _read_csv("acv_parametros_escenario_etapa.csv").query("escenario == 'A' and etapa == 2").iloc[0]
    a2_n_wet_pct = a2_param["n_ex_pct"] * a2_param["materia_seca_pct"] / 100

    lines = [
        "# Resultados de la corrida definitiva M3",
        "",
        f"Unidad funcional: 1 kg de estiércol fresco manejado. La referencia anual común es de {significant(reference, 5)} kg/año. Las tablas de soporte conservan los valores de cálculo.",
        "",
        "## Caracterización experimental",
        "",
        "Para cada determinación comparable se promediaron primero las réplicas de cada muestra compuesta y después las muestras compuestas de cada campaña. Cada campaña elegible tuvo el mismo peso temporal. La desviación estándar (DE) describe la dispersión entre los promedios observados. La tabla de caracterización por campaña conserva la dispersión entre muestras compuestas y los recuentos por determinación. La interpretación se limita a las campañas observadas.",
        "",
        _markdown_table(
            ["Material", "Determinación", "Base", "Unidad", "Método", "Campañas", "Media (± DE cuando se muestra)"],
            ((r.tipo_muestra, r.variable, r.base, r.unidad, r.metodo, r.jornada_muestreo.replace(";", "–"),
              _experimental_display(r.valor, r.desviacion_estandar, r.tipo_muestra, r.variable))
             for r in samples.itertuples()),
        ),
        "",
        "Para el N total de los líquidos se presentan dos posiciones decimales en porcentaje, conforme al reporte del Centro de Investigaciones Agronómicas (CIA). Los valores internos se conservan para el cálculo y el contraste descriptivo entre campañas. M1 aporta solamente especiación de N líquido para trazabilidad. La densidad, el carbono y la relación C/N son descriptivos. El N y C del precompostado proceden de la muestra acondicionada a 80 °C durante 48 h para combustión seca. La humedad y la materia seca provienen de la gravimetría independiente a 105 °C durante 16 h.",
        "",
        "En M1 las muestras gravimétricas de cada sólido y las remitidas a LASA o CIA fueron físicamente distintas. En M2 las mismas muestras compuestas vincularon laboratorios. En M3, BI31 y BI32 se excluyeron de cenizas y sólidos volátiles del precompostado, y la tercera muestra compuesta conserva una sola determinación elegible de incineración. Las determinaciones de humedad y materia seca correspondientes siguen siendo elegibles.",
        "",
        "## Transformación de masa y balance por etapa",
        "",
        f"El factor de retención de masa húmeda de A1 a A2 fue {significant(integrated['mass_ratio_integrado'], 4)} kg/kg, con una disminución inferida de {fixed(integrated['mass_loss_pct_integrado'], 1)} %. Se integraron los tres factores de campaña calculados por separado mediante conservación de cenizas. La masa de A2 es inferida y el complemento carece de una atribución medida a agua o sólidos.",
        "",
        _markdown_table(
            ["Etapa del sistema", "Componente de estiércol (kg/año)", "Agua (L/año)", "Masa equivalente (kg eq/año)"],
            ((_stage_name(r.escenario, r.etapa), significant(r.boniga_kg), significant(r.agua_l),
              significant(r.masa_total_kg_eq)) for r in mass.itertuples()),
        ),
        "",
        "La masa de A3 y B1 representa el componente de estiércol para el cálculo del almacenamiento. Las mezclas teóricas de A4 y B2 incorporan el agua de lavado. Las etapas consecutivas representan transferencias y sus masas no se suman como entradas independientes.",
        "",
        "## Balance secuencial de nitrógeno",
        "",
        _markdown_table(
            ["Etapa del sistema", "N de entrada", "TAN de entrada", "N remanente del manejo", "N residual en suelo", "TAN remanente"],
            ((r.stage, *(significant(getattr(r, f)) if pd.notna(getattr(r, f)) else "—" for f in (
                "n_total_in_kg", "tan_in_kg", "n_total_out_kg", "soil_n_remaining_after_direct_losses_kg", "tan_out_kg",
            ))) for r in ledger.itertuples()),
        ),
        "",
        "Las cargas están en kg N/año. TAN designa el nitrógeno amoniacal total. El N retornado según la guía europea de inventarios de emisiones (EMEP/EEA) se informa por separado del N residual contable del suelo. Las emisiones indirectas se atribuyen a pérdidas ya registradas en las rutas primarias. En A1, la cantidad atribuida a lixiviación y escorrentía en suelo es una fracción del drenaje primario.",
        "",
        f"En A2, el N experimental en base húmeda fue {significant(a2_n_wet_pct, 3)} % m/m al aplicar la fracción gravimétrica de materia seca. Sobre la masa inferida de entrada equivale a {significant(a2_n_wet_pct * a2_mass / 100, 3)} kg N/año, frente a {significant(a2['n_total_in_kg'], 3)} kg N/año propagados desde A1. La referencia experimental se conserva para contraste.",
        "",
        "El contraste de A2 con Jjagwe et al. (2019) conserva la base común y separa las emisiones directas del indicador climático armonizado.",
        "",
        _markdown_table(
            ["Indicador", "Unidad", "Estimación del estudio", "Referencia experimental"],
            ((clean_academic_label(r.indicador), clean_academic_label(r.unidad), significant(r.valor_ipcc, 3),
              significant(r.valor_experimental, 3)) for r in benchmark.itertuples()),
        ),
        "",
        "## Recursos operativos y emisiones",
        "",
        _markdown_table(
            ["Etapa del sistema", "Recurso", "Cantidad anual", "Unidad anual", "Cantidad por unidad funcional", "Unidad"],
            ((_stage_name(r.escenario, r.etapa), r.flujo, significant(r.cantidad_anual), r.unidad,
              significant(r.cantidad_por_unidad_funcional), r.unidad_por_unidad_funcional)
             for r in resources.itertuples()),
        ),
        "",
        _markdown_table(
            ["Escenario", "Sustancia", "Tipo de emisión", "kg/año"],
            ((r.escenario, "NOₓ como NO₂" if r.sustancia == "NOx" else clean_academic_label(r.sustancia),
              r.tipo_emision, significant(r.valor))
             for r in emissions_totals.itertuples()),
        ),
        "",
        "El diésel se caracteriza con EF 3.1 a partir de las emisiones físicas estimadas con los factores del Instituto Meteorológico Nacional (IMN). La electricidad se incorpora como aporte climático agregado del IMN.",
        "",
        "## Impactos por etapa y comparación",
        "",
        _markdown_table(
            ["Etapa del sistema", "Cambio climático (kg CO₂-eq/año)", "Eutrofización terrestre (mol N-eq/año)", "Eutrofización marina (kg N-eq/año)"],
            ((_stage_name(r["Escenario"], r["Etapa"]), *(significant(r[c]) for c, _ in SCIENTIFIC_CATEGORIES.values()))
             for _, r in impacts.iterrows()),
        ),
        "",
        _markdown_table(
            ["Categoría", "Unidad anual", "A anual", "B anual", "A por kg", "B por kg", "Unidad por kg de estiércol fresco"],
            ((r.categoria_impacto, r.unidad, significant(r.escenario_A), significant(r.escenario_B),
              significant(r.A_por_kg_estiercol_fresco), significant(r.B_por_kg_estiercol_fresco), r.unidad_funcional)
             for r in comparison.itertuples()),
        ),
        "",
        "La reducción de A respecto a B usa (B − A)/B. El incremento de B respecto a A usa (B − A)/A.",
        "",
        _markdown_table(
            ["Categoría", "Reducción de A respecto a B (%)", "Incremento de B respecto a A (%)"],
            ((r.categoria_impacto, fixed(r.reduccion_porcentual_A_vs_B, 1), fixed(r.diferencia_porcentual_B_vs_A, 1))
             for r in comparison.itertuples()),
        ),
        "",
        *sensitivity_sections(_markdown_table),
    ]
    path = OUTPUTS / "resumen_resultados_para_redaccion.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def tablas_academicas_para_word() -> Path:
    word_dir = OUTPUTS / "tablas_word"
    word_dir.mkdir(parents=True, exist_ok=True)

    def write_word(df: pd.DataFrame, name: str) -> None:
        cleaned = df.copy()
        cleaned.columns = [clean_academic_label(column) for column in cleaned.columns]
        for column in cleaned.columns:
            if not pd.api.types.is_numeric_dtype(cleaned[column]):
                cleaned[column] = cleaned[column].map(
                    lambda value: clean_academic_label(value) if pd.notna(value) else ""
                )
        cleaned.to_csv(word_dir / name, index=False, encoding="utf-8-sig")

    characterization = pd.read_csv(OUTPUTS / "tabla_02_caracterizacion_muestras.csv", float_precision="round_trip")
    experimental_columns = {
        "tipo_muestra": "Material", "variable": "Determinación", "base": "Base", "unidad": "Unidad",
        "metodo": "Método", "jornada_muestreo": "Campañas", "valor": "Media entre campañas",
        "desviacion_estandar": "DE entre campañas",
    }
    write_word(characterization[list(experimental_columns)].rename(columns=experimental_columns),
               "apendice_D_caracterizacion_muestras_word.csv")

    flows = pd.read_csv(OUTPUTS / "tabla_03_flujos_icv.csv", float_precision="round_trip")
    flows = flows[flows["flujo"] == "Masa equivalente total"].copy()
    flows["Etapa del sistema"] = flows.apply(
        lambda row: f"{str(row['escenario']).upper()}{int(row['etapa'])}: "
        f"{_stage_short_name(row['escenario'], row['etapa'])}",
        axis=1,
    )
    write_word(
        flows[["escenario", "Etapa del sistema", "valor"]].rename(
            columns={"escenario": "Escenario", "valor": "Masa equivalente total (kg eq/año)"}
        ),
        "apendice_E_flujos_icv_word.csv",
    )

    parameters = pd.read_csv(OUTPUTS / "tabla_04_parametros_modelo_acv.csv", float_precision="round_trip")
    selected_parameters = parameters[
        parameters["parametro"].isin(
            ["Nitrogeno total reportado", "Nitrogeno total como fraccion masica", "MCF", "EF3"]
        )
    ]
    parameters_word = selected_parameters.pivot_table(
        index=["escenario", "etapa", "modelo_calculo", "sistema_manejo_ipcc"],
        columns="parametro",
        values="valor",
        aggfunc="first",
    ).reset_index()
    parameters_word["Etapa del sistema"] = parameters_word.apply(
        lambda row: f"{str(row['escenario']).upper()}{int(row['etapa'])}: "
        f"{_stage_short_name(row['escenario'], row['etapa'])}",
        axis=1,
    )
    parameters_word = parameters_word.rename(
        columns={
            "escenario": "Escenario",
            "modelo_calculo": "Modelo de estimación",
            "sistema_manejo_ipcc": "Sistema de manejo asignado",
            "Nitrogeno total reportado": "N total reportado (%)",
            "Nitrogeno total como fraccion masica": "Fracción másica de N",
        }
    )
    parameters_word["Modelo de estimación"] = parameters_word["Modelo de estimación"].replace({"ipcc": "IPCC"})
    parameters_word.loc[parameters_word["Etapa del sistema"].eq(STAGE_NAMES[("A", 2)]),
                        "Modelo de estimación"] = "IPCC, EMEP/EEA y Komakech et al. (2016)"
    write_word(
        parameters_word[
            [
                "Escenario",
                "Etapa del sistema",
                "Modelo de estimación",
                "Sistema de manejo asignado",
                "N total reportado (%)",
                "Fracción másica de N",
                "MCF",
                "EF3",
            ]
        ],
        "apendice_F_parametros_modelo_word.csv",
    )

    factors = pd.read_csv(OUTPUTS / "tabla_05_factores_emision_y_caracterizacion.csv", float_precision="round_trip")
    write_word(
        factors[
            [
                "tipo_factor",
                "sistema_o_compuesto",
                "factor",
                "valor",
                "unidad",
                "referencia_metodologica",
            ]
        ].rename(
            columns={
                "tipo_factor": "Tipo de factor",
                "sistema_o_compuesto": "Sistema o compuesto evaluado",
                "factor": "Factor",
                "valor": "Valor",
                "unidad": "Unidad",
                "referencia_metodologica": "Referencia metodológica",
            }
        ),
        "apendice_G_factores_caracterizacion_word.csv",
    )

    emissions = pd.read_csv(OUTPUTS / "tabla_06_emisiones_por_etapa.csv", float_precision="round_trip")
    emissions_word = emissions.groupby(["escenario", "sustancia"], as_index=False)["valor"].sum()
    emissions_word = emissions_word.pivot(
        index="escenario", columns="sustancia", values="valor"
    ).reset_index().rename_axis(None, axis=1)
    write_word(emissions_word.rename(columns={"escenario": "Escenario"}), "apendice_H_emisiones_word.csv")

    impacts = pd.read_csv(OUTPUTS / "tabla_07_impactos_por_etapa.csv", float_precision="round_trip")
    impacts_word = impacts.groupby(
        ["escenario", "etapa", "categoria_impacto"], as_index=False
    )["resultado_equivalente"].sum()
    impacts_word = impacts_word.pivot(
        index=["escenario", "etapa"],
        columns="categoria_impacto",
        values="resultado_equivalente",
    ).reset_index().rename_axis(None, axis=1)
    impacts_word["Etapa del sistema"] = impacts_word.apply(
        lambda row: f"{str(row['escenario']).upper()}{int(row['etapa'])}: "
        f"{_stage_short_name(row['escenario'], row['etapa'])}",
        axis=1,
    )
    write_word(
        impacts_word.drop(columns=["etapa"]).rename(columns={"escenario": "Escenario"}),
        "apendice_I_impactos_por_etapa_word.csv",
    )

    totals = pd.read_csv(OUTPUTS / "tabla_08_impactos_totales_por_escenario.csv", float_precision="round_trip")
    total_columns = {
        "escenario": "Escenario", "categoria_impacto": "Categoría de impacto", "resultado_total": "Impacto anual",
        "unidad": "Unidad anual", "resultado_por_kg_estiercol_fresco": "Impacto por unidad funcional",
        "unidad_funcional": "Unidad funcional",
    }
    write_word(totals[list(total_columns)].rename(columns=total_columns), "apendice_J_impactos_totales_word.csv")

    comparison = pd.read_csv(OUTPUTS / "tabla_09_comparacion_escenarios.csv", float_precision="round_trip")
    write_word(
        comparison[
            [
                "categoria_impacto",
                "escenario_A",
                "escenario_B",
                "unidad",
                "diferencia_absoluta_B_menos_A",
                "diferencia_porcentual_B_vs_A",
                "reduccion_porcentual_A_vs_B",
                "escenario_con_mayor_impacto",
            ]
        ].rename(columns={
            "categoria_impacto": "Categoría de impacto",
            "unidad": "Unidad anual",
            "reduccion_porcentual_A_vs_B": "Reducción de A respecto a B (%)",
            "diferencia_porcentual_B_vs_A": "Incremento de B respecto a A (%)",
        }),
        "apendice_K_comparacion_escenarios_word.csv",
    )

    provenance = pd.read_csv(OUTPUTS / "tabla_10_procedencia_datos_icv.csv", float_precision="round_trip")
    write_word(
        provenance[academic_columns()].rename(
            columns={
                "variable_o_familia": "Variable o familia de variables",
                "etapas": "Etapa del sistema",
                "valor_o_tipo_informacion": "Valor o tipo de información",
                "procedencia_academica": "Procedencia académica",
                "subtipo_procedencia": "Subtipo de procedencia",
                "tratamiento_tfg": "Tratamiento dentro del TFG",
                "fuente_concreta": "Fuente concreta",
                "uso_metodologico": "Uso metodológico",
            }
        ),
        "apendice_L_procedencia_datos_icv_word.csv",
    )

    methodology = pd.read_csv(OUTPUTS / "tabla_11_trazabilidad_metodologica_a1_b2.csv", float_precision="round_trip")
    write_word(
        methodology[methodological_columns()].rename(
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
                "procedencia_dato_factor": "Procedencia",
                "fuente_metodologica": "Fuente metodológica",
                "salida_o_uso_posterior": "Salida o uso posterior",
            }
        ),
        "apendice_M_trazabilidad_metodologica_a1_b2_word.csv",
    )
    return word_dir


def main() -> None:
    from validate_acv_outputs import main as validate_current_acv

    validate_current_acv()
    writers = [
        tabla_00_unidad_funcional_y_supuestos,
        tabla_01_etapas_escenarios,
        tabla_02_caracterizacion_muestras,
        tabla_03_flujos_icv,
        tabla_04_parametros_modelo_acv,
        tabla_05_factores_emision_y_caracterizacion,
        tabla_06_emisiones_por_etapa,
        tabla_07_impactos_por_etapa,
        tabla_08_impactos_totales_por_escenario,
        tabla_09_comparacion_escenarios,
        tabla_10_procedencia_datos_icv,
        tabla_11_trazabilidad_metodologica_a1_b2,
        tabla_12_caracterizacion_por_campana,
        tabla_13_transformacion_masa,
        tabla_14_balance_n_tan,
        tabla_15_recursos_operativos,
        diccionario_variables,
        resumen_resultados_para_redaccion,
        tablas_academicas_para_word,
    ]
    for writer in writers:
        path = writer()
        print(f"Generado: {path}")


if __name__ == "__main__":
    main()
