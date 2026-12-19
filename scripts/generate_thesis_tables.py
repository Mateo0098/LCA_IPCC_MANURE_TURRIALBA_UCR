from __future__ import annotations

from pathlib import Path
import re

import pandas as pd

from academic_text_utils import clean_academic_label, clean_annual_units
from inventory_data_provenance import academic_columns, build_provenance_rows
from methodological_traceability import (
    academic_columns as methodological_columns,
    build_detailed_rows as build_methodological_rows,
)
from acv_experimental_inputs import require_acv_promotion_ready
from sampling_integration_rules import INTEGRATION_FILENAME
from quantitative_comparison import dominant


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED = PROJECT_ROOT / "processed"
OUTPUTS = PROJECT_ROOT / "outputs" / "tablas_tesis"


STAGE_NAMES = {
    ("A", 1): "Etapa 1: Precomposteo",
    ("A", 2): "Etapa 2: Lombricompostaje",
    ("A", 3): "Etapa 3: Almacenamiento de aguas verdes",
    ("A", 4): "Etapa 4: Aplicación de aguas verdes en campos de pastoreo",
    ("B", 1): "Etapa 1: Almacenamiento de purines",
    ("B", 2): "Etapa 2: Aplicación de purines en campo de pastoreo",
}

STAGE_SHORT_NAMES = {
    ("A", 1): "Precomposteo",
    ("A", 2): "Lombricompostaje",
    ("A", 3): "Almacenamiento de aguas verdes",
    ("A", 4): "Aplicación de aguas verdes en campos de pastoreo",
    ("B", 1): "Almacenamiento de purines",
    ("B", 2): "Aplicación de purines en campo de pastoreo",
}

ELEMENTARY_FLOW_LABELS = {'Methane biogenic': 'Metano biogénico del manejo', 'Nitrous oxide': 'Óxido nitroso', 'Ammonia': 'Amoniaco', 'Nitrogen oxides': 'Óxidos de nitrógeno como NO2', 'Nitrate': 'Nitrato', 'Carbon dioxide (fossil)': 'Dióxido de carbono fósil', 'Methane (fossil)': 'Metano fósil'}

SCENARIO_NAMES = {
    "A": "Lombricompostaje y aplicación de aguas verdes",
    "B": "Aplicación directa de purines en campo",
}

EMISSION_META = {
    "CO2_medido": ("CO2", "Dioxido de carbono", "kg CO2/ano", "No aplica en la ruta IPCC vigente", "No aplica"),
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
    return pd.read_csv(PROCESSED / name)


def _stage_name(escenario: object, etapa: object) -> str:
    try:
        key = (str(escenario).strip().upper(), int(etapa))
    except (TypeError, ValueError):
        return ""
    return STAGE_NAMES.get(key, "")


def _stage_short_name(escenario: object, etapa: object) -> str:
    try:
        key = (str(escenario).strip().upper(), int(etapa))
    except (TypeError, ValueError):
        return ""
    return STAGE_SHORT_NAMES.get(key, "")


def _write(df: pd.DataFrame, name: str) -> Path:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    path = OUTPUTS / name
    cleaned = df.copy()
    for column in cleaned.select_dtypes(include=["object"]).columns:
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
    material_labels = {
        "estiércol fresco": "Estiércol fresco",
        "estiércol precompostado": "Estiércol precompostado",
        "aguas verdes": "Aguas verdes",
        "purines": "Purines",
    }
    variable_labels = {
        "humedad": "Humedad",
        "materia seca": "Materia seca",
        "cenizas": "Cenizas",
        "sólidos volátiles": "Solidos volatiles",
        "N total": "Nitrogeno total",
        "densidad": "Densidad",
        "carbono": "Carbono",
        "relación C/N": "Relación C/N",
    }
    rows: list[dict[str, object]] = []
    for _, row in integration.iterrows():
        value = row.get("valor_integrado", "")
        if pd.isna(value) or str(value).strip() == "":
            continue
        material = str(row["material"]).strip()
        variable = str(row["variable"]).strip()
        rows.append({
            "tipo_muestra": material_labels.get(material, material),
            "tratamiento_laboratorio": material_labels.get(material, material),
            "jornada_muestreo": row.get("jornadas_elegibles", ""),
            "numero_muestras_solidos": "",
            "numero_muestras_nitrogeno": "",
            "variable": variable_labels.get(variable, variable),
            "valor": value,
            "unidad": "% N total" if variable == "N total" else row.get("unidad", ""),
            "desviacion_estandar": row.get("desviacion_estandar_entre_jornadas", ""),
            "estado_integracion": row.get("estado_integracion", ""),
            "observaciones": row.get("observacion_metodologica", ""),
            "fuente_dato": f"processed/{INTEGRATION_FILENAME}",
        })

    return _write(pd.DataFrame(rows), "tabla_02_caracterizacion_muestras.csv")


def tabla_03_flujos_icv() -> Path:
    mass = _read_csv("masa_total_escenario_etapa.csv")
    rows = []
    flow_defs = [
        ("boniga_kg", "Estiercol sólido o purín", "kg/ano", "fuente_agua_boniga"),
        ("agua_l", "Aguas verdes", "L/ano", "fuente_agua_boniga"),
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
            return "Purín almacenado"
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
    return _write(pd.DataFrame(rows), "tabla_03_flujos_icv.csv")


def tabla_04_parametros_modelo_acv() -> Path:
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
    resources = _read_csv("acv_inventario_recursos_operativos.csv")
    for _, row in resources.iterrows():
        rows.append({
            "escenario": row["escenario"], "etapa": int(row["etapa"]),
            "nombre_etapa": _stage_name(row["escenario"], row["etapa"]),
            "flujo": row["flujo"], "valor": row["cantidad_anual"], "unidad": row["unidad"],
            "fuente": row["procedencia"], "formula_origen": "Parámetros operativos canónicos",
            "observaciones": row["estado_lcia_actual"],
        })

    return _write(pd.DataFrame(rows), "tabla_04_parametros_modelo_acv.csv")


def tabla_05_factores_emision_y_caracterizacion() -> Path:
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

    return _write(pd.DataFrame(rows), "tabla_05_factores_emision_y_caracterizacion.csv")


def tabla_06_emisiones_por_etapa() -> Path:
    emissions = _read_csv("ACV_resumen_emisiones.csv")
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
                         "unidad": "kg/año", "ecuacion_utilizada": "Consumo anual por factor físico IMN; conversión explícita de g a kg",
                         "fuente_factor_emision": "IMN, pp. 3–4", "masa_total_kg_eq": "",
                         "observaciones": "Emisión operativa separada del manejo del estiércol; N2O molecular"})
    return _write(pd.DataFrame(rows), "tabla_06_emisiones_por_etapa.csv")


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
                "unidad_emision": emission_col.replace("_total_kg", "").upper().replace("CO2", "kg CO2").replace("CH4", "kg CH4").replace("N2O", "kg N2O").replace("NH3", "kg NH3").replace("NO3", "kg NO3"),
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
    return _write(pd.DataFrame(rows), "tabla_07_impactos_por_etapa.csv")


def tabla_08_impactos_totales_por_escenario() -> Path:
    totals = _read_csv("acv_impacto_total_por_escenario.csv")
    rows = []
    for _, row in totals.iterrows():
        rows.extend([
            {
                "escenario": row["Escenario"],
                "categoria_impacto": "Cambio climático",
                "resultado_total": row["impacto_calentamiento_global_kg_co2eq"],
                "unidad": "kg CO2-eq/ano",
                "fuente": "processed/acv_impacto_total_por_escenario.csv",
                "observaciones": "Suma por etapa; clima combinado IMN y EF 3.1",
                **{c: row[c] for c in ["clima_manejo_ef31_kg_co2eq", "clima_electricidad_imn_kg_co2eq", "clima_diesel_ef31_kg_co2eq", "clima_recursos_operativos_kg_co2eq"]},
            },
            {
                "escenario": row["Escenario"],
                "categoria_impacto": "Eutrofización terrestre",
                "resultado_total": row["impacto_eutrofizacion_terrestre_mol_neq"],
                "unidad": "mol N-eq/año",
                "fuente": "processed/acv_impacto_total_por_escenario.csv",
                "observaciones": "Suma de impactos por etapa",
            },
            {"escenario": row["Escenario"], "categoria_impacto": "Eutrofización marina",
             "resultado_total": row["impacto_eutrofizacion_marina_kg_neq"], "unidad": "kg N-eq/año",
             "fuente": "processed/acv_impacto_total_por_escenario.csv", "observaciones": "Suma de impactos por etapa"},
        ])
    return _write(pd.DataFrame(rows), "tabla_08_impactos_totales_por_escenario.csv")


def tabla_09_comparacion_escenarios() -> Path:
    totals = _read_csv("acv_impacto_total_por_escenario.csv").set_index("Escenario")
    rows = []
    defs = [
        ("Cambio climático", "impacto_calentamiento_global_kg_co2eq", "kg CO2-eq/año"),
        ("Eutrofización terrestre", "impacto_eutrofizacion_terrestre_mol_neq", "mol N-eq/año"),
        ("Eutrofización marina", "impacto_eutrofizacion_marina_kg_neq", "kg N-eq/año"),
    ]
    for category, col, unit in defs:
        a = float(totals.loc["A", col])
        b = float(totals.loc["B", col])
        diff = b - a
        pct = (diff / a * 100.0) if a != 0 else pd.NA
        rows.append({
            "categoria_impacto": category,
            "escenario_A": a,
            "escenario_B": b,
            "unidad": unit,
            "diferencia_absoluta_B_menos_A": diff,
            "diferencia_porcentual_B_vs_A": pct,
            "escenario_con_mayor_impacto": "A" if a > b else "B" if b > a else "Iguales",
            "fuente": "processed/acv_impacto_total_por_escenario.csv",
            "observaciones": "Comparación de los resultados del ledger productivo de N total y TAN propagado entre etapas",
        })
    return _write(pd.DataFrame(rows), "tabla_09_comparacion_escenarios.csv")


def tabla_10_procedencia_datos_icv() -> Path:
    """Genera la matriz académica de procedencia sin recalcular el inventario."""

    rows = build_provenance_rows()
    return _write(pd.DataFrame(rows)[academic_columns()], "tabla_10_procedencia_datos_icv.csv")


def tabla_11_trazabilidad_metodologica_a1_b2() -> Path:
    """Genera la vista académica detallada sin recalcular el modelo científico."""

    rows = build_methodological_rows()
    return _write(
        pd.DataFrame(rows)[methodological_columns()],
        "tabla_11_trazabilidad_metodologica_a1_b2.csv",
    )


def diccionario_variables() -> Path:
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
    return _write(df, "diccionario_variables.csv")


def resumen_resultados_para_redaccion() -> Path:
    flujos = pd.read_csv(OUTPUTS / "tabla_03_flujos_icv.csv")
    emisiones = pd.read_csv(OUTPUTS / "tabla_06_emisiones_por_etapa.csv")
    impactos = pd.read_csv(OUTPUTS / "tabla_07_impactos_por_etapa.csv")
    totales = pd.read_csv(OUTPUTS / "tabla_08_impactos_totales_por_escenario.csv")
    comparacion = pd.read_csv(OUTPUTS / "tabla_09_comparacion_escenarios.csv")

    masa = flujos[flujos["flujo"] == "Masa equivalente total"].copy()
    emisiones_tot = emisiones.groupby(["escenario", "sustancia"], as_index=False)["valor"].sum()
    impactos_etapa = (
        impactos.groupby(["escenario", "etapa", "nombre_etapa", "categoria_impacto"], as_index=False)[
            "resultado_equivalente"
        ]
        .sum()
        .pivot(index=["escenario", "etapa", "nombre_etapa"], columns="categoria_impacto", values="resultado_equivalente")
        .reset_index()
    )
    def stage_label(row: pd.Series) -> str:
        academic_name = re.sub(r"^Etapa\s+\d+:\s*", "", str(row["nombre_etapa"]))
        return f"{row['escenario']}{int(row['etapa'])}: {academic_name}"

    mass_candidates = {
        stage_label(row): float(row["valor"])
        for _, row in masa.iterrows()
    }
    mass_dominant = dominant(mass_candidates, decimals=2)
    emission_stage = emisiones.groupby(["escenario", "etapa", "nombre_etapa", "sustancia"], as_index=False)["valor"].sum()

    def emission_dominant(substance: str) -> str:
        subset = emission_stage[emission_stage["sustancia"] == substance]
        return dominant({
            stage_label(row): float(row["valor"])
            for _, row in subset.iterrows()
        }, decimals=6)[0]

    impact_dominants = {}
    for scenario in ("A", "B"):
        for category in ("Cambio climático", "Eutrofización terrestre", "Eutrofización marina"):
            subset = impactos_etapa[impactos_etapa["escenario"] == scenario]
            impact_dominants[(scenario, category)] = dominant({
                stage_label(row): float(row.get(category, 0.0))
                for _, row in subset.iterrows()
            }, decimals=9)[0]

    def markdown_table(df: pd.DataFrame) -> str:
        headers = [str(col) for col in df.columns]
        rows = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
        for _, record in df.iterrows():
            rows.append("| " + " | ".join(str(record[col]) for col in df.columns) + " |")
        return "\n".join(rows)

    lines = [
        "# Resumen de resultados para redaccion",
        "",
        "Este documento usa unicamente las tablas finales actuales de `outputs/tablas_tesis/`.",
        "",
        "El nitrógeno total reportado en porcentaje se expresa como fracción másica. En A2 se aplica además la materia seca gravimétrica para construir el benchmark experimental húmedo; el ledger productivo recibe N total y TAN propagados desde A1.",
        "",
        "## Nomenclatura oficial de etapas",
        "",
        "| Escenario | Etapa | Codigo | Nombre oficial |",
        "|---|---:|---|---|",
    ]
    for (escenario, etapa), nombre in STAGE_NAMES.items():
        lines.append(f"| {escenario} | {etapa} | {escenario}{etapa} | {nombre} |")

    lines.extend(
        [
            "",
            "## 6.2 Flujos del inventario de ciclo de vida",
            "",
            "| Escenario | Etapa | Codigo | Nombre de etapa | Masa equivalente total (kg eq/ano) |",
            "|---|---:|---|---|---:|",
        ]
    )
    for _, row in masa.sort_values(["escenario", "etapa"]).iterrows():
        code = f"{row['escenario']}{int(row['etapa'])}"
        lines.append(
            f"| {row['escenario']} | {int(row['etapa'])} | {code} | {row['nombre_etapa']} | {row['valor']} |"
        )
    lines.extend(
        [
            "",
            f"{mass_dominant[0]} presenta la mayor masa equivalente total, con {mass_dominant[1]} kg eq/año.",
            "",
            "## 6.4 Emisiones estimadas por etapa y escenario",
            "",
            "| Escenario | Sustancia | Emision total anual |",
            "|---|---|---:|",
        ]
    )
    for _, row in emisiones_tot.sort_values(["escenario", "sustancia"]).iterrows():
        lines.append(f"| {row['escenario']} | {row['sustancia']} | {row['valor']} |")
    lines.extend(
        [
            "",
            f"{emission_dominant('CH4')} es la mayor fuente de CH4; {emission_dominant('NH3')} de NH3; "
            f"{emission_dominant('NO3')} de NO3; y {emission_dominant('N2O')} de N2O. "
            "A2, correspondiente a la Etapa 2: Lombricompostaje, se estimó mediante la arquitectura híbrida IPCC–EMEP–Komakech vigente.",
            "",
            "## 6.5 Impactos ambientales por etapa",
            "",
            "| Escenario | Etapa | Codigo | Nombre de etapa | Cambio climático | Eutrofización terrestre | Eutrofización marina |",
            "|---|---:|---|---|---:|---:|---:|",
        ]
    )
    for _, row in impactos_etapa.sort_values(["escenario", "etapa"]).iterrows():
        code = f"{row['escenario']}{int(row['etapa'])}"
        lines.append(
            f"| {row['escenario']} | {int(row['etapa'])} | {code} | {row['nombre_etapa']} | "
            f"{row.get('Cambio climático', 0)} | {row.get('Eutrofización terrestre', 0)} | {row.get('Eutrofización marina', 0)} |"
        )
    lines.extend(
        [
            "",
            f"En cambio climático dominan {impact_dominants[('A', 'Cambio climático')]} en el Escenario A y {impact_dominants[('B', 'Cambio climático')]} en el Escenario B. "
            f"En eutrofización terrestre dominan {impact_dominants[('A', 'Eutrofización terrestre')]} y {impact_dominants[('B', 'Eutrofización terrestre')]}; en eutrofización marina dominan {impact_dominants[('A', 'Eutrofización marina')]} y {impact_dominants[('B', 'Eutrofización marina')]}.",
            "",
            "## 6.6 Impactos totales por escenario",
            "",
            markdown_table(totales),
            "",
            "## 6.7 Comparacion entre escenarios",
            "",
            markdown_table(comparacion),
            "",
        ]
    )
    path = OUTPUTS / "resumen_resultados_para_redaccion.md"
    path.write_text(clean_annual_units("\n".join(lines)), encoding="utf-8")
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

    characterization = pd.read_csv(OUTPUTS / "tabla_02_caracterizacion_muestras.csv")
    characterization = characterization.pivot_table(
        index="tipo_muestra",
        columns=["variable", "unidad"],
        values="valor",
        aggfunc="first",
    ).reset_index()
    characterization.columns = [
        "Tipo de muestra"
        if column == ("tipo_muestra", "")
        else f"{column[0]} ({column[1]})"
        for column in characterization.columns
    ]
    write_word(characterization, "apendice_D_caracterizacion_muestras_word.csv")

    flows = pd.read_csv(OUTPUTS / "tabla_03_flujos_icv.csv")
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

    parameters = pd.read_csv(OUTPUTS / "tabla_04_parametros_modelo_acv.csv")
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

    factors = pd.read_csv(OUTPUTS / "tabla_05_factores_emision_y_caracterizacion.csv")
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

    emissions = pd.read_csv(OUTPUTS / "tabla_06_emisiones_por_etapa.csv")
    emissions_word = emissions.groupby(["escenario", "sustancia"], as_index=False)["valor"].sum()
    emissions_word = emissions_word.pivot(
        index="escenario", columns="sustancia", values="valor"
    ).reset_index().rename_axis(None, axis=1)
    write_word(emissions_word.rename(columns={"escenario": "Escenario"}), "apendice_H_emisiones_word.csv")

    impacts = pd.read_csv(OUTPUTS / "tabla_07_impactos_por_etapa.csv")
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

    totals = pd.read_csv(OUTPUTS / "tabla_08_impactos_totales_por_escenario.csv")
    totals_word = totals.pivot(
        index="escenario", columns="categoria_impacto", values="resultado_total"
    ).reset_index().rename_axis(None, axis=1)
    write_word(totals_word.rename(columns={"escenario": "Escenario"}), "apendice_J_impactos_totales_word.csv")

    comparison = pd.read_csv(OUTPUTS / "tabla_09_comparacion_escenarios.csv")
    write_word(
        comparison[
            [
                "categoria_impacto",
                "escenario_A",
                "escenario_B",
                "diferencia_absoluta_B_menos_A",
                "diferencia_porcentual_B_vs_A",
                "escenario_con_mayor_impacto",
            ]
        ],
        "apendice_K_comparacion_escenarios_word.csv",
    )

    provenance = pd.read_csv(OUTPUTS / "tabla_10_procedencia_datos_icv.csv")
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

    methodology = pd.read_csv(OUTPUTS / "tabla_11_trazabilidad_metodologica_a1_b2.csv")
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
        diccionario_variables,
        resumen_resultados_para_redaccion,
        tablas_academicas_para_word,
    ]
    for writer in writers:
        path = writer()
        print(f"Generado: {path}")


if __name__ == "__main__":
    main()
