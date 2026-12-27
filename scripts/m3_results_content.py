"""Resultados y discusión de los capítulos autónomos de la corrida M3."""

from pathlib import Path

import pandas as pd
from docx import Document

from academic_acronyms import acronym_by_code, used_acronyms
from generate_methodology_docx import add_dataframe_table, add_figure, add_latex_equation
from m3_document_validation import add_page_numbers
from master_word_format import apply_master_format, finalize_document_format
from scientific_numeric_presentation import estimate_with_uncertainty, fixed, significant


CHARACTERIZATION_LIMIT = (
    "La sesión en SimaPro abarcó M1–M2. Para M3 se comprobó internamente la caracterización "
    "con los factores de esa sesión. El control se limita a los subtotales de caracterización."
)

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tablas_tesis"
SENSITIVITY = ROOT / "outputs" / "sensibilidad_acv"
PROCESSED = ROOT / "processed"
MASTER = ROOT / "MASTER_escrito" / "TFG_ACV_Estiercol_MASTER.docx"
FIGURES = (
    SENSITIVITY / "figura_sensibilidad_climatica.png",
    SENSITIVITY / "figura_umbral_eutrofizacion.png",
)
REFERENCE_KEYS = ("IPCC2019", "Jjagwe2019", "Pfluke2011", "SanchezBrenes2026", "VanBoxmeer2026")


def read(path):
    return pd.read_csv(path, encoding="utf-8-sig", float_precision="round_trip")


def num(value, digits=4):
    return "—" if pd.isna(value) else significant(value, digits)


def first(code):
    return acronym_by_code(code).first_mention


def table(doc, introduction, caption, columns, rows, *, compact=False):
    intro = doc.add_paragraph(introduction)
    intro.paragraph_format.keep_with_next = True
    weights = {
        "Etapa del sistema": 3.05, "Campaña": 1.1, "Campañas": 1.35, "Material": 1.55,
        "Determinación": 1.5, "Categoría": 2.0, "Unidad": 1.55, "Unidad anual": 1.55,
        "A": 1.0, "B": 1.0, "B − A": 1.05, "Reducción (%)": 1.1, "Exclusiones": 1.40,
        "Referencia": 1.35, "N Kjeldahl": 1.1, "N modelado": 1.1, "TAN": 1.0, "Carga (%)": 1.0,
        "N extrapolado": 1.85,
        "Evidencia": 3.4,
    }
    add_dataframe_table(doc, caption, pd.DataFrame(rows, columns=columns), column_weights=weights)
    if compact or len(rows) <= 4:
        for row in doc.tables[-1].rows[:-1]:
            for cell in row.cells:
                cell.paragraphs[0].paragraph_format.keep_with_next = True


def bibliography(doc, keys):
    register = (ROOT / "docs" / "REFERENCIAS_TFG.md").read_text(encoding="utf-8")
    references = {parts[1].strip(): parts[2].strip() for line in register.splitlines()
                  if line.startswith("|") and len(parts := line.split("|")) > 3}
    doc.add_heading("Referencias citadas", level=2)
    for key in keys:
        reference = references[key]
        p = doc.add_paragraph()
        for index, segment in enumerate(reference.split("*")):
            p.add_run(segment).italic = index % 2 == 1


def characterization(doc):
    doc.add_heading("1. Caracterización y transformación de los materiales", level=2)
    doc.add_paragraph(
        f"Los sólidos presentaron diferencias en composición y en variabilidad entre campañas. La "
        f"humedad y la {first('MS')} se expresan en base húmeda, y las cenizas y los "
        f"{first('SV')} en base seca gravimétrica. La menor humedad y la mayor fracción de cenizas "
        "en el precompostado son compatibles con el cambio de composición durante el manejo. "
        "Las diferencias de proporción no cuantifican por sí solas pérdidas de materia orgánica."
    )
    doc.add_paragraph(
        "La unidad de caracterización dentro de cada campaña fue la muestra compuesta. Las réplicas "
        "analíticas se usaron para obtener su promedio. En M1 las muestras de gravimetría de cada "
        "sólido y las remitidas a análisis elemental eran conjuntos físicos independientes. En M2 y "
        "M3 los laboratorios compartieron la identidad física de las muestras del sólido "
        "correspondiente. El promedio temporal dio igual peso a cada campaña elegible. "
        "Los muestreos puntuales no establecen una distribución anual."
    )
    doc.add_paragraph(
        "En M3 se excluyeron dos incineraciones del precompostado por incompatibilidad entre la "
        "masa disponible y la registrada para la incineración. Se retuvieron la humedad y la "
        "materia seca correspondientes. La tercera muestra compuesta conservó una incineración "
        "válida y participó con el mismo peso en el promedio de campaña."
    )
    doc.add_paragraph(
        f"Los {first('LASA')} determinaron el nitrógeno (N) del estiércol fresco por Kjeldahl en "
        f"base húmeda. El {first('CIA')} usó Dumas para el precompostado acondicionado a 80 °C "
        "durante 48 h. El carbono y la relación C/N describen esa base analítica. La conversión "
        "del N del precompostado a base húmeda usa la materia seca determinada de forma "
        "independiente en Bioenergía según el protocolo de 105 °C y 16 h. Ese tiempo corresponde "
        "al protocolo. En M3 la hora exacta de retiro del horno quedó sin registro."
    )
    samples = read(TABLES / "tabla_02_caracterizacion_muestras.csv")
    rows = []
    for row in samples.itertuples(index=False):
        is_liquid_n = row.tipo_muestra in {"Aguas verdes", "Purines"} and row.variable == "Nitrógeno total"
        if row.variable == "Densidad":
            continue
        value = fixed(row.valor, 2, strip_trailing_zeros=False) if is_liquid_n else (
            num(row.valor, 3) if pd.isna(row.desviacion_estandar)
            else estimate_with_uncertainty(row.valor, row.desviacion_estandar)
        )
        rows.append((row.tipo_muestra, row.variable, row.base, row.jornada_muestreo.replace(";", "–"), value))
    table(doc, "La Tabla 1 resume la composición. El Apéndice A presenta los valores por campaña, "
          "la dispersión entre muestras y los recuentos analíticos.",
          "Tabla 1. Composición media y dispersión entre campañas elegibles.",
          ("Material", "Determinación", "Base", "Campañas", "Media ± dispersión"), rows)
    doc.add_paragraph(
        "Nota. Composición en porcentaje másico, salvo la relación C/N, que es adimensional. "
        "La dispersión corresponde a la desviación estándar entre promedios de campaña. "
        "El N líquido se muestra con los dos decimales de reporte del CIA."
    )
    doc.add_paragraph(
        "Para el N total líquido se integraron las jornadas M2 y M3 por Kjeldahl en base húmeda. "
        "La especiación de M1 quedó excluida a la espera de aclaración de comparabilidad por el CIA. "
        "Las otras determinaciones mantuvieron su elegibilidad. Las densidades de M3 se "
        "interpretaron solo para esa campaña y no se usaron para convertir cargas ni para "
        "caracterizar otras campañas. La concentración de N Kjeldahl de purines fue mayor en "
        "M2 que en M3 a partir de los valores internos del laboratorio, aunque el redondeo de "
        "reporte iguala ambos porcentajes. En M2 hubo un rebalse durante la acumulación de "
        "purines, sin volumen ni carga cuantificados. La evidencia no permite atribuir "
        "la diferencia a lluvia, concentración aparente o efectos del rebalse."
    )
    mass = read(TABLES / "tabla_13_transformacion_masa.csv")
    retention, decrease = mass.iloc[-1, -2:]
    doc.add_paragraph(
        f"El precompostado retuvo una fracción media de {num(retention)} kg por kg de estiércol "
        f"fresco, equivalente a una disminución inferida de {fixed(decrease, 1)} % de masa húmeda. "
        "El cálculo por campaña dio factores distintos antes de su promedio con igual peso. "
        "La Tabla 2 muestra esa variabilidad. El balance se apoya en la conservación de cenizas "
        "y la diferencia de masa no dispone de una desagregación medida entre agua y sólidos."
    )
    table(doc, "La fila de integración resume los tres factores de campaña.",
          "Tabla 2. Transformación de masa húmeda entre precomposteo y lombricompostaje.",
          ("Campaña", "Retención (kg/kg)", "Disminución (%)"),
          [(row[0], num(row[-2]), fixed(row[-1], 1)) for row in mass.itertuples(index=False, name=None)])


def inventory(doc, ledger):
    doc.add_heading("2. Inventario de masa, nitrógeno y emisiones", level=2)
    source = read(TABLES / "tabla_03_flujos_icv.csv")
    flows = []
    for stage, rows in source.groupby("nombre_etapa", sort=False):
        mass = rows.set_index("flujo").loc["Masa equivalente total", "valor"]
        flows.append((stage, num(rows.loc[rows["unidad"].eq("kg/año"), "valor"].item()),
                      num(rows.loc[rows["unidad"].eq("L/año"), "valor"].item()), num(mass)))
    ref = read(PROCESSED / "acv_impacto_total_por_escenario.csv")["referencia_funcional_estiercol_fresco_kg"].iloc[0]
    doc.add_paragraph(
        f"El {first('ICV')} representa {num(ref, 5)} kg/año de estiércol fresco depositado en "
        "la sala de ordeño. El escenario A distribuye esa entrada entre la ruta sólida y las "
        "aguas verdes. El escenario B envía el flujo íntegro al manejo de purines. Las masas "
        "de etapas consecutivas representan transferencias y sumar esas etapas duplicaría actividad."
    )
    table(doc, "La Tabla 3 muestra cómo se reparte el estiércol y dónde se contabiliza el agua.",
          "Tabla 3. Flujos anuales de actividad y masa equivalente por etapa.",
          ("Etapa del sistema", "Estiércol (kg/año)", "Agua (L/año)", "Masa (kg eq/año)"), flows)
    doc.add_paragraph(
        "El agua está físicamente presente durante el almacenamiento. A3 y B1 contabilizan el "
        "componente de estiércol para estimar las emisiones del manejo, y la mezcla teórica de "
        "A4 y B2 incorpora el volumen anualizado del lavado publicado para esta lechería "
        "(Sánchez-Romero y Brenes-Gamboa, 2026)."
    )
    doc.add_paragraph(
        f"El balance sigue el N total y el {first('TAN')} desde el estiércol fresco. Las pérdidas "
        "primarias se descuentan una vez. El óxido nitroso (N₂O) indirecto se atribuye a flujos "
        "ya contabilizados como pérdidas de N. En A1, el N atribuido a lixiviación y escorrentía "
        "proviene de la fracción del drenaje que alcanza el suelo. El N retornado después de la "
        "volatilización de amoníaco es distinto del N residual contable después de todas las "
        "pérdidas directas modeladas en la aplicación."
    )
    table(doc, "La Tabla 4 presenta el balance secuencial. El detalle de las pérdidas se "
          "incluye en el Apéndice B, junto con el inventario de emisiones.",
          "Tabla 4. Cargas de N total y TAN del caso central (kg N/año).",
          ("Etapa del sistema", "N entrada", "TAN entrada", "N remanente del manejo",
           "N residual en suelo", "TAN remanente"), [
               (r.stage, *map(num, (r.n_total_in_kg, r.tan_in_kg, r.n_total_out_kg,
                                     r.soil_n_remaining_after_direct_losses_kg, r.tan_out_kg)))
               for r in ledger.itertuples(index=False)
           ])
    active = read(PROCESSED / "acv_parametros_escenario_etapa.csv").set_index(["escenario", "etapa"])
    a2 = active.loc[("A", 2)]
    bench = read(PROCESSED / "a2_ipcc_jjagwe_benchmark.csv")
    a2_n_pct = a2.n_ex_pct * a2.materia_seca_pct / 100
    a2_n = bench["masa_seca_entrada_a2_kg_anio"].iloc[0] * a2.n_ex_pct / 100
    propagated = ledger[ledger.stage.str.startswith("A2:")].iloc[0]
    doc.add_paragraph(
        f"En A2, el N por Dumas trasladado a base húmeda resultó {num(a2_n_pct, 3)} % m/m. "
        f"Aplicado a la masa húmeda inferida, equivale a {num(a2_n, 3)} kg N/año. El balance "
        f"transfiere desde A1 {num(propagated.n_total_in_kg, 3)} kg N/año y "
        f"{num(propagated.tan_in_kg, 3)} kg N/año de TAN. La estimación experimental "
        "combina una concentración de material acondicionado, una fracción gravimétrica "
        "independiente y una masa inferida. La diferencia no identifica un mecanismo de pérdida "
        "ni permite reinicializar la transferencia de N y TAN."
    )
    resources = read(TABLES / "tabla_15_recursos_operativos.csv")
    table(doc, "La Tabla 5 recoge los consumos operativos expresados en base anual y funcional.",
          "Tabla 5. Electricidad de bombeo y diésel de aplicación.",
          ("Etapa del sistema", "Recurso", "Cantidad anual", "Cantidad por kg de estiércol fresco"),
          [(r[0], r[1], f"{num(r[2])} {r[3]}", f"{num(r[4])} {r[5].split('/')[0]}/kg")
           for r in resources.itertuples(index=False, name=None)])
    doc.add_paragraph(
        f"El {first('IMN')} aporta el factor agregado de la electricidad y los factores de "
        "emisión física de la combustión de diésel. El inventario expresa por separado metano "
        "(CH₄), N₂O directo e indirecto, amoníaco (NH₃), óxidos de nitrógeno (NOₓ, como "
        "NO₂) y nitrato (NO₃⁻), además de los gases fósiles de la operación."
    )
    return bench, a2_n


def impacts(doc):
    doc.add_heading("3. Evaluación de impactos y comparación de escenarios", level=2)
    comparison = read(TABLES / "tabla_09_comparacion_escenarios.csv")
    contributions = read(TABLES / "tabla_07_impactos_por_etapa.csv")
    doc.add_paragraph(
        f"La caracterización aplicó el {first('EF 3.1')} a las emisiones por sustancia y "
        "compartimento. La electricidad se sumó como aporte climático agregado. La unidad "
        "funcional de los dos escenarios es 1 kg de estiércol fresco manejado. La ecuación (1) "
        "expresa la reducción relativa R a partir de los impactos I de cada escenario, "
        "con B como referencia en cada categoría."
    )
    add_latex_equation(doc, r"R=100\times\frac{I_B-I_A}{I_B}")
    for functional, caption, introduction in (
        (False, "Tabla 6. Impactos anuales y reducción del escenario A respecto al B.",
         "La Tabla 6 compara el caso central en base anual y aporta la diferencia absoluta."),
        (True, "Tabla 7. Impactos y brechas por kg de estiércol fresco manejado.",
         "La Tabla 7 normaliza la comparación por la misma masa de estiércol fresco en ambos escenarios."),
    ):
        if functional:
            keys = ("A_por_kg_estiercol_fresco", "B_por_kg_estiercol_fresco",
                    "diferencia_B_menos_A_por_kg_estiercol_fresco")
            rows = [(r.categoria_impacto, r.unidad_funcional.split(" de estiércol")[0],
                     *(num(getattr(r, k)) for k in keys))
                    for r in comparison.itertuples(index=False)]
            columns = ("Categoría", "Unidad", "A", "B", "B − A")
        else:
            rows = [(r.categoria_impacto, r.unidad, num(r.escenario_A), num(r.escenario_B),
                     num(r.diferencia_absoluta_B_menos_A), fixed(r.reduccion_porcentual_A_vs_B, 1))
                    for r in comparison.itertuples(index=False)]
            columns = ("Categoría", "Unidad", "A", "B", "B − A", "Reducción (%)")
        table(doc, introduction, caption, columns, rows)
    reductions = [fixed(v, 1) for v in comparison.reduccion_porcentual_A_vs_B]
    doc.add_paragraph(
        f"El escenario A presentó reducciones de {reductions[0]} % en cambio climático, "
        f"{reductions[1]} % en eutrofización terrestre y {reductions[2]} % en eutrofización marina. "
        "La reducción porcentual se conserva al normalizar por la referencia común. Los valores "
        "de las tres categorías tienen unidades distintas y se interpretan por separado."
    )
    stage = contributions.groupby(["nombre_etapa", "categoria_impacto"], sort=False)[
        "resultado_equivalente"].sum().unstack()
    table(doc, "La Tabla 8 localiza las principales cargas dentro de cada escenario.",
          "Tabla 8. Contribución anual de cada etapa a los impactos.",
          ("Etapa del sistema", "Clima (kg CO₂-eq/año)", "Terrestre (mol N-eq/año)",
           "Marina (kg N-eq/año)"),
          [(name, *map(num, result)) for name, *result in stage[
              comparison.categoria_impacto.tolist()].itertuples()])

    climate = contributions[contributions.categoria_impacto.eq("Cambio climático")]
    by_gas = climate.groupby(["sustancia", "escenario"])["resultado_equivalente"].sum()
    methane = by_gas["CH4"]
    n2o = climate.loc[climate.sustancia.eq("N2O")].set_index(["escenario", "etapa"])["resultado_equivalente"]
    a_before = n2o.loc["A", [1, 2, 3]].sum()
    a_application = n2o.at[("A", 4)]
    b_before = n2o.at[("B", 1)]
    b_application = n2o.at[("B", 2)]
    climate_gap = comparison.loc[
        comparison.categoria_impacto.eq("Cambio climático"), "diferencia_absoluta_B_menos_A"
    ].item()
    methane_share = 100 * (methane["B"] - methane["A"]) / climate_gap
    operational = read(PROCESSED / "acv_impacto_total_por_escenario.csv").iloc[0]
    periods = read(SENSITIVITY / "sensibilidad_n_por_etapa.csv")
    solids = periods[periods.Caso.eq("Central")].set_index("stage")["vs_for_ch4_kg_per_year"]
    a3_sv = solids[solids.index.str.startswith("A3:")].item()
    b1_sv = solids[solids.index.str.startswith("B1:")].item()
    doc.add_paragraph(
        f"El almacenamiento dominó el impacto climático de las dos rutas. El sustrato metanogénico "
        f"modelado fue {num(a3_sv)} kg SV/año en A3 y {num(b1_sv)} kg SV/año en B1. En todas "
        f"las etapas, el CH₄ del estiércol aportó {num(methane['A'])} y {num(methane['B'])} "
        "kg CO₂-eq/año en A y B, respectivamente. El mayor aporte neto de CH₄ del estiércol "
        f"en B, dominado por B1, explicó el {fixed(methane_share, 1)} % de la diferencia climática total B − A."
    )
    doc.add_paragraph(
        "El N₂O directo e indirecto asociado al estiércol se atribuyó al manejo previo "
        "(A1, A2, A3 y B1) y a la aplicación al suelo (A4 y B2). Los aportes fueron "
        f"{num(a_before)} y {num(a_application)} kg CO₂-eq/año "
        f"en A, y {num(b_before)} y {num(b_application)} kg CO₂-eq/año en B, respectivamente. "
        "En A predominó A1 por las emisiones directas e indirectas del precomposteo. En B "
        "predominó B2, donde las emisiones directas e indirectas se asocian a la carga aplicada. "
        "El N₂O del diésel se contabilizó con los recursos operativos."
    )
    doc.add_paragraph(
        f"Por escenario, los recursos operativos aportaron {num(operational.clima_recursos_operativos_kg_co2eq)} "
        f"kg CO₂-eq/año, con {num(operational.clima_diesel_ef31_kg_co2eq)} atribuibles al diésel "
        f"y {num(operational.clima_electricidad_imn_kg_co2eq, 3)} a la electricidad. El aporte "
        "es mayoritariamente de combustión y se cancela en la brecha anual, dado el uso idéntico "
        "de ambos recursos en el inventario de los dos escenarios."
    )
    nitrogen = read(SENSITIVITY / "sensibilidad_n_aportes_centrales.csv")
    difference = nitrogen.groupby(["Categoría", "Sustancia"])["Aporte a B − A"].sum()
    terrestrial = difference["Eutrofización terrestre"]
    marine = difference["Eutrofización marina"]
    doc.add_paragraph(
        f"En eutrofización terrestre, el NH₃ explicó {num(terrestrial['NH₃'])} mol N-eq/año "
        f"de la brecha B − A y el NOₓ, {num(terrestrial['NOₓ como NO₂'])} mol N-eq/año. A1 concentró "
        "la carga terrestre de A por volatilización de NH₃. La aplicación en B2 fue el mayor "
        "aporte de B. El efecto atmosférico caracteriza el transporte y depósito de estas "
        "especies y se diferencia de la pérdida física de N por vía hídrica."
    )
    doc.add_paragraph(
        f"En eutrofización marina, el NO₃⁻ de las rutas hídricas explicó {num(marine['NO₃⁻'])} "
        f"kg N-eq/año de la brecha. El NH₃ y el NOₓ aportaron {num(marine['NH₃'])} y "
        f"{num(marine['NOₓ como NO₂'])} kg N-eq/año, respectivamente. La aplicación dominó en ambos "
        "escenarios. La mayor transferencia de N a B2 elevó la carga modelada que llega "
        "a la vía acuática por lixiviación y escorrentía después de la aplicación."
    )


def climate_sensitivity(doc, benchmark, a2_experimental_n, a2_propagated_n):
    doc.add_heading("4. Sensibilidad climática y contraste del lombricompostaje", level=2)
    doc.add_paragraph(
        f"El {first('MCF')} de 38 % en A3 y B1 usa la referencia mensual del "
        f"{first('IPCC')} de 2019 como aproximación para un manejo líquido de unos tres días. Se desconoce el MCF "
        "local. La mayor carga de sólidos volátiles en B1 hace que su impacto aumente más "
        "rápidamente cuando se aumenta el MCF común. Por ello, un valor alto amplía la "
        "ventaja climática estimada de A. Por debajo de cada cruce se obtiene menor impacto "
        "en B, dado el aporte de la ruta sólida a la carga basal de A."
    )
    intro = doc.add_paragraph(
        "La Figura 1 muestra el barrido matemático y el efecto de variar la capacidad máxima de "
        "producción de metano (B₀). Cada B₀ se aplicó conjuntamente a A1, A2, A3 y B1. El "
        "barrido mantuvo los flujos de N, TAN y los consumos operativos. Los cruces describen "
        "igualdades condicionadas por estos supuestos, sin probabilidades asociadas."
    )
    intro.paragraph_format.keep_with_next = True
    add_figure(doc, FIGURES[0], "Figura 1. Sensibilidad climática a los supuestos de producción de metano.")
    roots = read(SENSITIVITY / "sensibilidad_umbral_mcf.csv").sort_values("B₀ (m³ CH₄/kg SV)")
    root_pairs = [f"{fixed(b0, 3, strip_trailing_zeros=False)} y {fixed(root, 3)} %" for b0, root in
                  roots[["B₀ (m³ CH₄/kg SV)", "MCF crítico (%)"]].itertuples(index=False, name=None)]
    doc.add_paragraph(
        f"Los pares de B₀ en m³ CH₄/kg SV y MCF crítico fueron {root_pairs[0]}, "
        f"{root_pairs[1]} y {root_pairs[2]}, respectivamente. En el caso central, con MCF de "
        "38 %, el factor se sitúa por encima de los tres cruces y A tiene el menor impacto. "
        "El intervalo explorado de 0 a 100 % no estima la incertidumbre local."
    )
    pump = read(SENSITIVITY / "sensibilidad_bombeo.csv")
    table(doc, "La Tabla 9 compara el bombeo de dos lavados diarios de 8,1 min con dos lavados "
          "de 7 min cada tres días, con agua anual y operación del tractor fijas.",
          "Tabla 9. Sensibilidad al régimen eléctrico del lavado.",
          ("Régimen", "Bombeo (kWh/año)", "Aporte (kg CO₂-eq/año)", "Brecha B − A (kg CO₂-eq/año)"),
          [(r[0], num(r[3], 3), num(r[4], 3), num(r[10]))
           for r in pump.itertuples(index=False, name=None)])
    doc.add_paragraph(
        "La caída de la demanda eléctrica reduce la carga de ambos escenarios por igual y deja "
        "la diferencia absoluta climática anual prácticamente idéntica. En cámaras de respiración, "
        "van Boxmeer et al. (2026) midieron emisiones de metano en purín bovino durante los "
        "primeros tres días a 15 y 20 °C y observaron mayor metano acumulado a 20 °C. Los "
        "resultados corresponden a componentes frescos recombinados e inóculo residual. La "
        "temperatura, edad, composición, acumulación y geometría impiden trasladar el factor "
        "de esas cámaras a la tanqueta de Turrialba."
    )
    doc.add_paragraph(
        "Jjagwe et al. (2019) midieron emisiones en un lombricompostaje de estiércol bovino "
        "en Uganda, con ciclos de doce semanas. En A2 la frontera corresponde al estiércol "
        "precompostado que ingresa al lombricario. La comparación homologa CH₄ y N₂O directo por "
        "materia seca de entrada y los pondera con los mismos factores climáticos. El indicador "
        "parcial excluye las vías indirectas y la operación. La Tabla 10 incluye también el "
        "N₂O-N directo normalizado por el N de entrada."
    )
    labels = ("CH₄ (g/kg MS)", "N₂O directo (mg/kg MS)", "N₂O-N directo (kg/kg de N inicial)",
              "CH₄ y N₂O directo (kg CO₂-eq/kg MS)")
    table(doc, "El contraste muestra menor CH₄ y mayor N₂O directo en la estimación de A2.",
          "Tabla 10. Contraste de A2 con el experimento de Jjagwe et al. (2019).",
          ("Indicador y unidad", "Estimación en A2", "Experimento"),
          [(label, num(r.valor_ipcc, 3), num(r.valor_experimental, 4))
           for label, r in zip(labels, benchmark.itertuples(index=False), strict=True)])
    n2o_adopted = benchmark.loc[benchmark.indicador.eq("N2O directo por materia seca de entrada"),
                                "valor_experimental"].item()
    n2o_ratio = benchmark.loc[benchmark.indicador.eq("N2O-N directo por N inicial"), "valor_ipcc"].item()
    ef3 = read(PROCESSED / "reactive_n_ledger_parameters.csv").set_index("parameter").at["a2_ef3", "value"]
    doc.add_paragraph(
        "La sección 3.3 de Jjagwe et al. informa aproximadamente 40 mg N₂O/kg MS. "
        f"Ante la discrepancia de unidades en el resumen, se adoptaron {num(n2o_adopted)} mg N₂O/kg MS "
        "para el contraste, según el criterio descrito en la metodología."
    )
    doc.add_paragraph(
        f"El cociente de contraste de A2 ({num(n2o_ratio, 3)} kg N₂O-N/kg N) divide el N₂O-N "
        f"directo modelado por {num(a2_experimental_n, 3)} kg N/año, estimados con Dumas, "
        "materia seca y la masa inferida. En el inventario, el factor de emisión "
        f"EF₃ de {num(ef3)} kg N₂O-N/kg N se aplica a los {num(a2_propagated_n, 3)} kg N/año "
        "propagados desde A1. En Uganda el N Kjeldahl inicial fue 1,44 % en MS. "
        "Las diferencias de sustrato, condiciones y diseño limitan la transferibilidad. La "
        "falta de detección de NH₃ y la especiación incompleta del N atmosférico impiden "
        "construir un contraste equivalente de eutrofización."
    )


def nitrogen_sensitivity(doc, liquid, sensitivity, thresholds):
    doc.add_heading("5. Estabilidad de la comparación de eutrofización", level=2)
    closed = sensitivity[sensitivity["Ejercicio"].ne("Diagnóstico de aplicación sin cierre de escenario")]
    table(doc, "La Tabla 11 separa las variaciones del N fresco común y de la cantidad de "
          "estiércol generado, con cierre del balance secuencial en cada ejercicio.",
          "Tabla 11. Comparación de eutrofización en perturbaciones con balance cerrado.",
          ("Caso", "Categoría", "Brecha anual B − A", "Brecha por kg de estiércol fresco",
           "Reducción (%)"),
          [(r["Caso"], r["Categoría"].removeprefix("Eutrofización ").capitalize(),
            f"{num(r['B − A'])} {r['Unidad anual']}",
            f"{num(r['B − A por UF'])} {r['Unidad anual'].replace('/año', '/kg')}",
            fixed(100 * r["B − A"] / r["Impacto B"], 1))
           for r in closed.to_dict("records")])
    doc.add_paragraph(
        "Al variar el N Kjeldahl de entrada con los valores de M1, M2 y M3, la brecha "
        "absoluta aumentó con la concentración. La reducción relativa cambió poco y A "
        "mantuvo el menor impacto. Con reparto y factores fijos, las cargas iniciales de "
        "ambos escenarios se escalan conjuntamente y las emisiones responden casi en "
        "proporción. Esta estabilidad depende de la estructura del modelo y del carácter "
        "común de la perturbación."
    )
    doc.add_paragraph(
        "Al pasar de 7 a 10 % del peso vivo por día, se mantuvo la masa paleada y "
        "se agregó la misma masa de estiércol al almacenamiento en A y B. La diferencia "
        "de este componente entre escenarios permaneció fija y las emisiones adicionales "
        "de la ruta líquida se compensaron en la brecha anual. Con impactos anuales mayores, "
        "disminuyó la reducción porcentual de A. También disminuyó la brecha funcional "
        "al aumentar el denominador común de estiércol manejado. El intervalo caracteriza "
        "una prueba del supuesto de generación, sin estimar su frecuencia real."
    )
    doc.add_heading("5.1 Cargas líquidas y diagnóstico condicionado", level=3)
    b2 = liquid[liquid.Etapa.str.startswith("B2:")].set_index("Referencia Kjeldahl")
    doc.add_paragraph(
        "Los porcentajes Kjeldahl de la Tabla C1 pueden coincidir a la resolución del informe del CIA. "
        "La carga se obtuvo al multiplicar la media de los valores electrónicos en base húmeda "
        "por la masa teórica anual de la mezcla y dividir por 100, antes de redondear. La carga "
        "porcentual es 100 veces el cociente entre el N extrapolado y el propagado. Los decimales "
        "adicionales de las medias en la metodología permiten reproducir el cálculo. Cada "
        "determinación individual conserva la precisión de reporte del CIA."
    )
    doc.add_paragraph(
        f"Para B2 se usó la misma masa teórica anual de {num(b2.at['M2', 'Masa teórica (kg/año)'], 5)} "
        f"kg de mezcla. La carga extrapolada fue de {num(b2.at['M2', 'N extrapolado (kg N/año)'], 3)} "
        f"kg N/año en M2 y {num(b2.at['M3', 'N extrapolado (kg N/año)'], 3)} kg N/año en M3. "
        "Las descargas anuales quedaron sin medición. Mantener el TAN de la transferencia original al reemplazar solamente "
        "el N total produciría un TAN superior al N total en todos los contrastes del estudio, "
        "una relación físicamente incompatible. El diagnóstico escala N total y TAN en A4 y "
        "B2 por un mismo factor en cada etapa y conserva su razón modelada. Las salidas de "
        "A3 y B1 quedan fijas y la diferencia de transferencia queda sin destino cuantificado."
    )
    table(doc, "La Tabla 12 compara las cargas de la transferencia de almacenamiento con "
          "las extrapoladas para la aplicación. El contraste de N y TAN y los cruces se "
          "desglosan en el Apéndice C.",
          "Tabla 12. Cargas de N y TAN líquidas propagadas y extrapoladas (kg N/año).",
          ("Caso", "Etapa del sistema", "N propagado", "TAN propagado", "N extrapolado",
           "Diferencia de N"),
          [(r["Referencia Kjeldahl"], r["Etapa"], *(num(r[k], 3) for k in (
              "N modelado (kg N/año)", "TAN modelado (kg N/año)", "N extrapolado (kg N/año)",
              "N modelado − extrapolado (kg N/año)"))) for r in liquid.to_dict("records")])
    diagnostic = sensitivity.loc[~sensitivity.index.isin(closed.index)]
    table(doc, "La Tabla 13 muestra los impactos anuales con la perturbación condicionada de "
          "la aplicación. El diagnóstico queda fuera del caso central con balance cerrado.",
          "Tabla 13. Eutrofización en el diagnóstico condicionado sin cierre de escenario.",
          ("Referencia", "Categoría", "Unidad anual", "A", "B", "B − A", "Menor impacto"),
          [(r["Caso"], r["Categoría"].removeprefix("Eutrofización ").capitalize(), r["Unidad anual"],
            num(r["Impacto A"]), num(r["Impacto B"]), num(r["B − A"], 3), r["Menor impacto"])
           for r in diagnostic.to_dict("records")])
    m2 = diagnostic[diagnostic.Caso.eq("M2")].set_index("Categoría")
    m2_t = m2.loc["Eutrofización terrestre"]
    m2_m = m2.loc["Eutrofización marina"]
    doc.add_paragraph(
        f"Con M2, la diferencia terrestre B − A fue {num(m2_t['B − A'], 3)} mol N-eq/año, "
        f"un casi empate con B aproximadamente {num(-100 * m2_t['B − A'] / m2_t['Impacto A'], 2)} % "
        "por debajo de A. En eutrofización marina, A conservó el menor impacto, con "
        f"una brecha B − A de {num(m2_m['B − A'], 3)} kg N-eq/año. En M3 y en la media de "
        "M2 y M3, B presentó el menor impacto en ambas categorías dentro del diagnóstico."
    )
    m2_roots = thresholds[thresholds["Referencia de A4"].eq("M2")].set_index("Categoría")
    intro = doc.add_paragraph(
        "La Figura 2 muestra la igualdad que separa el menor impacto de B, por debajo de "
        "cada línea, del menor impacto de A, por encima. Se fijan las etapas previas, "
        "los factores de emisión y caracterización, la relación TAN/N de cada mezcla y "
        "la masa funcional central. Dada la fracción de carga de A4 en M2, los cruces "
        f"de B2 corresponden a {num(m2_roots.loc['Eutrofización terrestre', 'N crítico B2 (kg N/año)'], 3)} "
        "kg N/año en terrestre y "
        f"{num(m2_roots.loc['Eutrofización marina', 'N crítico B2 (kg N/año)'], 3)} kg N/año "
        "en marina. La carga extrapolada de B2 quedó entre ambos cruces. El balance de "
        "escenario no cierra en este diagnóstico y las diferencias no identifican pérdidas "
        "mecanísticas. Los cruces no representan descargas medidas."
    )
    intro.paragraph_format.keep_with_next = True
    add_figure(doc, FIGURES[1], "Figura 2. Igualdad de eutrofización al escalar las cargas de aplicación.")
    doc.add_paragraph(
        "Pfluke et al. (2011) midieron volatilización de NH₃ tras aplicar estiércol líquido "
        "bovino a pasturas y observaron diferencias con la dosis y la técnica. La relación "
        "entre la emisión y el TAN aplicado justifica medir el TAN junto con el N total. "
        "Los factores del estudio de campo dependen del método y de condiciones locales. "
        "En Turrialba, las concentraciones medidas caracterizan el material y no verifican "
        "los factores de emisión ni los destinos de las discrepancias."
    )
    doc.add_paragraph(
        "La comparación cubre las etapas y los impactos evaluados en la lechería de Turrialba. "
        "El inventario operativo tiene una cobertura parcial y los impactos no incorporan "
        f"créditos agronómicos. {CHARACTERIZATION_LIMIT} "
        "La comparación modelada depende en particular del comportamiento del "
        "metano en almacenamiento y de las transferencias de N total y TAN a campo."
    )


def appendices(doc, ledger, liquid, thresholds):
    doc.add_heading("Apéndice A. Caracterización por campaña", level=2)
    campaigns = read(TABLES / "tabla_12_caracterizacion_por_campana.csv")
    campaigns = campaigns[campaigns.Determinación.ne("Densidad") | campaigns.Campaña.eq("M3")]
    rows = []
    for r in campaigns.to_dict("records"):
        liquid_n = r["Material"] in {"Purines", "Aguas verdes"} and r["Determinación"] == "Nitrógeno total"
        density = r["Determinación"] == "Densidad"
        mean, spread = r["Media de campaña"], r["DE entre muestras compuestas"]
        if density:
            value = f"≈ {num(mean)}"
        elif liquid_n:
            value = fixed(mean, 2, strip_trailing_zeros=False)
        elif pd.isna(spread) or spread == 0:
            value = num(mean)
        else:
            value = estimate_with_uncertainty(mean, spread)
        rows.append((r["Material"], r["Determinación"], r["Campaña"], value,
                     f"{r['Muestras compuestas']} / {r['Réplicas analíticas elegibles']}",
                     r["Determinaciones excluidas"]))
    table(doc, "La Tabla A1 muestra la dispersión entre compuestas y los recuentos "
          "por determinación. Las bases de la composición corresponden a la Tabla 1. "
          "La densidad de M3 se expresa en g/mL a la resolución de esta síntesis.",
          "Tabla A1. Estadísticos descriptivos y elegibilidad por determinación.",
          ("Material", "Determinación", "Campaña", "Media ± dispersión",
           "Compuestas / réplicas", "Exclusiones"), rows)
    doc.add_paragraph(
        "Nota. La dispersión corresponde a la desviación estándar entre muestras compuestas. "
        "El N líquido se presenta con los dos decimales de reporte del CIA. En las determinaciones "
        "externas con cero réplicas individuales registradas se dispuso de un resultado por muestra "
        "compuesta. Ese cero describe el desglose disponible y deja indeterminado el número de "
        "réplicas que pudo realizar el laboratorio. Las exclusiones de incineraciones "
        "se registran en su propia columna."
    )
    doc.add_heading("Apéndice B. Emisiones y rutas del nitrógeno", level=2)
    emissions = read(TABLES / "tabla_06_emisiones_por_etapa.csv")
    names = {"CH4": "CH₄", "N2O": "N₂O", "NH3": "NH₃", "NO3": "NO₃⁻", "NOx": "NOₓ como NO₂",
             "CO2 fósil (diésel)": "CO₂ fósil (diésel)", "CH4 fósil (diésel)": "CH₄ fósil (diésel)",
             "N2O (diésel)": "N₂O (diésel)"}
    grouped = emissions.groupby(["nombre_etapa", "sustancia", "tipo_emision"], sort=False)
    table(doc, "La Tabla B1 desglosa las emisiones por etapa, con las vías indirectas "
          "de N₂O agrupadas dentro de cada etapa.",
          "Tabla B1. Inventario por etapa y sustancia en base anual y funcional.",
          ("Etapa del sistema", "Sustancia", "Tipo", "kg/año", "kg por kg de estiércol fresco"),
          [(stage, names[species], kind, num(values.valor.sum()),
            num(values.valor_por_kg_estiercol_fresco.sum()))
           for (stage, species, kind), values in grouped])
    for index, cols, keys, description in (
        (2, ("NH₃-N", "NOₓ-N", "N₂-N", "N₂O-N directo", "Pérdida hídrica primaria", "Lixiviación y escorrentía"),
         ("nh3_n_kg", "nox_n_kg", "n2_n_kg", "n2o_n_direct_kg", "n_water_loss_kg", "n_leach_runoff_kg"),
         "Pérdidas primarias y N atribuido a lixiviación y escorrentía"),
        (3, ("N₂O-N por volatilización", "N₂O-N por lixiviación", "N retornado", "Residuo de cierre"),
         ("n2o_n_indirect_vol_kg", "n2o_n_indirect_leach_kg", "n_returned_emep_kg", "mass_balance_residual_kg"),
         "Vías indirectas, N retornado tras volatilización de NH₃ y cierre"),
    ):
        table(doc, f"La Tabla B{index} desglosa los componentes del balance presentados en la sección 2.",
              f"Tabla B{index}. {description} (kg N/año).", ("Etapa del sistema", *cols),
              [(r.stage, *(num(getattr(r, key)) for key in keys))
               for r in ledger.itertuples(index=False)])
    doc.add_heading("Apéndice C. Cargas de aplicación y cruces condicionados", level=2)
    table(doc, "La Tabla C1 muestra el porcentaje de la transferencia propagada que se aplicó "
          "en cada diagnóstico. Las concentraciones están en % m/m de mezcla húmeda y el TAN "
          "es la carga condicionada en kg N/año.",
          "Tabla C1. Concentraciones y TAN en la perturbación de aplicación.",
          ("Referencia", "Etapa del sistema", "N Kjeldahl", "N modelado", "TAN", "Carga (%)"),
          [(r["Referencia Kjeldahl"], r["Etapa"], fixed(r["N experimental (% m/m)"], 2),
            num(r["N modelado (% m/m)"], 3), num(r["TAN condicionado (kg N/año)"], 3),
            fixed(100 * r["Fracción de la carga modelada"], 1)) for r in liquid.to_dict("records")])
    doc.add_paragraph(
        "Nota. Los porcentajes Kjeldahl pueden coincidir al redondear a dos decimales. "
        "La carga extrapolada es la media Kjeldahl sin redondear multiplicada por la masa "
        "teórica de mezcla y dividida por 100. Carga (%) es 100 × (N extrapolado / N propagado)."
    )
    table(doc, "La Tabla C2 cuantifica los cruces de la Figura 2. Cada cruce corresponde "
          "a la carga de A4 indicada y conserva la relación TAN/N de B2.",
          "Tabla C2. Cargas críticas para la igualdad de impactos en B2.",
          ("Referencia A4", "Categoría", "Carga crítica (%)", "N crítico (kg N/año)",
           "TAN crítico (kg N/año)"),
          [(r["Referencia de A4"], r["Categoría"].removeprefix("Eutrofización ").capitalize(),
            fixed(100 * r["Fracción crítica B2"], 2), num(r["N crítico B2 (kg N/año)"], 3),
            num(r["TAN crítico B2 (kg N/año)"], 3)) for r in thresholds.to_dict("records")],
          compact=True)
    doc.add_paragraph(
        "Nota. El 100 % de carga equivale a la transferencia de N y TAN de B1 a B2 en el caso central."
    )


def add_acronyms(doc):
    body_text = "\n".join(p.text for p in doc.paragraphs)
    doc.add_heading("Abreviaturas", level=2)
    for entry in used_acronyms(body_text):
        doc.add_paragraph(f"{entry.code} — {entry.list_definition}")


def build_results(destination):
    doc = Document()
    profile = apply_master_format(doc, MASTER)
    add_page_numbers(doc)
    doc.core_properties.version = "M3"
    doc.add_heading("Resultados y discusión", level=1)
    ledger, liquid, comparisons, thresholds = result_inputs()
    benchmark, a2_experimental_n = add_results_body(doc, ledger)
    add_discussion_body(doc, ledger, liquid, comparisons, thresholds, benchmark, a2_experimental_n)
    bibliography(doc, REFERENCE_KEYS)
    add_acronyms(doc)
    appendices(doc, ledger, liquid, thresholds)
    finalize_document_format(doc, profile)
    doc.save(destination)


def result_inputs():
    return (
        read(PROCESSED / "reactive_n_ledger.csv"),
        read(SENSITIVITY / "sensibilidad_n_contraste_liquidos.csv"),
        read(SENSITIVITY / "sensibilidad_n_comparacion.csv"),
        read(SENSITIVITY / "sensibilidad_n_umbral_aplicacion.csv"),
    )


def add_results_body(doc, ledger):
    doc.add_paragraph(
        f"El {first('ACV')} compara dos formas de manejo del estiércol generado en la sala "
        "de ordeño de la lechería de Turrialba. El escenario A separa una ruta sólida con "
        "precomposteo y lombricompostaje y una ruta de aguas verdes. El escenario B maneja "
        "todo el estiércol como purines y lo aplica a campos de pastoreo. Se presentan "
        "los resultados de la integración experimental y de la evaluación de las dos rutas."
    )
    characterization(doc)
    benchmark, a2_experimental_n = inventory(doc, ledger)
    impacts(doc)
    return benchmark, a2_experimental_n


def add_discussion_body(doc, ledger, liquid, comparisons, thresholds, benchmark, a2_experimental_n):
    a2_propagated_n = ledger.loc[ledger.stage.str.startswith("A2:"), "n_total_in_kg"].item()
    climate_sensitivity(doc, benchmark, a2_experimental_n, a2_propagated_n)
    nitrogen_sensitivity(doc, liquid, comparisons, thresholds)
