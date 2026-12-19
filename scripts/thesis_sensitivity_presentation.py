"""Selecciona vistas académicas de las sensibilidades aprobadas."""

import pandas as pd

from generate_acv_sensitivity import OUTPUT, validate_sensitivity_freshness
from generate_nitrogen_sensitivity import validate_freshness as validate_nitrogen_freshness
from scientific_numeric_presentation import fixed, significant


def sensitivity_sections(table) -> list[str]:
    validate_sensitivity_freshness()
    validate_nitrogen_freshness()

    def read(name: str) -> pd.DataFrame:
        return pd.read_csv(OUTPUT / name, float_precision="round_trip")

    roots = read("sensibilidad_umbral_mcf.csv")
    pump = read("sensibilidad_bombeo.csv")
    nitrogen = read("sensibilidad_n_comparacion.csv")
    diagnostic = nitrogen["Ejercicio"].eq("Diagnóstico de aplicación sin cierre de escenario")
    liquids = read("sensibilidad_n_contraste_liquidos.csv")
    thresholds = read("sensibilidad_n_umbral_aplicacion.csv")
    return [
        "## Sensibilidad climática determinística",
        "",
        "Para el cuerpo del TFG, la [figura de sensibilidad climática](../sensibilidad_acv/figura_sensibilidad_climatica.png) reúne el barrido de MCF, los cruces para los tres B₀ y la sensibilidad a B₀ con el MCF central. El MCF es el factor de conversión de metano y B₀ es la capacidad máxima de producción de metano. El barrido aplica el mismo MCF a A3 y B1. Su dominio de 0–100 % es matemático y carece de interpretación probabilística o de calibración local. El anexo puede conservar los valores exactos próximos al cruce y los resultados por etapa.",
        "",
        table(
            ["B₀ (m³ CH₄/kg SV)", "MCF crítico (%)", "Distancia desde 38 % (puntos porcentuales)"],
            ((fixed(row["B₀ (m³ CH₄/kg SV)"], 3, strip_trailing_zeros=False),
              fixed(row["MCF crítico (%)"], 3), fixed(row["Distancia del 38 % al umbral (puntos porcentuales)"], 2))
             for _, row in roots.iterrows()),
        ),
        "",
        "La alternativa de bombeo conserva el volumen anual de agua y el ciclo del tractor. Dos lavados diarios de 8,1 minutos caracterizan la referencia, y dos lavados de 7 minutos cada tres días caracterizan la alternativa. Se conserva el orden climático de los escenarios.",
        "",
        table(
            ["Caso", "Electricidad por escenario (kWh/año)", "Impacto eléctrico por escenario (kg CO₂-eq/año)", "Diferencia total B − A (kg CO₂-eq/año)"],
            ((row["Caso"], significant(row["Electricidad por escenario (kWh/año)"], 3),
              significant(row["Aporte eléctrico por escenario (kg CO₂-eq/año)"], 3),
              significant(row["Diferencia B − A (kg CO₂-eq/año)"], 4)) for _, row in pump.iterrows()),
        ),
        "",
        "## Sensibilidad de la eutrofización con balance cerrado",
        "",
        "La variación del N fresco usa por separado los resultados Kjeldahl de M1, M2 y M3 como entradas de ambos escenarios. La generación diaria se prueba entre 7 y 10 % del peso vivo por día y conserva el estiércol paleado y el agua de lavado. Cada caso usa su propia masa anual común de estiércol fresco para la normalización. Se recomienda esta comparación compacta para el cuerpo y el balance completo por etapa para el anexo.",
        "",
        table(
            ["Caso", "N fresco (% m/m)", "Generación diaria (% del peso vivo)", "Categoría", "B − A anual", "Unidad anual", "B − A por unidad funcional", "Escenario de menor impacto"],
            ((row["Caso"], significant(row["N fresco (% m/m)"], 3), significant(row["Generación diaria (% peso vivo)"], 3),
              row["Categoría"], significant(row["B − A"], 4), row["Unidad anual"],
              significant(row["B − A por UF"], 4), row["Menor impacto"])
             for _, row in nitrogen.loc[~diagnostic].iterrows()),
        ),
        "",
        "## Contrastes líquidos y umbrales condicionados de aplicación",
        "",
        "La comparación de N total usa Kjeldahl M2 y M3, y su media equiponderada. M1 se conserva para trazabilidad de la especiación mientras continúa la consulta al CIA. El rebalse extraordinario observado en M2 limita la representatividad de esa campaña. Los datos disponibles no permiten atribuirle las diferencias de N entre campañas. La carga experimental se extrapola sobre la masa teórica anual de mezcla, sin medición local de la descarga anual. Los porcentajes Kjeldahl se muestran a la precisión de reporte. Las cargas calculadas conservan en su origen los decimales internos del laboratorio.",
        "",
        table(
            ["Referencia", "Etapa del sistema", "N Kjeldahl (% m/m)", "N modelado (% m/m)", "N extrapolado (kg N/año)", "N propagado (kg N/año)", "TAN propagado (kg N/año)"],
            ((row["Referencia Kjeldahl"], row["Etapa"], fixed(row["N experimental (% m/m)"], 2, strip_trailing_zeros=False),
              significant(row["N modelado (% m/m)"], 3), significant(row["N extrapolado (kg N/año)"], 3),
              significant(row["N modelado (kg N/año)"], 3), significant(row["TAN modelado (kg N/año)"], 3))
             for _, row in liquids.iterrows()),
        ),
        "",
        "Para el diagnóstico condicionado solo se modifican conjuntamente el N total y el TAN de A4 y B2. Las etapas anteriores permanecen fijas y la diferencia de transferencia queda sin destino atribuido. La [figura de umbrales condicionados](../sensibilidad_acv/figura_umbral_eutrofizacion.png) muestra la igualdad matemática de impactos. Se recomienda la figura en el cuerpo y el detalle de las cargas críticas en el anexo. Las clasificaciones de los contrastes corresponden a esta perturbación de aplicación sin cierre del balance de escenario.",
        "",
        table(
            ["Referencia Kjeldahl", "Categoría", "B − A anual condicionado", "Unidad anual", "Menor impacto en el diagnóstico"],
            ((row["Caso"], row["Categoría"], significant(row["B − A"], 3, explicit_sign=True),
              row["Unidad anual"], row["Menor impacto"]) for _, row in nitrogen.loc[diagnostic].iterrows()),
        ),
        "",
        table(
            ["Referencia de A4", "Categoría", "Carga crítica de B2 (% del modelo)", "N total crítico en B2 (kg N/año)", "TAN crítico en B2 (kg N/año)"],
            ((row["Referencia de A4"], row["Categoría"], fixed(100 * row["Fracción crítica B2"], 2),
              significant(row["N crítico B2 (kg N/año)"], 3), significant(row["TAN crítico B2 (kg N/año)"], 3))
             for _, row in thresholds.iterrows()),
        ),
        "",
        "Las [tablas, figuras y huellas de las sensibilidades aprobadas](../sensibilidad_acv/README.md) conservan el detalle de cada perturbación, el aporte de las etapas y sustancias, y la verificación a ambos lados de los umbrales.",
    ]
