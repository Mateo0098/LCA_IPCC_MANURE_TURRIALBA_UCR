"""Reglas versionadas para la integración temporal de los muestreos del TFG.

Este módulo solo declara política metodológica. El cálculo consume estas reglas
y los promedios de jornada ya producidos por la ingestión validada.
"""

from __future__ import annotations


SOLID_MATERIALS = ("estiércol fresco", "estiércol precompostado")
SOLID_VARIABLES = ("N total", "humedad", "materia seca", "cenizas", "sólidos volátiles")
LIQUID_MATERIALS = ("aguas verdes", "purines")
SOLID_JOURNEYS = ("M1", "M2", "M3")
LIQUID_N_JOURNEYS = ("M2", "M3")
INTEGRATION_FILENAME = "muestreos_integracion_interjornada.csv"


def require_acv_promotion_ready() -> None:
    """Mantiene cerrada la frontera hasta adecuar conjuntamente el ACV en M3-06."""
    raise RuntimeError(
        "La integración experimental M3 está separada de la corrida ACV PROVISIONAL M1–M2. "
        "La promoción, regeneración y validación conjunta del ACV requieren M3-06."
    )


def _journey(jornada: str, elegible: bool, motivo: str, metodo_requerido: str) -> dict:
    return {
        "jornada": jornada,
        "elegibilidad_temporal": elegible,
        "motivo": motivo,
        "metodo_requerido": metodo_requerido,
    }


INTEGRATION_RULES: list[dict] = []

for material in SOLID_MATERIALS:
    for variable in SOLID_VARIABLES:
        metodo = "Kjeldahl" if material == "estiércol fresco" and variable == "N total" else (
            "Dumas (combustión seca)" if variable == "N total" else "gravimetría"
        )
        observacion = ""
        if material == "estiércol precompostado" and variable == "N total":
            observacion = (
                "N determinado por el CIA mediante Dumas en muestra secada a 80 °C durante 48 h; "
                "la integración conserva el porcentaje analítico sin alterarlo. En A2, una capa "
                "posterior lo convierte a base húmeda con la materia seca gravimétrica del TFG."
            )
        INTEGRATION_RULES.append(
            {
                "material": material,
                "variable": variable,
                "jornadas": [
                    _journey(jornada, True, "Procedimiento metodológicamente comparable.", metodo)
                    for jornada in SOLID_JOURNEYS
                ],
                "politica_integracion": "media aritmética de promedios de jornada con igual peso temporal",
                "uso_previsto": (
                    "referencia experimental de A2; el ledger conserva N total y TAN de A1"
                    if observacion else "caracterización gravimétrica" if variable == "humedad"
                    else "transformación de masa A1→A2" if variable == "cenizas"
                    else "estimador experimental para la próxima promoción al ACV"
                ),
                "observacion_metodologica": observacion,
                "tipo_regla": "solido_integrable",
            }
        )

for material in LIQUID_MATERIALS:
    INTEGRATION_RULES.append(
        {
            "material": material,
            "variable": "N total",
            "jornadas": [
                _journey(
                    "M1",
                    False,
                    "La especiación de M1 se conserva solo para trazabilidad y no equivale a N total Kjeldahl.",
                    "Kjeldahl",
                ),
                *(_journey(jornada, True, "N total determinado mediante Kjeldahl.", "Kjeldahl")
                  for jornada in LIQUID_N_JOURNEYS),
            ],
            "politica_integracion": "media aritmética de los promedios M2 y M3 con igual peso temporal; M1 excluida",
            "uso_previsto": "referencia experimental para el contraste con el balance de N del ACV",
            "observacion_metodologica": "La especiación M1 se conserva únicamente para trazabilidad; el resultado Kjeldahl se expresa en base húmeda.",
            "tipo_regla": "liquido_n_integrable",
        }
    )

for material in LIQUID_MATERIALS:
    INTEGRATION_RULES.append(
        {
            "material": material,
            "variable": "densidad",
            "jornadas": [
                _journey(jornada, True, "Caracterización descriptiva.", "densidad reportada")
                for jornada in SOLID_JOURNEYS
            ],
            "politica_integracion": "resumen descriptivo con igual peso por jornada; no usar como parámetro del modelo",
            "uso_previsto": "solo caracterización; no es parámetro representativo del modelo ACV",
            "observacion_metodologica": "La densidad solo podrá adquirir otro uso si un consumidor explícito lo requiere posteriormente.",
            "tipo_regla": "solo_caracterizacion",
        }
    )

for variable in ("carbono", "relación C/N"):
    INTEGRATION_RULES.append(
        {
            "material": "estiércol precompostado",
            "variable": variable,
            "jornadas": [
                _journey(jornada, True, "Caracterización descriptiva cuando esté disponible.", "Dumas (combustión seca)")
                for jornada in SOLID_JOURNEYS
            ],
            "politica_integracion": "resumen descriptivo de promedios disponibles con igual peso por jornada",
            "uso_previsto": "solo caracterización; no es parámetro actual del modelo ACV",
            "observacion_metodologica": (
                "Muestra secada a 80 °C durante 48 h; la integración conserva el porcentaje analítico. "
                "Variable de caracterización descriptiva, sin conversión a base húmeda y sin consumo productivo en el ACV."
            ),
            "tipo_regla": "solo_caracterizacion",
        }
    )


RULES_BY_KEY = {(rule["material"], rule["variable"]): rule for rule in INTEGRATION_RULES}


MASS_TRANSFORMATION_RULE = {
    "nombre": "transformación de masa de estiércol fresco a precompostado",
    "variables_requeridas": (
        ("estiércol fresco", "materia seca"),
        ("estiércol precompostado", "materia seca"),
        ("estiércol fresco", "cenizas"),
        ("estiércol precompostado", "cenizas"),
    ),
    "metodo_requerido": "gravimetría",
    "jornadas_esperadas": SOLID_JOURNEYS,
    "politica_integracion": (
        "calcular mass_ratio_precomp_over_fresh por jornada e integrar los factores "
        "de jornada con igual peso temporal"
    ),
    "parametro_integrado_principal": "mass_ratio_precomp_over_fresh",
    "perdida_integrada": "(1 - mass_ratio_integrado) × 100",
    "uso_previsto": "factor experimental integrado para la próxima regeneración de masas",
}
